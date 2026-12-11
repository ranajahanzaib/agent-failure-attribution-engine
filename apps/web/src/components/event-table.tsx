"use client";

import { useMemo, useRef } from "react";
import { flexRender, getCoreRowModel, useReactTable, type ColumnDef } from "@tanstack/react-table";
import { useVirtualizer } from "@tanstack/react-virtual";
import type { TraceEvent } from "@/lib/types";

const columns: ColumnDef<TraceEvent>[] = [
  { accessorKey: "stepIndex", header: "Step", cell: (info) => <span className="font-mono text-slate-500">{String(info.getValue()).padStart(3, "0")}</span> },
  { accessorKey: "agentName", header: "Agent", cell: (info) => <span className="font-medium text-slate-200">{String(info.getValue())}</span> },
  { accessorKey: "eventType", header: "Event", cell: (info) => <span className="text-slate-400">{String(info.getValue()).replaceAll("_", " ")}</span> },
  { accessorKey: "status", header: "Status", cell: (info) => <span className={info.getValue() === "failure" ? "text-rose-300" : "text-slate-500"}>{String(info.getValue())}</span> },
];

export function EventTable({ events, onSelect }: { events: TraceEvent[]; onSelect: (eventId: string) => void }) {
  const scrollRef = useRef<HTMLDivElement>(null);
  // This imperative table instance stays local to this component and is not passed to memoized children.
  // eslint-disable-next-line react-hooks/incompatible-library
  const table = useReactTable({ data: events, columns, getCoreRowModel: getCoreRowModel() });
  const rows = table.getRowModel().rows;
  const virtualizer = useVirtualizer({ count: rows.length, getScrollElement: () => scrollRef.current, estimateSize: () => 46, overscan: 8 });
  const virtualRows = virtualizer.getVirtualItems();
  const headers = useMemo(() => table.getHeaderGroups(), [table]);

  return <div ref={scrollRef} className="max-h-[420px] overflow-auto" role="region" aria-label="Trace event table" tabIndex={0}>
    <table className="w-full border-collapse text-left text-xs">
      <thead className="sticky top-0 z-10 bg-slate-950 text-[10px] uppercase tracking-[.16em] text-slate-500">
        {headers.map((group) => <tr key={group.id}>{group.headers.map((header) => <th key={header.id} className="border-b border-slate-800 px-4 py-3 font-medium">{header.isPlaceholder ? null : flexRender(header.column.columnDef.header, header.getContext())}</th>)}</tr>)}
      </thead>
      <tbody style={{ height: `${virtualizer.getTotalSize()}px`, position: "relative" }}>
        {virtualRows.map((virtualRow) => {
          const row = rows[virtualRow.index];
          return <tr key={row.id} onClick={() => onSelect(row.original.eventId)} className="absolute left-0 grid w-full cursor-pointer grid-cols-4 border-b border-slate-900/90 hover:bg-slate-900/70" style={{ height: `${virtualRow.size}px`, transform: `translateY(${virtualRow.start}px)` }}>
            {row.getVisibleCells().map((cell) => <td key={cell.id} className="flex min-w-0 items-center px-4 py-3">{flexRender(cell.column.columnDef.cell, cell.getContext())}</td>)}
          </tr>;
        })}
      </tbody>
    </table>
    {events.length === 0 && <p className="p-6 text-center text-sm text-slate-500">No events in this trace.</p>}
  </div>;
}
