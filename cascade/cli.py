"""Standalone command line for local trace inspection."""
from __future__ import annotations
import argparse
import json
import socket
import sys
from pathlib import Path
from .analysis import analyze
from .model import load_trace
from .redaction import redact_value
from .taxonomy import MAST
from integrations.langgraph.adapter import adapt_updates

def _markdown(report: dict) -> str:
    s=report["summary"]
    lines=[f"# Cascade investigation: {report['traceId']}","",f"Generated: {report['generatedAt']}",f"Trace SHA-256: `{report.get('traceContentHash') or 'unavailable'}`","",f"Events: {s['eventCount']} · Agents: {s['agentCount']} · Findings: {s['findingCount']}","", "## Findings"]
    if not report["findings"]:lines += ["", "Insufficient evidence for a failure attribution."]
    for finding in report["findings"]:
        lines += ["",f"### {finding['mastCode']} {finding['label']} — {finding['assessment']}","",finding["explanation"],"", "Evidence:"]
        for evidence in finding["evidence"]:
            where=f"line {evidence['sourceLine']}" if evidence.get("sourceLine") is not None else evidence["eventId"]
            lines.append(f"- `{where}` / `{evidence['eventId']}`: {evidence['excerpt']}")
    if report.get("cascades"):
        lines += ["", "## Explicit cascade annotations", ""]
        for cascade in report["cascades"]:
            lines.append(f"- Origin `{cascade['originEventId']}`: radius {cascade['cascadeRadiusHops']} hops, blast radius {cascade['blastRadiusEvents']} events, agents reached {cascade['agentReach']}; annotation unverified.")
    lines += ["", "## Limitations", ""] + [f"- {item}" for item in report["limitations"]]
    return "\n".join(lines)

def _write(output: str | None, content: str):
    if output:Path(output).write_text(content+"\n",encoding="utf-8")
    else:print(content)

def _load(path: str):
    try:return load_trace(path)
    except Exception as exc:
        print(f"Import error: {exc}",file=sys.stderr)
        raise SystemExit(2)

def _dot(report: dict, include_inferred: bool=False) -> str:
    lines=["digraph cascade {","  rankdir=LR;","  node [shape=box];"]
    def quoted(value):
        return '"'+str(value).replace("\\","\\\\").replace('"','\\"').replace("\n","\\n").replace("\r","\\r")+'"'
    for event in report["events"]:
        label=f"{event['agentName']}\n{event['eventType']} #{event['stepIndex']}"
        lines.append(f'  {quoted(event["eventId"])} [label={quoted(label)}];')
    for edge in report["dependencyEdges"]:
        if edge["observed_or_inferred"]=="inferred" and not include_inferred:continue
        a=quoted(edge["source"])
        b=quoted(edge["target"])
        style="dashed" if edge["observed_or_inferred"]=="inferred" else "solid"
        lines.append(f'  {a} -> {b} [style={style}, label={quoted(edge["relationship"])}];')
    return "\n".join(lines+["}"])

def _parser():
    parser=argparse.ArgumentParser(prog="cascade",description="Evidence-first multi-agent execution investigation")
    sub=parser.add_subparsers(dest="command",required=True)
    validate=sub.add_parser("validate",help="validate and normalize a trace");validate.add_argument("trace")
    analyze_cmd=sub.add_parser("analyze",help="analyze trace and print a JSON report");analyze_cmd.add_argument("trace");analyze_cmd.add_argument("--output","-o");analyze_cmd.add_argument("--markdown",action="store_true")
    report=sub.add_parser("report",help="write a redacted investigation report");report.add_argument("trace");report.add_argument("--format",choices=("json","markdown"),default="markdown");report.add_argument("--output","-o")
    inspect=sub.add_parser("inspect",help="inspect events at a recorded step");inspect.add_argument("trace");inspect.add_argument("--step",type=int,required=True)
    graph=sub.add_parser("graph",help="export declared trace dependencies as Graphviz DOT");graph.add_argument("trace");graph.add_argument("--format",choices=("dot",),default="dot");graph.add_argument("--include-inferred",action="store_true");graph.add_argument("--output","-o")
    compare=sub.add_parser("compare",help="compare trace summaries without claiming causal equivalence");compare.add_argument("trace_a");compare.add_argument("trace_b");compare.add_argument("--output","-o")
    redact=sub.add_parser("redact",help="write normalized JSONL with common credentials masked");redact.add_argument("trace");redact.add_argument("--output","-o",required=True)
    imp=sub.add_parser("import",help="convert a recorded framework stream to canonical JSONL");imp.add_argument("trace");imp.add_argument("--adapter",choices=("langgraph-stream-v2",),required=True);imp.add_argument("--output","-o",required=True)
    sub.add_parser("taxonomy",help="list the 14 MAST taxonomy entries")
    serve=sub.add_parser("serve",help="start the local analysis API");serve.add_argument("--host",default="127.0.0.1");serve.add_argument("--port",type=int,default=8000)
    return parser

def main(argv=None):
    args=_parser().parse_args(argv)
    if args.command=="taxonomy":print(json.dumps(MAST,indent=2,ensure_ascii=False));return 0
    if args.command=="serve":
        import uvicorn
        print(f"Cascade analysis API: http://{args.host}:{args.port}")
        uvicorn.run("cascade.server:app",host=args.host,port=args.port)
        return 0
    if args.command=="compare":
        events,errors=_load(args.trace_a);report=analyze(events,errors)
        other_events,other_errors=_load(args.trace_b);other=analyze(other_events,other_errors)
        comparison={"comparisonType":"recorded summary; not a controlled topology experiment","a":{"traceId":report["traceId"],**report["summary"]},"b":{"traceId":other["traceId"],**other["summary"]},"findingCodesA":[x["mastCode"] for x in report["findings"]],"findingCodesB":[x["mastCode"] for x in other["findings"]]}
        _write(args.output,json.dumps(comparison,indent=2,ensure_ascii=False));return 0
    if args.command=="import":
        try:
            payload=json.loads(Path(args.trace).read_text(encoding="utf-8"))
        except (OSError,json.JSONDecodeError) as exc:
            print(f"Import error: {exc}",file=sys.stderr);return 2
        if isinstance(payload,list):chunks=payload;trace_id=Path(args.trace).stem
        elif isinstance(payload,dict) and isinstance(payload.get("chunks"),list):chunks=payload["chunks"];trace_id=str(payload.get("traceId") or Path(args.trace).stem)
        else:
            print("Import error: expected a JSON array or an object containing a chunks array",file=sys.stderr);return 2
        events,diagnostics=adapt_updates(chunks,trace_id,Path(args.trace).name)
        with Path(args.output).open("w",encoding="utf-8") as handle:
            for event in events:handle.write(json.dumps(event.to_dict(),ensure_ascii=False)+"\n")
        for diagnostic in diagnostics:print(diagnostic,file=sys.stderr)
        print(f"Imported {len(events)} events to {args.output}")
        return 1 if diagnostics else 0
    events,errors=_load(args.trace)
    if args.command=="validate":
        for error in errors:print(error,file=sys.stderr)
        print(f"Validated {len(events)} events; {len(errors)} malformed records.")
        return 1 if errors else 0
    if args.command=="redact":
        if errors:
            print("Refusing to write a redacted copy because the input contains malformed records.",file=sys.stderr)
            for error in errors:print(error,file=sys.stderr)
            return 1
        with Path(args.output).open("w",encoding="utf-8") as handle:
            for event in events:handle.write(json.dumps(redact_value(event.to_dict()),ensure_ascii=False)+"\n")
        print(f"Wrote redacted JSONL: {args.output}")
        return 0
    report=analyze(events,errors)
    if args.command=="analyze":
        content=_markdown(report) if args.markdown else json.dumps(report,indent=2,ensure_ascii=False)
        _write(args.output,content);return 0
    if args.command=="report":
        content=json.dumps(report,indent=2,ensure_ascii=False) if args.format=="json" else _markdown(report)
        _write(args.output,content);return 0
    if args.command=="inspect":
        selected=[event for event in events if event.stepIndex==args.step]
        related=[finding for finding in report["findings"] if any(eid in {e.eventId for e in selected} for eid in finding["eventIds"])]
        print(json.dumps({"step":args.step,"events":[e.to_dict() for e in selected],"findings":related},indent=2,ensure_ascii=False))
        return 0 if selected else 1
    if args.command=="graph":
        _write(args.output,_dot(report,args.include_inferred));return 0
    return 2

if __name__=="__main__":raise SystemExit(main())
