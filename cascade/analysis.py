"""Deterministic, evidence-linked first-pass analysis. No model confidence is inferred."""
from __future__ import annotations
from collections import defaultdict, Counter
from bisect import bisect_right
from datetime import datetime
import math
import re
import networkx as nx
import polars as pl
from .model import TraceEvent
from .taxonomy import BY_CODE
from .cascade import measure_cascades
from .redaction import redact_value

def _text(v):
    if v is None: return ""
    if isinstance(v, str): return v
    return str(v)

def _string_ids(value):
    return tuple(map(str,value)) if isinstance(value,(list,tuple)) else ()

def _event_text(e: TraceEvent) -> str:
    return " ".join(_text(redact_value(v)) for v in (e.input, e.output, e.observedContext, e.metadata))

def _evidence(e: TraceEvent, snippet: str | None = None):
    body = snippet if snippet is not None else (_event_text(e) or f"{e.eventType} recorded with status {e.status}")
    return {"eventId":e.eventId,"sourceFile":e.provenance.get("sourceFile"),"sourceLine":e.provenance.get("sourceLine"),"excerpt":body[:500]}

def analyze(events: list[TraceEvent], import_errors: list[str] | None = None) -> dict:
    ordered = sorted(events, key=lambda e:(e.stepIndex,e.timestamp or "",e.eventId))
    by_id = {e.eventId:e for e in ordered}
    if len(by_id) != len(ordered):
        counts=Counter(e.eventId for e in ordered)
        duplicate_ids = sorted(eid for eid,count in counts.items() if count>1)
    else: duplicate_ids=[]
    edges=[]; diagnostics=list(import_errors or []); value_conflicts=[]
    for e in ordered:
        for dep in e.dependencyEventIds + ((e.parentEventId,) if e.parentEventId else ()):
            if dep not in by_id:
                diagnostics.append(f"{e.eventId}: dependency {dep} is missing")
                continue
            edges.append({"source":dep,"target":e.eventId,"relationship":"declared_dependency","observed_or_inferred":"observed","support":"explicit_trace_reference"})
            # A narrow exact-value comparison can establish conflicting recorded text,
            # but does not decide which value is true or prove propagation.
            source=by_id[dep]
            source_values=set(re.findall(r"\b\d{4}-\d{2}-\d{2,}\b",_event_text(source)))
            target_values=set(re.findall(r"\b\d{4}-\d{2}-\d{2,}\b",_event_text(e)))
            inherited=target_values-source_values
            if source_values and inherited:
                value_conflicts.append((source,e,sorted(source_values),sorted(target_values)))
    agent_positions=defaultdict(list)
    for i,e in enumerate(ordered): agent_positions[e.agentId].append(i)
    for i,e in enumerate(ordered):
        if e.eventType in ("handoff","message"):
            for recipient in e.recipientAgentIds:
                positions=agent_positions.get(recipient,[])
                next_idx=bisect_right(positions,i)
                if next_idx<len(positions):
                    later=ordered[positions[next_idx]]
                    edges.append({"source":e.eventId,"target":later.eventId,"relationship":"recipient_candidate","observed_or_inferred":"inferred","support":"recipient_and_order_only"})
    candidates=defaultdict(list)
    last_failure=None; last_successful_verification_step=None; any_verification=False; terminal_evidence={}
    for e in ordered:
        txt=_event_text(e).lower()
        if e.status=="failure": last_failure=e
        if e.eventType=="verification":
            any_verification=True
            if e.status=="success": last_successful_verification_step=e.stepIndex
        if e.eventType in ("tool_call","retry"):
            signature=(e.agentId,e.toolName or "",_text(e.input).strip().lower())
            candidates["repeat"].append((e,signature))
        # Explicit failed check followed by a success assertion is directly inspectable.
        if e.eventType in ("verification","tool_result") and e.status=="failure":
            candidates["failed_checks"].append(e)
        if e.eventType in ("termination","agent_completed") and e.status=="success":
            candidates["terminal_success"].append(e)
        if e.eventType=="verification" and any(k in txt for k in ("passed", "verified", "success")) and e.status=="failure":
            candidates["incorrect_verification"].append(e)
        if e.eventType in ("agent_completed","termination") and e.status=="success":
            terminal_evidence[e.eventId]=(last_failure,any_verification,last_successful_verification_step)
    findings=[]
    seen=set()
    def add(code,evidence,summary,assessment="supported",counter=()):
        key=(code,tuple(x["eventId"] for x in evidence))
        if key in seen:return
        seen.add(key); mode=BY_CODE[code]
        findings.append({"findingId":f"f-{len(findings)+1:03}","mastCode":code,"label":mode["label"],"eventIds":[x["eventId"] for x in evidence],"primaryEventId":evidence[0]["eventId"] if evidence else None,"agentIds":list(dict.fromkeys(by_id[x["eventId"]].agentId for x in evidence)),"assessment":assessment,"evidence":list(evidence),"counterEvidence":list(counter),"explanation":summary,"alternativeInterpretations":[],"detectorId":"cascade.deterministic","detectorVersion":"0.1.0","analysisVersion":"0.1.0"})
    # Optional structured Cascade contract fields. A finding reflects these recorded
    # fields, not independent validation of their truth. Natural-language interpretation
    # is intentionally not guessed by this deterministic pass.
    for e in ordered:
        m=e.metadata
        direct={"1.1":("taskSpecViolation","The trace explicitly records a task-specification violation."),"1.2":("roleSpecViolation","The trace explicitly records a role-specification violation."),"2.1":("conversationResetDespiteContinuity","The trace records a reset where continuity was required."),"2.2":("actedOnUnresolvedAmbiguity","The trace records an action taken while an ambiguity remained unresolved."),"2.5":("correctionIgnored","The trace explicitly records that a correction was ignored."),"3.1":("terminatedBeforeCompletion","The trace explicitly records termination before a required condition was met.")}
        for code,(key,reason) in direct.items():
            if m.get(key) is True:
                add(code,[_evidence(e)],reason+" The structured marker is trace-provided and was not independently audited.","supported")
        missing_context=_string_ids(m.get("missingContextEventIds"))
        if missing_context:
            add("1.4",[_evidence(e)],"The event records missing context references: "+", ".join(missing_context)+". This does not establish why the context is absent.","suspected")
        requested=m.get("requestedTaskId"); executed=m.get("executedTaskId")
        if requested is not None and executed is not None and str(requested)!=str(executed):
            add("2.3",[_evidence(e)],f"The structured task identifiers differ (requested {requested}; executed {executed}).","supported")
        required=set(_string_ids(m.get("requiredFacts"))); provided=set(_string_ids(m.get("providedFacts")))
        if required-provided and e.eventType in ("handoff","message"):
            add("2.4",[_evidence(e)],"The handoff record omits required fact identifiers: "+", ".join(sorted(required-provided))+". The trace does not establish intent, so this is a suspected withholding signal.","suspected")
        if m.get("declaredDecision") is not None and m.get("actionTaken") is not None and str(m["declaredDecision"]).strip().casefold()!=str(m["actionTaken"]).strip().casefold():
            add("2.6",[_evidence(e)],"The structured declared decision differs from the recorded action. This mismatch does not by itself establish that the action was harmful.","suspected")
        if m.get("terminatedBeforeCompletion") is True:
            add("3.1",[_evidence(e)],"The trace explicitly marks this termination as occurring before the completion condition.","supported")
    for terminal in [e for e in ordered if e.eventType=="termination"]:
        if terminal.metadata.get("terminationConditionMet") is True:
            later=[e for e in ordered if e.stepIndex>terminal.stepIndex]
            for e in later:
                add("1.5",[_evidence(terminal),_evidence(e)],"An event is recorded after a termination event whose condition was marked met. This may indicate termination-state propagation failure.","suspected")
    # 1.3 can be emitted from an explicit structured state comparison above; the
    # observed repeated-tool detector below is intentionally labeled suspected.
    for source,target,source_values,target_values in value_conflicts:
        ids=(source.eventId,target.eventId)
        if ("C.1",ids) in seen: continue
        seen.add(("C.1",ids))
        downstream_only=sorted(set(target_values)-set(source_values))
        findings.append({"findingId":f"f-{len(findings)+1:03}","mastCode":"C.1","label":"Recorded value contradiction","eventIds":list(ids),"primaryEventId":target.eventId,"agentIds":[source.agentId,target.agentId],"assessment":"supported","evidence":[_evidence(source),_evidence(target)],"counterEvidence":[],"explanation":f"Explicitly linked events record different date-like values. Source value(s): {', '.join(source_values)}; additional downstream value(s): {', '.join(downstream_only)}. This establishes a trace-text mismatch; it does not establish which value is correct or that the recipient relied on the source.","alternativeInterpretations":["The dependent event may refer to another source not captured in this trace."],"detectorId":"cascade.exact-value-difference","detectorVersion":"0.1.0","analysisVersion":"0.1.0"})
    # Identical tool calls are reported only when repeated input/result context gives no state change evidence.
    previous={}
    for e in ordered:
        if e.eventType not in ("tool_call","retry"):continue
        sig=(e.agentId,e.toolName or "",_text(e.input).strip().lower())
        if sig in previous and not (e.stateBefore != previous[sig].stateAfter and e.stateBefore is not None):
            add("1.3",[_evidence(previous[sig]),_evidence(e)],"The same agent recorded the same tool and input again. This establishes repetition; the trace does not establish whether it was unnecessary.","suspected")
        previous[sig]=e
    for e in candidates["terminal_success"]:
        last_failure,any_verification,last_success_step=terminal_evidence[e.eventId]
        if last_failure and not (last_success_step is not None and last_success_step>last_failure.stepIndex):
            add("3.2",[_evidence(last_failure),_evidence(e)],"A successful terminal status follows a recorded failure without a later successful verification event. This is a missed-verification signal, not proof the outcome was wrong.","suspected")
        elif not any_verification:
            add("3.2",[_evidence(e)],"A successful terminal status is recorded without a preceding verification event in this trace. Completeness is unknown.","suspected")
    for e in candidates["incorrect_verification"]:
        add("3.3",[_evidence(e)],"The verification event is marked failed while its recorded text includes a positive verification term.","suspected")
    # NetworkX models declared references; recipient candidates never count as proven propagation.
    dependency_graph=nx.DiGraph()
    dependency_graph.add_nodes_from(by_id)
    dependency_graph.add_edges_from((edge["source"],edge["target"]) for edge in edges if edge["observed_or_inferred"]=="observed")
    if not nx.is_directed_acyclic_graph(dependency_graph): diagnostics.append("Dependency graph contains a directed cycle")
    # Scores rank deterministic evidence counts only; avoid presenting them as probabilities.
    score_by_event=defaultdict(int)
    for f in findings:
        for eid in f["eventIds"]: score_by_event[eid]+=1
    rankings=[{"eventId":eid,"agentId":by_id[eid].agentId,"findingCount":score,"basis":"count of linked deterministic findings; not a probability"} for eid,score in sorted(score_by_event.items(),key=lambda kv:(-kv[1],by_id[kv[0]].stepIndex))]
    cascades,propagation_edges,cascade_diagnostics=measure_cascades(ordered)
    durations=[]
    for event in ordered:
        try:value=float(event.durationMs)
        except (TypeError,ValueError):continue
        if math.isfinite(value) and value>=0:durations.append(value)
    if durations:
        duration_frame=pl.DataFrame({"duration_ms":durations})
        median_ms,p95_ms=duration_frame.select(pl.col("duration_ms").median(),pl.col("duration_ms").quantile(0.95)).row(0)
    else:median_ms=p95_ms=None
    duration_summary={"recordedEventCount":len(durations),"medianMs":median_ms,"p95Ms":p95_ms}
    report={"traceId":ordered[0].traceId if ordered else "empty-trace","traceContentHash":ordered[0].provenance.get("traceContentHash") if ordered else None,"analysisVersion":"0.1.0","taxonomyVersion":"MAST-publication-taxonomy-1","generatedAt":datetime.now().astimezone().isoformat(),"summary":{"eventCount":len(ordered),"agentCount":len({e.agentId for e in ordered}),"findingCount":len(findings),"supportedCount":sum(f["assessment"]=="supported" for f in findings),"suspectedCount":sum(f["assessment"]=="suspected" for f in findings),"insufficientEvidence":len(findings)==0,"importErrorCount":len(import_errors or []),"duplicateEventIds":duplicate_ids},"events":[e.to_dict() for e in ordered],"findings":findings,"dependencyEdges":edges,"propagationEdges":propagation_edges,"cascades":cascades,"durationSummary":duration_summary,"diagnostics":diagnostics+cascade_diagnostics,"attributionCandidates":rankings,"limitations":["Only deterministic structural signals are implemented in this local engine.","Cascade metrics are calculated only from explicit trace annotations; the annotations are not independently verified.","A dependency edge records a declared relationship; it does not establish that an error propagated.","Unobserved context, task requirements, and trace omissions cannot be inferred.","Attribution ranks count linked deterministic findings and are not confidence probabilities."]}
    return redact_value(report)
