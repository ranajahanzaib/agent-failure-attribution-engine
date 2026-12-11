"""Cascade measurements from explicit, trace-authored propagation annotations only."""
from __future__ import annotations
from collections import defaultdict, deque
from datetime import datetime
from .model import TraceEvent

def _meta(event: TraceEvent) -> dict:
    value=event.metadata.get("cascade",{})
    return value if isinstance(value,dict) else {}

def _ids(value) -> set[str]:
    return set(map(str,value)) if isinstance(value,(list,tuple)) else set()

def _timestamp(value: str | None):
    if not value:return None
    try:
        parsed=datetime.fromisoformat(value.replace("Z","+00:00"))
        return parsed if parsed.tzinfo is not None else None
    except ValueError:return None

def measure_cascades(events: list[TraceEvent]) -> tuple[list[dict],list[dict],list[str]]:
    """Measure only explicit `metadata.cascade` origin and propagation links.

    These measurements describe annotations present in the trace; they do not
    independently prove the annotated causal claim.
    """
    by_id={e.eventId:e for e in events}; roots={e.eventId:e for e in events if _meta(e).get("introducesError") is True}
    diagnostics=[]; edges=[]; by_origin=defaultdict(list)
    for event in events:
        meta=_meta(event)
        origin=meta.get("errorOriginEventId")
        previous=meta.get("propagatesFromEventId")
        if previous is None and origin is None: continue
        if not isinstance(origin,str) or origin not in roots:
            diagnostics.append(f"{event.eventId}: cascade annotation references an unknown error origin")
            continue
        by_origin[origin].append(event.eventId)
        if previous is not None:
            if not isinstance(previous,str) or previous not in by_id:
                diagnostics.append(f"{event.eventId}: cascade annotation references a missing propagation event")
                continue
            if by_id[previous].stepIndex>=event.stepIndex:
                diagnostics.append(f"{event.eventId}: propagation reference does not point to an earlier step")
                continue
            source_meta=_meta(by_id[previous])
            source_is_origin=source_meta.get("introducesError") is True and previous==origin
            source_carries_origin=source_meta.get("errorOriginEventId")==origin
            if not (source_is_origin or source_carries_origin):
                diagnostics.append(f"{event.eventId}: previous event {previous} is not annotated as carrying origin {origin}")
                continue
            if origin in _ids(source_meta.get("recoversErrorOriginIds")) and source_meta.get("recoveryVerified") is True:
                diagnostics.append(f"{event.eventId}: propagation annotation continues after a recorded verified recovery barrier")
                continue
            edges.append({"source":previous,"target":event.eventId,"originEventId":origin,"relationship":"annotated_error_propagation","observed_or_inferred":"observed","support":"explicit_trace_annotation","annotationVerified":False})
    adjacency=defaultdict(list)
    for edge in edges: adjacency[edge["source"]].append(edge["target"])
    dependency_adjacency=defaultdict(list)
    for event in events:
        for dep in event.dependencyEventIds+((event.parentEventId,) if event.parentEventId else ()):
            if dep in by_id and by_id[dep].stepIndex<event.stepIndex:
                dependency_adjacency[dep].append(event.eventId)
    results=[]
    for origin,root in roots.items():
        # Propagation references must point to earlier steps, so a trace-order pass
        # computes longest paths through branches without recursion or repeated scans.
        depths={origin:0}
        for event in sorted(events,key=lambda e:(e.stepIndex,e.eventId)):
            if event.eventId not in depths:continue
            for target in adjacency[event.eventId]:
                depths[target]=max(depths.get(target,0),depths[event.eventId]+1)
        visited=set(depths)
        affected=visited-{origin}
        eligible=set(); dependency_queue=deque(dependency_adjacency[origin])
        while dependency_queue:
            candidate=dependency_queue.popleft()
            if candidate in eligible:continue
            eligible.add(candidate); dependency_queue.extend(dependency_adjacency[candidate])
        origin_events=[by_id[eid] for eid in by_origin.get(origin,[]) if eid in by_id]
        detection=next((e for e in sorted(events,key=lambda x:x.stepIndex) if origin in _ids(_meta(e).get("detectsErrorOriginIds"))),None)
        recovery=next((e for e in sorted(events,key=lambda x:x.stepIndex) if origin in _ids(_meta(e).get("recoversErrorOriginIds")) and _meta(e).get("recoveryVerified") is True),None)
        outcome=next((e for e in events if origin in _ids(_meta(e).get("reachesOutcomeOriginIds"))),None)
        t0=_timestamp(root.timestamp)
        td=_timestamp(detection.timestamp) if detection else None
        tr=_timestamp(recovery.timestamp) if recovery else None
        agents={by_id[eid].agentId for eid in affected}
        handoffs=sum(1 for eid in affected if by_id[eid].eventType in ("handoff","message"))
        results.append({"originEventId":origin,"agentId":root.agentId,"affectedEventIds":sorted(affected,key=lambda eid:by_id[eid].stepIndex),"cascadeRadiusHops":max((depths.get(eid,0) for eid in affected),default=0),"blastRadiusEvents":len(affected),"agentReach":len(agents),"affectedAgents":sorted(agents),"handoffReach":handoffs,"propagationRatio":len(affected&eligible)/len(eligible) if eligible else None,"eligibleDependencyEventCount":len(eligible),"timeToDetectionMs":(td-t0).total_seconds()*1000 if t0 and td and td>=t0 else None,"timeToContainmentMs":(tr-t0).total_seconds()*1000 if t0 and tr and tr>=t0 else None,"recovered":recovery is not None,"outcomeExposure":"observed" if outcome else "not_recorded","propagationAnnotationCount":sum(1 for e in edges if e["originEventId"]==origin),"annotationVerified":False})
    if roots:
        return results,edges,diagnostics
    if any(_meta(e).get("propagatesFromEventId") or _meta(e).get("errorOriginEventId") for e in events):
        diagnostics.append("Cascade propagation annotations exist without an explicitly marked origin")
    return results,edges,diagnostics
