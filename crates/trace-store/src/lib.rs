use serde_json::Value;
use sqlx::{PgPool, Row, types::Json};
use trace_schema::{TraceDocument, TraceEvent, TraceSummary};

#[derive(Clone)]
pub struct TraceStore {
    pool: PgPool,
}

impl TraceStore {
    pub async fn connect(database_url: &str) -> Result<Self, sqlx::Error> {
        let pool = PgPool::connect(database_url).await?;
        sqlx::migrate!("../../migrations").run(&pool).await?;
        Ok(Self { pool })
    }

    pub async fn ready(&self) -> Result<(), sqlx::Error> {
        sqlx::query("SELECT 1").execute(&self.pool).await?;
        Ok(())
    }

    pub async fn create(&self, trace: &TraceDocument) -> Result<(), sqlx::Error> {
        let events = serde_json::to_value(&trace.events)
            .map_err(|error| sqlx::Error::Decode(Box::new(error)))?;
        sqlx::query("INSERT INTO traces (trace_id, event_count, events) VALUES ($1, $2, $3)")
            .bind(&trace.trace_id)
            .bind(trace.events.len() as i64)
            .bind(Json(events))
            .execute(&self.pool)
            .await?;
        Ok(())
    }

    pub async fn get(&self, trace_id: &str) -> Result<Option<TraceDocument>, sqlx::Error> {
        let row = sqlx::query("SELECT trace_id, events FROM traces WHERE trace_id = $1")
            .bind(trace_id)
            .fetch_optional(&self.pool)
            .await?;
        row.map(|row| {
            let trace_id: String = row.try_get("trace_id")?;
            let events: Json<Value> = row.try_get("events")?;
            let events: Vec<TraceEvent> = serde_json::from_value(events.0)
                .map_err(|error| sqlx::Error::Decode(Box::new(error)))?;
            Ok(TraceDocument { trace_id, events })
        })
        .transpose()
    }

    pub async fn list(&self) -> Result<Vec<TraceSummary>, sqlx::Error> {
        let rows = sqlx::query("SELECT trace_id, event_count, created_at::text AS created_at FROM traces ORDER BY created_at DESC LIMIT 100")
            .fetch_all(&self.pool)
            .await?;
        rows.into_iter()
            .map(|row| {
                Ok(TraceSummary {
                    trace_id: row.try_get("trace_id")?,
                    event_count: row.try_get::<i64, _>("event_count")? as usize,
                    created_at: row.try_get("created_at")?,
                })
            })
            .collect()
    }
}
