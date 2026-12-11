"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { AnimatePresence, motion } from "motion/react";
import { Activity, ArrowDownToLine, ArrowUpRight, Check, CircleHelp, FileUp, Moon, Search, ShieldAlert, Sun, Waypoints } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { CascadeGraph } from "@/components/cascade-graph";
import { EventTable } from "@/components/event-table";
import { TraceVisuals } from "@/components/trace-visuals";
import type { Evidence, Finding, TraceReport } from "@/lib/types";

type ImportResult = { filename: string; report?: TraceReport; error?: string };

async function getDemo(): Promise<TraceReport> {
  const response = await fetch("/api/demo", { cache: "no-store" });
  const body = await response.json();
  if (!response.ok) throw new Error(body.error ?? "Could not load the demo trace.");
  return body as TraceReport;
}

async function importFiles(files: FileList): Promise<ImportResult[]> {
  const form = new FormData();
  Array.from(files).forEach((file) => form.append("files", file));
  const response = await fetch("/api/analyze", { method: "POST", body: form });
  const body = await response.json();
  if (!response.ok) throw new Error(body.error ?? "Import failed.");
  return body.results as ImportResult[];
}

function Metric({ label, value, note, accent = "text-teal-200" }: { label: string; value: string | number; note: string; accent?: string }) {
  return <Card className="metric-card"><CardContent className="p-4 sm:p-5">
    <p className="text-[10px] font-semibold uppercase tracking-[.16em] text-slate-500">{label}</p>
    <p className={`mt-3 text-3xl font-semibold tracking-tight ${accent}`}>{value}</p>
    <p className="mt-1 text-xs text-slate-500">{note}</p>
  </CardContent></Card>;
}

export function InvestigationApp() {
  const demoQuery = useQuery({ queryKey: ["demo-trace"], queryFn: getDemo });
  const [selectedReport, setSelectedReport] = useState<TraceReport | null>(null);
  const report = selectedReport ?? demoQuery.data ?? null;
  const [activeFinding, setActiveFinding] = useState<Finding | null>(null);
  const [activeEvent, setActiveEvent] = useState<string | null>(null);
  const [filter, setFilter] = useState("");
  const [importHistory, setImportHistory] = useState<ImportResult[]>([]);
  const [theme, setTheme] = useState<"dark" | "light">("dark");
  const fileInput = useRef<HTMLInputElement>(null);
  const importMutation = useMutation({ mutationFn: importFiles, onSuccess: (results) => {
    setImportHistory(results.filter((result) => result.report));
    const first = results.find((result) => result.report)?.report;
    if (first) { setSelectedReport(first); setActiveFinding(null); setActiveEvent(null); }
  } });

  useEffect(() => { document.documentElement.dataset.theme = theme; }, [theme]);

  const events = useMemo(() => (report?.events ?? []).filter((event) => `${event.agentName} ${event.eventType} ${event.eventId}`.toLowerCase().includes(filter.toLowerCase())), [report, filter]);
  const failureEvents = report?.events.filter((event) => event.status === "failure").length ?? 0;
  const rootCascade = report?.cascades[0];
  const selectedEvidence: Evidence[] = activeFinding?.evidence ?? report?.events.filter((event) => event.eventId === activeEvent).map((event) => ({ eventId: event.eventId, excerpt: JSON.stringify(event, null, 2) })) ?? [];
  const selectEvent = (eventId: string) => { setActiveFinding(null); setActiveEvent(eventId); };
  const selectFinding = (finding: Finding) => { setActiveEvent(null); setActiveFinding(finding); };
  const title = report?.traceId ?? "Loading trace";

  function exportReport() {
    if (!report) return;
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: "application/json" });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = `${report.traceId}-report.json`;
    link.click();
    URL.revokeObjectURL(link.href);
  }

  return <main className={`min-h-screen px-4 pb-12 pt-5 text-slate-100 sm:px-7 lg:px-10 ${theme === "light" ? "light-shell" : ""}`}>
    <div className="mx-auto max-w-[1440px]">
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800/80 pb-5">
        <a href="#top" className="flex items-center gap-3" aria-label="Cascade Forensics home">
          <span className="grid size-10 place-items-center rounded-xl bg-teal-300 text-slate-950"><Waypoints size={21} /></span>
          <span><strong className="block text-sm font-semibold tracking-wide">CASCADE</strong><span className="text-[10px] uppercase tracking-[.18em] text-slate-500">Multi-agent forensics</span></span>
        </a>
        <nav className="hidden items-center gap-1 md:flex" aria-label="Main navigation">
          <a className="nav-link active" href="#investigation">Investigation</a><a className="nav-link" href="#events">Trace events</a><a className="nav-link" href="#cascade">Cascades</a><a className="nav-link" href="#method">Method</a>
        </nav>
        <div className="flex items-center gap-2">
          <Button variant="ghost" size="icon" aria-label="Toggle color theme" onClick={() => setTheme(theme === "dark" ? "light" : "dark")}>{theme === "dark" ? <Sun size={17} /> : <Moon size={17} />}</Button>
          <Button variant="secondary" size="sm" onClick={() => fileInput.current?.click()} disabled={importMutation.isPending}><FileUp size={15} />{importMutation.isPending ? "Importing" : "Import traces"}</Button>
          <input ref={fileInput} className="sr-only" type="file" accept=".json,.jsonl,application/json" multiple aria-label="Select trace files" onChange={(event) => { if (event.target.files?.length) importMutation.mutate(event.target.files); event.target.value = ""; }} />
          <Button size="sm" onClick={exportReport} disabled={!report}><ArrowDownToLine size={15} />Export report</Button>
        </div>
      </header>

      <section id="top" className="flex flex-col justify-between gap-6 py-8 md:flex-row md:items-end md:py-10">
        <div><div className="mb-3 flex items-center gap-2 text-xs font-medium uppercase tracking-[.18em] text-teal-300"><Activity size={14} />Evidence-linked analysis</div>
          <h1 className="max-w-3xl text-3xl font-semibold tracking-tight sm:text-4xl">Trace where the failure traveled.</h1>
          <p className="mt-3 max-w-2xl text-sm leading-6 text-slate-400">Explore recorded events, inspect deterministic signals, and separate declared dependencies from inferred recipient candidates.</p>
        </div>
        <div className="flex items-center gap-3 rounded-xl border border-slate-800 bg-slate-950/70 px-4 py-3 text-xs text-slate-400">
          <span className="size-2 rounded-full bg-teal-300 shadow-[0_0_12px_#5eead4]" />Local analysis
          <span className="text-slate-700">/</span><span className="font-mono text-slate-300">{title}</span>
        </div>
      </section>

      {demoQuery.isError && !report && <Card className="mb-6 border-rose-900/70"><CardContent className="flex items-center gap-3 text-sm text-rose-200"><ShieldAlert size={17} />{demoQuery.error.message}</CardContent></Card>}
      {importMutation.isError && <Card className="mb-5 border-rose-900/70"><CardContent className="text-sm text-rose-200" role="alert">{importMutation.error.message}</CardContent></Card>}
      {importHistory.some((item) => item.error) && <Card className="mb-5 border-amber-900/60"><CardContent className="text-sm text-amber-200">{importHistory.filter((item) => item.error).map((item) => `${item.filename}: ${item.error}`).join(" · ")}</CardContent></Card>}

      {importHistory.length > 0 && <div className="mb-5 flex flex-wrap items-center gap-2 text-xs text-slate-400" aria-label="Recent imports">Recent imports:
        {importHistory.map((item) => <Button key={item.filename} variant="secondary" size="sm" onClick={() => { if (item.report) { setSelectedReport(item.report); setActiveFinding(null); } }}>{item.filename}</Button>)}
      </div>}

      {report ? <>
        <section className="grid grid-cols-2 gap-3 lg:grid-cols-4 lg:gap-4" aria-label="Trace summary">
          <Metric label="Events inspected" value={report.summary.eventCount} note={`${report.summary.agentCount} agents in this trace`} />
          <Metric label="Failure signals" value={report.summary.findingCount} note={`${report.summary.supportedCount} supported · ${report.summary.suspectedCount} suspected`} accent={report.summary.findingCount ? "text-amber-200" : "text-teal-200"} />
          <Metric label="Recorded failures" value={failureEvents} note="Event status only" accent="text-rose-200" />
          <Metric label="Cascade reach" value={rootCascade ? `${rootCascade.agentReach} agents` : "Unrecorded"} note={rootCascade ? `${rootCascade.blastRadiusEvents} annotated downstream events` : "Requires explicit annotations"} accent="text-sky-200" />
        </section>

        <section id="investigation" className="mt-5 grid gap-5 xl:grid-cols-[1.25fr_.75fr]">
          <Card>
            <CardHeader><div><h2 className="text-sm font-semibold">Execution dependency graph</h2><p className="mt-1 text-xs text-slate-500">Select an event to open its record. Dashed links are recipient candidates.</p></div><span className="rounded-full border border-slate-700 px-2.5 py-1 text-[10px] uppercase tracking-wider text-slate-400">React Flow</span></CardHeader>
            <CardContent className="p-3"><CascadeGraph report={report} onSelect={selectEvent} /></CardContent>
          </Card>
          <Card>
            <CardHeader><div><h2 className="text-sm font-semibold">Failure findings</h2><p className="mt-1 text-xs text-slate-500">Deterministic signals linked to trace evidence</p></div><span className="rounded-full border border-slate-700 px-2.5 py-1 text-[10px] uppercase tracking-wider text-teal-200">{report.findings.length} signals</span></CardHeader>
            <CardContent className="max-h-[390px] space-y-2 overflow-auto p-3">
              {report.findings.length ? report.findings.map((finding, index) => <motion.button key={finding.findingId} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: Math.min(index * 0.04, 0.28) }} onClick={() => selectFinding(finding)} className={`w-full rounded-xl border p-3 text-left transition ${activeFinding?.findingId === finding.findingId ? "border-teal-500/70 bg-teal-950/30" : "border-slate-800 bg-slate-900/50 hover:border-slate-700"}`}>
                <div className="flex items-center justify-between gap-3"><span className="text-xs font-semibold text-slate-200"><span className="mr-2 font-mono text-teal-300">{finding.mastCode}</span>{finding.label}</span><span className={`rounded-full px-2 py-1 text-[9px] uppercase tracking-wider ${finding.assessment === "supported" ? "bg-teal-950 text-teal-200" : "bg-amber-950/80 text-amber-200"}`}>{finding.assessment}</span></div>
                <p className="mt-2 line-clamp-2 text-xs leading-5 text-slate-400">{finding.explanation}</p><span className="mt-2 block font-mono text-[10px] text-slate-600">{finding.eventIds.join(" · ")}</span>
              </motion.button>) : <div className="rounded-xl border border-dashed border-slate-800 px-4 py-10 text-center"><Check className="mx-auto text-teal-300" size={21} /><p className="mt-3 text-sm text-slate-300">No deterministic signals found</p><p className="mt-1 text-xs text-slate-500">The engine abstains when the trace has no matching structural evidence.</p></div>}
            </CardContent>
          </Card>
        </section>

        <AnimatePresence>
          {(activeFinding || activeEvent) && <motion.section id="evidence" initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }} exit={{ opacity: 0, height: 0 }} className="mt-5 overflow-hidden">
            <Card className="border-teal-900/60"><CardHeader><div><h2 className="text-sm font-semibold">Evidence inspector</h2><p className="mt-1 text-xs text-slate-500">Source excerpts from recorded events</p></div><Button variant="ghost" size="sm" onClick={() => { setActiveFinding(null); setActiveEvent(null); }}>Close</Button></CardHeader>
              <CardContent className="grid gap-3 md:grid-cols-2">{selectedEvidence.map((evidence) => <div key={evidence.eventId} className="rounded-xl border border-slate-800 bg-slate-900/60 p-4"><div className="mb-2 flex items-center justify-between text-[10px] uppercase tracking-wider text-slate-500"><span className="font-mono text-teal-300">{evidence.eventId}</span><span>{evidence.sourceLine ? `Line ${evidence.sourceLine}` : "Recorded event"}</span></div><p className="whitespace-pre-wrap break-words text-xs leading-5 text-slate-300">{evidence.excerpt}</p></div>)}</CardContent>
            </Card>
          </motion.section>}
        </AnimatePresence>

        <section className="mt-5"><Card><CardHeader><div><h2 className="text-sm font-semibold">Trace signals over time</h2><p className="mt-1 text-xs text-slate-500">Recorded statuses and findings; no causal inference</p></div><span className="rounded-full border border-slate-700 px-2.5 py-1 text-[10px] uppercase tracking-wider text-slate-400">D3 · ECharts</span></CardHeader><CardContent><TraceVisuals report={report} /></CardContent></Card></section>

        <section id="cascade" className="mt-5 grid gap-5 xl:grid-cols-[.9fr_1.1fr]">
          <Card><CardHeader><div><h2 className="text-sm font-semibold">Cascade measurements</h2><p className="mt-1 text-xs text-slate-500">Computed from explicit trace annotations</p></div><span className="rounded-full border border-amber-900/70 bg-amber-950/40 px-2.5 py-1 text-[10px] uppercase tracking-wider text-amber-200">Unverified annotation</span></CardHeader><CardContent>
            {report.cascades.length ? report.cascades.map((cascade) => <div key={cascade.originEventId} className="grid grid-cols-2 gap-3 sm:grid-cols-3">{[["Origin", cascade.originEventId], ["Radius", `${cascade.cascadeRadiusHops} hops`], ["Blast radius", `${cascade.blastRadiusEvents} events`], ["Agent reach", cascade.agentReach], ["Handoff reach", cascade.handoffReach], ["Outcome", cascade.outcomeExposure]].map(([label, value]) => <div key={label} className="rounded-lg bg-slate-900/70 p-3"><span className="block text-[10px] uppercase tracking-wider text-slate-500">{label}</span><span className="mt-2 block truncate text-sm font-medium text-slate-200">{value}</span></div>)}</div>) : <p className="rounded-xl border border-dashed border-slate-800 p-5 text-sm leading-6 text-slate-500">No explicit propagation annotations are present. Event order and dependency links alone do not prove an error cascade.</p>}
          </CardContent></Card>
          <Card id="events"><CardHeader><div><h2 className="text-sm font-semibold">Trace events</h2><p className="mt-1 text-xs text-slate-500">Virtualized event list · {events.length} shown</p></div><label className="flex h-9 items-center gap-2 rounded-lg border border-slate-800 bg-slate-900 px-3 text-slate-500"><Search size={14} /><input value={filter} onChange={(event) => setFilter(event.target.value)} placeholder="Filter events" className="w-28 bg-transparent text-xs text-slate-200 outline-none placeholder:text-slate-600 sm:w-40" /></label></CardHeader><EventTable events={events} onSelect={selectEvent} /></Card>
        </section>

        {report.diagnostics.length > 0 && <section className="mt-5"><Card><CardHeader><div><h2 className="text-sm font-semibold">Trace diagnostics</h2><p className="mt-1 text-xs text-slate-500">Import and graph observations</p></div><CircleHelp size={17} className="text-slate-500" /></CardHeader><CardContent><ul className="space-y-2 text-xs text-slate-400">{report.diagnostics.map((diagnostic) => <li key={diagnostic} className="flex gap-2"><ArrowUpRight size={13} className="mt-0.5 shrink-0 text-amber-300" />{diagnostic}</li>)}</ul></CardContent></Card></section>}
        <section id="method" className="mt-5 rounded-2xl border border-slate-800/80 bg-slate-950/40 p-5"><div className="flex items-center gap-2 text-xs font-medium text-slate-300"><ShieldAlert size={15} className="text-amber-300" />Evidence boundaries</div><p className="mt-2 max-w-5xl text-xs leading-6 text-slate-500">Findings are conservative leads for human review. Declared dependencies are observed references; recipient links are candidates. Cascade metrics reflect trace annotations and are not independently verified. Missing events or context cannot be inferred.</p><div className="mt-4 flex flex-wrap gap-x-5 gap-y-2 text-[10px] uppercase tracking-wider text-slate-600"><span>{report.analysisVersion ?? "Deterministic engine"}</span><span>{report.generatedAt ? new Date(report.generatedAt).toLocaleString() : ""}</span><span>Local only</span></div></section>
      </> : <div className="grid min-h-[360px] place-items-center text-slate-500">Loading investigation…</div>}
      <footer className="mt-8 flex flex-wrap justify-between gap-2 border-t border-slate-800/70 pt-4 text-[10px] uppercase tracking-wider text-slate-600"><span>Cascade Forensics · local analysis</span><span className="flex items-center gap-1.5"><span className="size-1.5 rounded-full bg-teal-400" />No commercial model API required</span></footer>
    </div>
  </main>;
}
