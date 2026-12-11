use clap::{Parser, Subcommand};
use std::{fs, path::PathBuf};
use trace_schema::{TraceDocument, validate_trace};

#[derive(Parser)]
#[command(
    name = "cascade",
    version,
    about = "Inspect and validate multi-agent execution traces"
)]
struct Cli {
    #[command(subcommand)]
    command: Command,
}

#[derive(Subcommand)]
enum Command {
    Validate { trace: PathBuf },
    ServeApi,
}

fn parse_trace(path: &PathBuf) -> Result<TraceDocument, Box<dyn std::error::Error>> {
    let text = fs::read_to_string(path)?;
    if path
        .extension()
        .is_some_and(|extension| extension == "jsonl")
    {
        let events = text
            .lines()
            .filter(|line| !line.trim().is_empty())
            .map(serde_json::from_str)
            .collect::<Result<Vec<_>, _>>()?;
        let trace_id = events
            .first()
            .map(|event: &trace_schema::TraceEvent| event.trace_id.clone())
            .unwrap_or_else(|| {
                path.file_stem()
                    .unwrap_or_default()
                    .to_string_lossy()
                    .into_owned()
            });
        Ok(TraceDocument { trace_id, events })
    } else {
        let value: serde_json::Value = serde_json::from_str(&text)?;
        if value.is_array() {
            let events: Vec<trace_schema::TraceEvent> = serde_json::from_value(value)?;
            let trace_id = events
                .first()
                .map(|event| event.trace_id.clone())
                .unwrap_or_else(|| {
                    path.file_stem()
                        .unwrap_or_default()
                        .to_string_lossy()
                        .into_owned()
                });
            Ok(TraceDocument { trace_id, events })
        } else {
            Ok(serde_json::from_value(value)?)
        }
    }
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    match Cli::parse().command {
        Command::Validate { trace } => {
            let document = parse_trace(&trace)?;
            validate_trace(&document).map_err(std::io::Error::other)?;
            println!(
                "Validated {} events in trace {}",
                document.events.len(),
                document.trace_id
            );
        }
        Command::ServeApi => {
            eprintln!("Run `cargo run -p trace-api` to start the trace API service.");
        }
    }
    Ok(())
}
