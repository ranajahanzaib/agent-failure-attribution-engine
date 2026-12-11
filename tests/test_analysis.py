import json
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from cascade.analysis import analyze
from cascade.model import load_trace, normalize_event
from cascade.cascade import measure_cascades
from cascade.cli import main

ROOT=Path(__file__).resolve().parents[1]

class AnalysisTests(unittest.TestCase):
    def test_demo_links_findings_to_source_lines(self):
        events,errors=load_trace(str(ROOT/"fixtures/failed-runs/research-handoff.jsonl"))
        report=analyze(events,errors)
        self.assertEqual(report["summary"]["eventCount"],6)
        self.assertTrue(report["findings"])
        self.assertTrue(all(ev["sourceLine"] for f in report["findings"] for ev in f["evidence"]))
        self.assertTrue(all(ev["eventId"] in {e.eventId for e in events} for f in report["findings"] for ev in f["evidence"]))

    def test_abstains_without_a_signal(self):
        e=normalize_event({"traceId":"ok","eventId":"x","stepIndex":0,"agentId":"a","eventType":"message","output":"hello","status":"success"},0,"ok")
        report=analyze([e])
        self.assertTrue(report["summary"]["insufficientEvidence"])
        self.assertEqual(report["findings"],[])

    def test_unknown_type_is_preserved(self):
        e=normalize_event({"eventType":"vendor_magic","vendorField":3},0,"t")
        self.assertEqual(e.eventType,"unknown")
        self.assertEqual(e.metadata["sourceEventType"],"vendor_magic")
        self.assertEqual(e.metadata["vendorField"],3)

    def test_jsonl_malformed_row_reports_line(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"trace.jsonl"
            p.write_text('{"eventId":"a","eventType":"message"}\nnot-json\n',encoding="utf-8")
            events,errors=load_trace(str(p))
            self.assertEqual(len(events),1)
            self.assertIn("Line 2",errors[0])

    def test_cli_import_langgraph_v2_updates(self):
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/"stream.json"
            target=Path(d)/"canonical.jsonl"
            source.write_text(json.dumps({"traceId":"graph-1","chunks":[{"type":"updates","ns":[],"data":{"planner":{"answer":"42"},"worker":{"ok":True}}},{"type":"custom","ns":[],"data":{"note":"preserved"}}]}),encoding="utf-8")
            stdout=io.StringIO();stderr=io.StringIO()
            with redirect_stdout(stdout):
                from contextlib import redirect_stderr
                with redirect_stderr(stderr):
                    code=main(["import",str(source),"--adapter","langgraph-stream-v2","--output",str(target)])
            records=[json.loads(line) for line in target.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(code,1)
            self.assertEqual([row["eventType"] for row in records],["state_update","state_update","unknown"])
            self.assertEqual(records[0]["traceId"],"graph-1")
            self.assertEqual(records[1]["metadata"]["langgraph"]["nodeName"],"worker")
            self.assertNotIn("sourceLine",records[2]["provenance"])
            self.assertIn("preserved as unknown",stderr.getvalue())

    def test_explicit_dependency_is_observed_not_causality(self):
        a=normalize_event({"eventId":"a","eventType":"message"},0,"t")
        b=normalize_event({"eventId":"b","eventType":"message","dependencyEventIds":["a"]},1,"t")
        edge=analyze([a,b])["dependencyEdges"][0]
        self.assertEqual(edge["observed_or_inferred"],"observed")
        self.assertEqual(edge["relationship"],"declared_dependency")

    def test_ambiguous_fixture_abstains(self):
        events,errors=load_trace(str(ROOT/"fixtures/ambiguous-runs/unlinked-errors.jsonl"))
        report=analyze(events,errors)
        self.assertTrue(report["summary"]["insufficientEvidence"])

    def test_successful_fixture_has_no_false_signal(self):
        events,errors=load_trace(str(ROOT/"fixtures/successful-runs/review-verified.jsonl"))
        report=analyze(events,errors)
        self.assertFalse(errors)
        self.assertEqual(report["findings"],[])

    def test_explicit_annotations_keep_evidence_links(self):
        fields={"taskSpecViolation":True,"roleSpecViolation":True,"missingContextEventIds":["earlier-7"],"conversationResetDespiteContinuity":True,"actedOnUnresolvedAmbiguity":True,"requestedTaskId":"task-a","executedTaskId":"task-b","requiredFacts":["source","date"],"providedFacts":["source"],"correctionIgnored":True,"declaredDecision":"stop","actionTaken":"continue","terminatedBeforeCompletion":True}
        e=normalize_event({"eventId":"annotated","eventType":"handoff","metadata":fields},0,"t")
        report=analyze([e])
        codes={f["mastCode"] for f in report["findings"]}
        self.assertTrue({"1.1","1.2","1.4","2.1","2.2","2.3","2.4","2.5","2.6","3.1"}.issubset(codes))
        self.assertTrue(all(ev["eventId"]=="annotated" for f in report["findings"] for ev in f["evidence"]))

    def test_all_mast_modes_have_a_narrow_rule_trigger(self):
        records=[
          {"eventId":"retry-1","stepIndex":1,"agentId":"tooler","eventType":"tool_call","toolName":"lookup","input":{"q":"item"},"status":"failure"},
          {"eventId":"retry-2","stepIndex":2,"agentId":"tooler","eventType":"tool_call","toolName":"lookup","input":{"q":"item"},"status":"success"},
          {"eventId":"annotated","stepIndex":3,"agentId":"handoff","eventType":"handoff","metadata":{"taskSpecViolation":True,"roleSpecViolation":True,"missingContextEventIds":["old-context"],"conversationResetDespiteContinuity":True,"actedOnUnresolvedAmbiguity":True,"requestedTaskId":"asked","executedTaskId":"did","requiredFacts":["source","date"],"providedFacts":["source"],"correctionIgnored":True,"declaredDecision":"stop","actionTaken":"continue","terminatedBeforeCompletion":True}},
          {"eventId":"stop","stepIndex":4,"agentId":"coord","eventType":"termination","status":"success","metadata":{"terminationConditionMet":True}},
          {"eventId":"check","stepIndex":5,"agentId":"verify","eventType":"verification","status":"failure","output":"Verified successfully"},
          {"eventId":"done","stepIndex":6,"agentId":"coord","eventType":"termination","status":"success"},
        ]
        events=[normalize_event(x,i,"t") for i,x in enumerate(records)]
        found={f["mastCode"] for f in analyze(events)["findings"]}
        self.assertTrue({f"{category}.{mode}" for category,modes in ((1,(1,2,3,4,5)),(2,(1,2,3,4,5,6)),(3,(1,2,3))) for mode in modes}.issubset(found))

    def test_legitimate_retry_with_state_change_is_not_flagged_as_repetition(self):
        first=normalize_event({"eventId":"r1","stepIndex":1,"agentId":"a","eventType":"tool_call","toolName":"search","input":"query","stateAfter":{"cursor":1}},0,"t")
        retry=normalize_event({"eventId":"r2","stepIndex":2,"agentId":"a","eventType":"tool_call","toolName":"search","input":"query","stateBefore":{"cursor":2}},1,"t")
        report=analyze([first,retry])
        self.assertNotIn("1.3",{x["mastCode"] for x in report["findings"]})

    def test_explicit_cascade_metrics_follow_branches(self):
        def event(eid,step,agent,cascade,timestamp):
            return normalize_event({"eventId":eid,"stepIndex":step,"agentId":agent,"timestamp":timestamp,"eventType":"message","metadata":{"cascade":cascade}},step,"t")
        events=[event("root",0,"a",{"introducesError":True},"2026-12-09T00:00:00Z"),event("middle",1,"b",{"errorOriginEventId":"root","propagatesFromEventId":"root","detectsErrorOriginIds":["root"]},"2026-12-09T00:00:01Z"),event("left",2,"c",{"errorOriginEventId":"root","propagatesFromEventId":"middle","recoversErrorOriginIds":["root"],"recoveryVerified":True},"2026-12-09T00:00:02Z"),event("right",2,"d",{"errorOriginEventId":"root","propagatesFromEventId":"middle","reachesOutcomeOriginIds":["root"]},"2026-12-09T00:00:03Z")]
        cascades,edges,diagnostics=measure_cascades(events)
        self.assertFalse(diagnostics)
        self.assertEqual(len(edges),3)
        self.assertEqual(cascades[0]["cascadeRadiusHops"],2)
        self.assertEqual(cascades[0]["blastRadiusEvents"],3)
        self.assertEqual(cascades[0]["agentReach"],3)
        self.assertEqual(cascades[0]["timeToDetectionMs"],1000)
        self.assertEqual(cascades[0]["timeToContainmentMs"],2000)
        self.assertEqual(cascades[0]["outcomeExposure"],"observed")

    def test_report_redacts_secrets_from_payload_and_exports(self):
        fake_token="sk-proj-"+"x"*24
        api_key_name="api"+"Key"
        fake_key_value="synthetic-"+"test-secret-value"
        event=normalize_event({"eventId":"secret","eventType":"message","output":"token "+fake_token+" and Bearer abc.def","metadata":{api_key_name:fake_key_value}},0,"t")
        report=analyze([event])
        encoded=json.dumps(report)
        self.assertNotIn(fake_token,encoded)
        self.assertNotIn(fake_key_value,encoded)
        self.assertIn("[REDACTED]",encoded)
        bad=normalize_event({"eventId":"bad","eventType":"error","status":"failure","output":"verbatim credential "+fake_token,"metadata":{api_key_name:fake_key_value}},0,"t")
        terminal=normalize_event({"eventId":"done","stepIndex":1,"eventType":"termination","status":"success"},1,"t")
        encoded=json.dumps(analyze([bad,terminal]))
        self.assertNotIn(fake_token,encoded)
        self.assertNotIn(fake_key_value,encoded)

    def test_cli_graph_and_compare_are_available(self):
        trace=str(ROOT/"fixtures/failed-runs/research-handoff.jsonl")
        output=io.StringIO()
        with redirect_stdout(output): self.assertEqual(main(["graph",trace]),0)
        self.assertIn("digraph cascade",output.getvalue())
        output=io.StringIO()
        with redirect_stdout(output): self.assertEqual(main(["compare",trace,trace]),0)
        self.assertIn("not a controlled topology experiment",output.getvalue())

    def test_cli_redact_writes_safe_canonical_jsonl(self):
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/"secret.json"
            target=Path(d)/"redacted.jsonl"
            fake_token="sk-proj-"+"x"*24
            source.write_text(json.dumps({"traceId":"t","events":[{"eventId":"secret","agentId":"a","eventType":"message","output":fake_token}]}),encoding="utf-8")
            with redirect_stdout(io.StringIO()): self.assertEqual(main(["redact",str(source),"--output",str(target)]),0)
            self.assertNotIn(fake_token,target.read_text(encoding="utf-8"))
            self.assertIn("[REDACTED TOKEN]",target.read_text(encoding="utf-8"))

if __name__=="__main__": unittest.main()
