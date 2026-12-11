use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::collections::{BTreeMap, HashSet};

#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct TraceEvent {
    pub schema_version: String,
    pub trace_id: String,
    pub event_id: String,
    pub step_index: u64,
    pub agent_id: String,
    pub event_type: String,
    #[serde(default)]
    pub timestamp: Option<String>,
    #[serde(default)]
    pub status: Option<String>,
    #[serde(flatten)]
    pub additional: BTreeMap<String, Value>,
}

#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct TraceDocument {
    pub trace_id: String,
    pub events: Vec<TraceEvent>,
}

#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct TraceSummary {
    pub trace_id: String,
    pub event_count: usize,
    pub created_at: String,
}

pub fn validate_trace(trace: &TraceDocument) -> Result<(), String> {
    if trace.trace_id.trim().is_empty() {
        return Err("traceId must not be empty".to_owned());
    }
    let mut ids = HashSet::with_capacity(trace.events.len());
    for event in &trace.events {
        if event.trace_id != trace.trace_id {
            return Err(format!(
                "event {} belongs to a different trace",
                event.event_id
            ));
        }
        if event.event_id.trim().is_empty() {
            return Err("eventId must not be empty".to_owned());
        }
        if event.agent_id.trim().is_empty() {
            return Err(format!("event {} has an empty agentId", event.event_id));
        }
        if !ids.insert(&event.event_id) {
            return Err(format!("duplicate eventId: {}", event.event_id));
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn event(event_id: &str) -> TraceEvent {
        TraceEvent {
            schema_version: "1.0".to_owned(),
            trace_id: "trace-a".to_owned(),
            event_id: event_id.to_owned(),
            step_index: 0,
            agent_id: "agent-a".to_owned(),
            event_type: "message".to_owned(),
            timestamp: None,
            status: None,
            additional: BTreeMap::new(),
        }
    }

    #[test]
    fn accepts_unique_events_and_rejects_duplicate_ids() {
        let valid = TraceDocument {
            trace_id: "trace-a".to_owned(),
            events: vec![event("one"), event("two")],
        };
        assert!(validate_trace(&valid).is_ok());
        let duplicate = TraceDocument {
            trace_id: "trace-a".to_owned(),
            events: vec![event("one"), event("one")],
        };
        assert!(
            validate_trace(&duplicate)
                .unwrap_err()
                .contains("duplicate eventId")
        );
    }
}
