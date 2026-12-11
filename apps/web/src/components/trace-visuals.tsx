"use client";

import dynamic from "next/dynamic";
import { line, scaleLinear } from "d3";
import type { TraceReport } from "@/lib/types";

const EChart = dynamic(() => import("echarts-for-react"), { ssr: false });

export function TraceVisuals({ report }: { report: TraceReport }) {
  const data = report.events.map((event, index) => ({ index: index + 1, failures: event.status === "failure" ? 1 : 0 }));
  const x = scaleLinear().domain([0, Math.max(data.length - 1, 1)]).range([2, 178]);
  const y = scaleLinear().domain([0, Math.max(...data.map((point) => point.failures), 1)]).range([34, 4]);
  const path = line<{ index: number; failures: number }>().x((point, index) => x(index)).y((point) => y(point.failures))(data) ?? "";
  const distribution = report.findings.reduce<Record<string, number>>((acc, finding) => {
    acc[finding.mastCode] = (acc[finding.mastCode] ?? 0) + 1;
    return acc;
  }, {});
  const option = {
    animationDuration: 500,
    grid: { left: 35, right: 12, top: 20, bottom: 30 },
    tooltip: { trigger: "axis" },
    xAxis: { type: "category", data: Object.keys(distribution), axisLabel: { color: "#8da4aa" }, axisLine: { lineStyle: { color: "#294149" } } },
    yAxis: { type: "value", minInterval: 1, axisLabel: { color: "#8da4aa" }, splitLine: { lineStyle: { color: "#182b31" } } },
    series: [{ type: "bar", data: Object.values(distribution), barMaxWidth: 28, itemStyle: { color: "#58c1ae", borderRadius: [5, 5, 0, 0] } }],
  };

  return <div className="grid gap-5 md:grid-cols-[.8fr_1.2fr]">
    <div className="rounded-xl bg-slate-900/70 p-4">
      <div className="mb-3 flex items-center justify-between"><p className="text-sm font-medium text-slate-200">Failure events by step</p><span className="text-[10px] uppercase tracking-wider text-slate-500">D3 · recorded status</span></div>
      <svg viewBox="0 0 180 42" className="h-[112px] w-full" role="img" aria-label="Line chart of failure status across recorded events">
        <path d="M2 35H178" stroke="#263b42" />
        <path d={path} fill="none" stroke="#f58b78" strokeWidth="2.5" strokeLinejoin="round" strokeLinecap="round" />
        {data.map((point, index) => <circle key={point.index} cx={x(index)} cy={y(point.failures)} r={point.failures ? 3.5 : 2} fill={point.failures ? "#f58b78" : "#4b6971"} />)}
      </svg>
      <p className="mt-2 text-xs text-slate-500">A status overview only; it does not indicate causal propagation.</p>
    </div>
    <div className="rounded-xl bg-slate-900/70 p-4">
      <div className="mb-2 flex items-center justify-between"><p className="text-sm font-medium text-slate-200">Recorded findings</p><span className="text-[10px] uppercase tracking-wider text-slate-500">Apache ECharts</span></div>
      {Object.keys(distribution).length ? <EChart option={option} style={{ height: 145, width: "100%" }} opts={{ renderer: "svg" }} /> : <div className="flex h-[145px] items-center justify-center text-sm text-slate-500">No findings to chart.</div>}
    </div>
  </div>;
}
