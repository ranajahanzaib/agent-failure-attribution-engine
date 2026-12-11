use axum::{
    Json, Router,
    extract::{Path, State},
    http::StatusCode,
    response::{IntoResponse, Response},
    routing::get,
};
use opentelemetry::{global, trace::TracerProvider as _};
use opentelemetry_otlp::{SpanExporter, WithExportConfig};
use opentelemetry_sdk::{Resource, trace::SdkTracerProvider};
use serde::Deserialize;
use serde_json::json;
use std::{env, net::SocketAddr};
use tower_http::trace::TraceLayer;
use trace_schema::{TraceDocument, TraceSummary, validate_trace};
use trace_store::TraceStore;
use tracing_subscriber::{EnvFilter, layer::SubscriberExt, util::SubscriberInitExt};

#[derive(Clone)]
struct AppState {
    store: TraceStore,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct CreateTraceRequest {
    trace_id: String,
    events: Vec<trace_schema::TraceEvent>,
}

struct ApiError {
    status: StatusCode,
    message: String,
}
impl IntoResponse for ApiError {
    fn into_response(self) -> Response {
        (self.status, Json(json!({"error": self.message}))).into_response()
    }
}

async fn health() -> Json<serde_json::Value> {
    Json(json!({"status":"ok","service":"trace-api"}))
}
async fn ready(State(state): State<AppState>) -> Result<Json<serde_json::Value>, ApiError> {
    state.store.ready().await.map_err(|_| ApiError {
        status: StatusCode::SERVICE_UNAVAILABLE,
        message: "database is unavailable".to_owned(),
    })?;
    Ok(Json(json!({"status":"ready"})))
}

async fn create_trace(
    State(state): State<AppState>,
    Json(request): Json<CreateTraceRequest>,
) -> Result<(StatusCode, Json<TraceSummary>), ApiError> {
    let trace = TraceDocument {
        trace_id: request.trace_id,
        events: request.events,
    };
    validate_trace(&trace).map_err(|message| ApiError {
        status: StatusCode::UNPROCESSABLE_ENTITY,
        message,
    })?;
    state.store.create(&trace).await.map_err(|error| {
        if error
            .as_database_error()
            .is_some_and(|database| database.is_unique_violation())
        {
            ApiError {
                status: StatusCode::CONFLICT,
                message: "traceId already exists".to_owned(),
            }
        } else {
            tracing::error!(error = %error, "failed to persist trace");
            ApiError {
                status: StatusCode::INTERNAL_SERVER_ERROR,
                message: "failed to persist trace".to_owned(),
            }
        }
    })?;
    Ok((
        StatusCode::CREATED,
        Json(TraceSummary {
            trace_id: trace.trace_id,
            event_count: trace.events.len(),
            created_at: "stored".to_owned(),
        }),
    ))
}

async fn list_traces(State(state): State<AppState>) -> Result<Json<Vec<TraceSummary>>, ApiError> {
    state.store.list().await.map(Json).map_err(|error| {
        tracing::error!(error = %error, "failed to list traces");
        ApiError {
            status: StatusCode::INTERNAL_SERVER_ERROR,
            message: "failed to list traces".to_owned(),
        }
    })
}

async fn get_trace(
    State(state): State<AppState>,
    Path(trace_id): Path<String>,
) -> Result<Json<TraceDocument>, ApiError> {
    match state.store.get(&trace_id).await.map_err(|error| {
        tracing::error!(error = %error, "failed to read trace");
        ApiError {
            status: StatusCode::INTERNAL_SERVER_ERROR,
            message: "failed to read trace".to_owned(),
        }
    })? {
        Some(trace) => Ok(Json(trace)),
        None => Err(ApiError {
            status: StatusCode::NOT_FOUND,
            message: "trace not found".to_owned(),
        }),
    }
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error + Send + Sync>> {
    let filter = EnvFilter::try_from_default_env().unwrap_or_else(|_| EnvFilter::new("info"));
    let telemetry_provider = if let Ok(endpoint) = env::var("OTEL_EXPORTER_OTLP_ENDPOINT") {
        let endpoint = if endpoint.ends_with("/v1/traces") {
            endpoint
        } else {
            format!("{}/v1/traces", endpoint.trim_end_matches('/'))
        };
        let exporter = SpanExporter::builder()
            .with_http()
            .with_endpoint(endpoint)
            .build()?;
        let provider = SdkTracerProvider::builder()
            .with_resource(
                Resource::builder()
                    .with_service_name(
                        env::var("OTEL_SERVICE_NAME")
                            .unwrap_or_else(|_| "cascade-trace-api".to_owned()),
                    )
                    .build(),
            )
            .with_batch_exporter(exporter)
            .build();
        global::set_tracer_provider(provider.clone());
        let tracer = provider.tracer("cascade.trace-api");
        tracing_subscriber::registry()
            .with(filter)
            .with(tracing_subscriber::fmt::layer())
            .with(tracing_opentelemetry::layer().with_tracer(tracer))
            .try_init()?;
        Some(provider)
    } else {
        tracing_subscriber::fmt()
            .with_env_filter(filter)
            .try_init()?;
        None
    };
    let database_url =
        env::var("DATABASE_URL").map_err(|_| std::io::Error::other("DATABASE_URL is required"))?;
    let address: SocketAddr = env::var("TRACE_API_BIND")
        .unwrap_or_else(|_| "127.0.0.1:8080".to_owned())
        .parse()?;
    let store = TraceStore::connect(&database_url).await?;
    let app = Router::new()
        .route("/health", get(health))
        .route("/ready", get(ready))
        .route("/api/v1/traces", get(list_traces).post(create_trace))
        .route("/api/v1/traces/{trace_id}", get(get_trace))
        .layer(TraceLayer::new_for_http())
        .with_state(AppState { store });
    let listener = tokio::net::TcpListener::bind(address).await?;
    tracing::info!(%address, "trace API listening");
    let result = axum::serve(listener, app)
        .with_graceful_shutdown(async {
            let _ = tokio::signal::ctrl_c().await;
        })
        .await;
    if let Some(provider) = telemetry_provider {
        provider.shutdown()?;
    }
    result?;
    Ok(())
}
