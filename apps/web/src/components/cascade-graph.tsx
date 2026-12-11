"use client";

import { Background, Controls, MiniMap, ReactFlow, type Edge, type Node } from "@xyflow/react";
import { useMemo } from "react";
import type { TraceReport } from "@/lib/types";
import "@xyflow/react/dist/style.css";

export function CascadeGraph({ report, onSelect }: { report: TraceReport; onSelect: (eventId: string) => void }) {
  const { nodes, edges } = useMemo(() => {
    const width = 235;
    const rowByAgent = new Map<string, number>();
    const flowNodes: Node[] = report.events.map((event) => {
      const row = rowByAgent.get(event.agentId) ?? rowByAgent.size;
      rowByAgent.set(event.agentId, row);
      return {
        id: event.eventId,
        position: { x: event.stepIndex * width, y: row * 105 },
        data: { label: `${event.agentName}\n${event.eventType} · #${event.stepIndex}` },
        style: { background: "#10232c", color: "#e2f0f3", border: "1px solid #245260", borderRadius: 12, padding: 12, width: 180, whiteSpace: "pre-line", fontSize: 12 },
      };
    });
    const flowEdges: Edge[] = report.dependencyEdges.filter((edge) => report.events.some((e) => e.eventId === edge.source) && report.events.some((e) => e.eventId === edge.target)).map((edge, index) => ({
      id: `${edge.source}-${edge.target}-${index}`,
      source: edge.source,
      target: edge.target,
      label: edge.relationship === "declared_dependency" ? "declared" : "candidate",
      animated: false,
      style: { stroke: edge.observed_or_inferred === "inferred" ? "#e6ad63" : "#50b9ad", strokeDasharray: edge.observed_or_inferred === "inferred" ? "6 4" : undefined },
      labelStyle: { fill: "#a8c4ca", fontSize: 10 },
    }));
    return { nodes: flowNodes, edges: flowEdges };
  }, [report]);

  return <div className="h-[330px] w-full overflow-hidden rounded-xl bg-[#071116]" aria-label="Trace dependency graph">
    <ReactFlow nodes={nodes} edges={edges} fitView fitViewOptions={{ padding: 0.25 }} minZoom={0.15} maxZoom={1.5} onNodeClick={(_, node) => onSelect(node.id)} nodesDraggable nodesConnectable={false} proOptions={{ hideAttribution: true }}>
      <Background color="#1c3940" gap={22} />
      <MiniMap position="top-right" pannable zoomable nodeColor="#50b9ad" maskColor="rgba(3, 12, 16, .7)" style={{ width: 128, height: 80, background: "#09161c", border: "1px solid #1e3b44", borderRadius: 8 }} />
      <Controls showInteractive={false} />
    </ReactFlow>
  </div>;
}
