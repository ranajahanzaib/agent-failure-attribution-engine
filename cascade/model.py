"""Canonical trace parsing and validation."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime
from hashlib import sha256
import json
from typing import Any

EVENT_TYPES = {"agent_started", "agent_completed", "message", "handoff", "planning", "tool_call", "tool_result", "state_update", "routing_decision", "verification", "error", "retry", "termination", "unknown"}
STATUSES = {"success", "failure", "pending", "unknown"}
MAX_EVENTS = 100_000

@dataclass(frozen=True)
class TraceEvent:
    schemaVersion: str
    traceId: str
    eventId: str
    stepIndex: int
    parentEventId: str | None
    dependencyEventIds: tuple[str, ...]
    timestamp: str | None
    durationMs: float | None
    agentId: str
    agentName: str
    agentRole: str | None
    model: str | None
    eventType: str
    recipientAgentIds: tuple[str, ...]
    input: Any
    output: Any
    observedContext: Any
    stateBefore: Any
    stateAfter: Any
    toolName: str | None
    toolCallId: str | None
    status: str
    usage: dict[str, Any] | None
    provenance: dict[str, Any]
    metadata: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

def _canonical_hash(value: dict[str, Any]) -> str:
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()

def normalize_event(raw: dict[str, Any], index: int, trace_id: str, source: str = "json") -> TraceEvent:
    """Normalize known event fields while preserving unknown source fields in metadata."""
    raw = dict(raw)
    event_type = str(raw.get("eventType", raw.get("event_type", raw.get("type", "unknown")))).lower()
    if event_type not in EVENT_TYPES:
        raw.setdefault("sourceEventType", event_type)
        event_type = "unknown"
    status = str(raw.get("status", "unknown")).lower()
    if status not in STATUSES:
        status = "unknown"
    event_id = str(raw.get("eventId", raw.get("event_id", f"event-{index + 1}")))
    agent_id = str(raw.get("agentId", raw.get("agent_id", raw.get("agentName", raw.get("agent", "unknown-agent")))))
    known = {"schemaVersion", "schema_version", "traceId", "trace_id", "eventId", "event_id", "stepIndex", "step_index", "parentEventId", "parent_event_id", "dependencyEventIds", "dependency_event_ids", "timestamp", "durationMs", "duration_ms", "agentId", "agent_id", "agentName", "agent_name", "agent", "agentRole", "agent_role", "model", "eventType", "event_type", "type", "recipientAgentIds", "recipient_agent_ids", "recipients", "input", "output", "observedContext", "observed_context", "stateBefore", "state_before", "stateAfter", "state_after", "toolName", "tool_name", "toolCallId", "tool_call_id", "status", "usage", "provenance", "metadata"}
    validation=[]
    original_metadata=raw.get("metadata")
    metadata=dict(original_metadata) if isinstance(original_metadata,dict) else {}
    if original_metadata is not None and not isinstance(original_metadata,dict):
        metadata["invalidMetadataValue"]=original_metadata
        validation.append("metadata must be an object")
    metadata.update({k: v for k, v in raw.items() if k not in known})
    original_provenance=raw.get("provenance")
    provenance=dict(original_provenance) if isinstance(original_provenance,dict) else {}
    if original_provenance is not None and not isinstance(original_provenance,dict):
        validation.append("provenance must be an object")
    provenance.setdefault("adapter", source)
    source_event_id=raw.get("eventId",raw.get("event_id"))
    if source_event_id is not None:provenance.setdefault("sourceEventId",str(source_event_id))
    if raw.get("sourceFile") is not None:provenance.setdefault("sourceFile",str(raw["sourceFile"]))
    if raw.get("sourceLine") is not None:provenance.setdefault("sourceLine",raw["sourceLine"])
    provenance.setdefault("contentHash", _canonical_hash(raw))
    def string_list(value, field):
        if value is None:return ()
        if isinstance(value,(list,tuple)):return tuple(map(str,value))
        validation.append(f"{field} must be an array")
        metadata[f"invalid_{field}"]=value
        return ()
    recipients = string_list(raw.get("recipientAgentIds", raw.get("recipient_agent_ids", raw.get("recipients", []))),"recipientAgentIds")
    deps = string_list(raw.get("dependencyEventIds", raw.get("dependency_event_ids", [])),"dependencyEventIds")
    try:
        step_index=int(raw.get("stepIndex",raw.get("step_index",index)))
        if step_index<0:raise ValueError("must be nonnegative")
    except (TypeError,ValueError):
        validation.append("stepIndex is invalid; source order is used for display only")
        metadata["invalidStepIndex"]=raw.get("stepIndex",raw.get("step_index"))
        step_index=index
    ts = raw.get("timestamp")
    if ts is not None:
        try:
            datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        except ValueError:
            metadata["timestampDiagnostic"] = "Timestamp is not ISO-8601; preserved without interpretation."
    if validation:metadata["schemaDiagnostics"]=validation
    parent=raw.get("parentEventId",raw.get("parent_event_id"))
    if parent is not None and not isinstance(parent,(str,int)):
        metadata.setdefault("schemaDiagnostics",[]).append("parentEventId must be a string")
        metadata["invalid_parentEventId"]=parent
        parent=None
    return TraceEvent(
        schemaVersion=str(raw.get("schemaVersion", raw.get("schema_version", "1.0"))),
        traceId=str(raw.get("traceId", raw.get("trace_id", trace_id))), eventId=event_id,
        stepIndex=step_index,
        parentEventId=str(parent) if parent is not None else None, dependencyEventIds=deps,
        timestamp=str(ts) if ts is not None else None, durationMs=raw.get("durationMs", raw.get("duration_ms")),
        agentId=agent_id, agentName=str(raw.get("agentName", raw.get("agent_name", raw.get("agent", agent_id)))),
        agentRole=raw.get("agentRole", raw.get("agent_role")), model=raw.get("model"), eventType=event_type,
        recipientAgentIds=recipients, input=raw.get("input"), output=raw.get("output"),
        observedContext=raw.get("observedContext", raw.get("observed_context")), stateBefore=raw.get("stateBefore", raw.get("state_before")),
        stateAfter=raw.get("stateAfter", raw.get("state_after")), toolName=raw.get("toolName", raw.get("tool_name")),
        toolCallId=raw.get("toolCallId", raw.get("tool_call_id")), status=status,
        usage=raw.get("usage"), provenance=provenance, metadata=metadata)

def load_trace(path: str) -> tuple[list[TraceEvent], list[str]]:
    """Read canonical JSON/JSONL without dropping malformed or unsupported records."""
    import pathlib
    p = pathlib.Path(path)
    data = p.read_text(encoding="utf-8")
    errors: list[str] = []
    records: list[dict[str, Any]] = []
    if p.suffix.lower() == ".jsonl":
        trace_id = p.stem
        for line_no, line in enumerate(data.splitlines(), 1):
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
                if not isinstance(obj, dict):
                    raise ValueError("record must be an object")
                obj.setdefault("provenance", {})
                obj["provenance"].setdefault("sourceFile", p.name)
                obj["provenance"].setdefault("sourceLine", line_no)
                records.append(obj)
            except (json.JSONDecodeError, ValueError) as e:
                errors.append(f"Line {line_no}: {e}")
    else:
        obj = json.loads(data)
        if isinstance(obj, list):
            records = obj
            trace_id = p.stem
        elif isinstance(obj, dict):
            trace_id = str(obj.get("traceId", obj.get("trace_id", p.stem)))
            records = obj.get("events", [])
            if not isinstance(records, list):
                raise ValueError("JSON document 'events' must be an array")
        else:
            raise ValueError("JSON document must be an object or array")
    if len(records)>MAX_EVENTS:
        raise ValueError(f"Trace exceeds the {MAX_EVENTS:,}-event limit")
    events=[]
    for i,record in enumerate(records):
        if isinstance(record,dict):
            events.append(normalize_event(record,i,trace_id,"jsonl" if p.suffix.lower()==".jsonl" else "json"))
        else:
            errors.append(f"Record {i+1}: expected an object; retained as an unknown event")
            fallback={"schemaVersion":"unknown","traceId":trace_id,"eventId":f"invalid-record-{i+1}","stepIndex":i,"eventType":"unknown","agentId":"unknown-agent","status":"unknown","metadata":{"rawRecord":record,"schemaDiagnostics":["record must be an object"]},"provenance":{"adapter":"jsonl" if p.suffix.lower()==".jsonl" else "json","sourceFile":p.name,"sourceLine":i+1}}
            events.append(normalize_event(fallback,i,trace_id,"jsonl" if p.suffix.lower()==".jsonl" else "json"))
    trace_hash=sha256(data.encode("utf-8")).hexdigest()
    for event in events:
        event.provenance.setdefault("traceContentHash",trace_hash)
    if len(events) != len(records):
        errors.append("One or more non-object records were preserved only as import diagnostics.")
    return events, errors
