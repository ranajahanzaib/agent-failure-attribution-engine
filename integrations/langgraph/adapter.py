"""Adapter for LangGraph's documented v2 `updates` StreamPart contract.

It accepts plain dictionaries and does not import or execute LangGraph. Node
updates are recorded as state deltas; edge causality, recipients, and timestamps
are not inferred from stream ordering.
"""
from __future__ import annotations
from hashlib import sha256
from typing import Any, Iterable
from cascade.model import TraceEvent, normalize_event

def _unknown(chunk: Any, index: int, trace_id: str, source_file: str | None):
    provenance={"adapter":"langgraph-stream-v2"}
    if source_file is not None:provenance["sourceFile"]=source_file
    return normalize_event({"schemaVersion":"1.0","traceId":trace_id,"eventId":f"lg-unknown-{index}","stepIndex":index,"agentId":"unknown-agent","agentName":"Unknown LangGraph event","eventType":"unknown","status":"unknown","output":chunk,"metadata":{"sourceEventType":chunk.get("type") if isinstance(chunk,dict) else type(chunk).__name__,"adapterDiagnostic":"Unsupported or malformed LangGraph v2 stream chunk; original value retained.","langgraph":{"sourceChunkIndex":index}},"provenance":provenance},index,trace_id,"langgraph-stream-v2")

def adapt_updates(chunks: Iterable[Any], trace_id: str, source_file: str | None = None) -> tuple[list[TraceEvent],list[str]]:
    """Convert LangGraph v2 `updates` chunks into canonical state_update events.

    Unknown chunk types and malformed update chunks are retained as unknown events.
    The supported chunk shape is `{type: "updates", ns: tuple, data: {node: delta}}`.
    """
    events=[]; diagnostics=[]
    for chunk_index,chunk in enumerate(chunks):
        if not isinstance(chunk,dict) or chunk.get("type")!="updates":
            events.append(_unknown(chunk,chunk_index,trace_id,source_file))
            diagnostics.append(f"Chunk {chunk_index}: unsupported LangGraph stream chunk preserved as unknown")
            continue
        updates=chunk.get("data")
        if not isinstance(updates,dict) or not updates:
            events.append(_unknown(chunk,chunk_index,trace_id,source_file))
            diagnostics.append(f"Chunk {chunk_index}: updates payload must be a nonempty node-to-delta object")
            continue
        namespace=chunk.get("ns",())
        if not isinstance(namespace,(tuple,list)):
            namespace=(str(namespace),)
            diagnostics.append(f"Chunk {chunk_index}: invalid namespace retained as a string")
        for node_name,delta in updates.items():
            node=str(node_name)
            suffix=sha256(node.encode("utf-8")).hexdigest()[:10]
            event_id=f"lg-{chunk_index}-{suffix}"
            raw={"schemaVersion":"1.0","traceId":trace_id,"eventId":event_id,"stepIndex":len(events),"agentId":node,"agentName":node,"eventType":"state_update","status":"unknown","output":delta,"metadata":{"langgraph":{"streamMode":"updates","nodeName":node,"namespace":list(namespace),"sourceChunkIndex":chunk_index}},"provenance":{"adapter":"langgraph-stream-v2","sourceEventId":str(chunk_index),"sourceFile":source_file}}
            events.append(normalize_event(raw,len(events),trace_id,"langgraph-stream-v2"))
    return events,diagnostics
