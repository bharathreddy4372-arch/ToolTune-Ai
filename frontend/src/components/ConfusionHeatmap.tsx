"use client";

import React, { useState } from "react";
import { Grid3X3, Info, AlertTriangle, CheckCircle2 } from "lucide-react";

interface ConfusionHeatmapProps {
  confusionMatrix: Record<string, Record<string, number>>;
}

export const ConfusionHeatmap: React.FC<ConfusionHeatmapProps> = ({ confusionMatrix }) => {
  const tools = [
    "search_web",
    "search_documents",
    "query_database",
    "get_weather",
    "get_calendar_events",
    "create_calendar_event",
    "send_email",
    "search_email",
    "calculate",
    "get_stock_price",
    "NO_TOOL"
  ];

  const [hoveredCell, setHoveredCell] = useState<{
    expected: string;
    selected: string;
    count: number;
  } | null>(null);

  // Short labels for matrix headers
  const getShortLabel = (tool: string) => {
    if (tool === "search_web") return "web";
    if (tool === "search_documents") return "docs";
    if (tool === "query_database") return "db";
    if (tool === "get_weather") return "weather";
    if (tool === "get_calendar_events") return "cal_get";
    if (tool === "create_calendar_event") return "cal_set";
    if (tool === "send_email") return "mail_send";
    if (tool === "search_email") return "mail_find";
    if (tool === "calculate") return "calc";
    if (tool === "get_stock_price") return "stocks";
    if (tool === "NO_TOOL") return "no_tool";
    return tool.slice(0, 5);
  };

  const getCellColor = (expected: string, selected: string, count: number) => {
    if (count === 0) return "bg-slate-900/40 text-slate-700 hover:bg-slate-800/40";
    if (expected === selected) {
      if (count >= 5) return "bg-emerald-500/80 text-white font-bold shadow-sm shadow-emerald-500/20";
      if (count >= 3) return "bg-emerald-600/70 text-emerald-100 font-semibold";
      return "bg-emerald-800/60 text-emerald-200 font-medium";
    } else {
      // Off-diagonal error
      if (count >= 3) return "bg-rose-500/80 text-white font-bold animate-pulse";
      if (count >= 1) return "bg-rose-600/50 text-rose-200 font-semibold";
      return "bg-amber-600/40 text-amber-200";
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-white flex items-center space-x-2">
            <Grid3X3 className="h-5 w-5 text-cyan-400" />
            <span>Interactive Tool Confusion Matrix</span>
          </h2>
          <p className="mt-1 text-xs text-slate-400">
            Row: Expected tool label &bull; Column: Selected tool routing. Diagonal indicates correct routing; off-diagonal indicates tool-to-tool misroutes.
          </p>
        </div>

        <div className="flex items-center space-x-4 text-xs">
          <div className="flex items-center space-x-1.5">
            <span className="h-3 w-3 rounded bg-emerald-500/80" />
            <span className="text-slate-300">Accurate Match</span>
          </div>
          <div className="flex items-center space-x-1.5">
            <span className="h-3 w-3 rounded bg-rose-500/80" />
            <span className="text-slate-300">Tool Misroute</span>
          </div>
          <div className="flex items-center space-x-1.5">
            <span className="h-3 w-3 rounded bg-slate-900/60 border border-slate-800" />
            <span className="text-slate-500">Zero Invocations</span>
          </div>
        </div>
      </div>

      <div className="glass-panel overflow-x-auto rounded-2xl p-6">
        <div className="min-w-[720px]">
          {/* Top Column Labels */}
          <div className="grid grid-cols-12 gap-1.5 pb-2 text-center text-[11px] font-semibold text-slate-400">
            <div className="text-left font-mono text-[10px] text-slate-500">Exp \ Got</div>
            {tools.map((t) => (
              <div key={t} className="truncate" title={t}>
                {getShortLabel(t)}
              </div>
            ))}
          </div>

          {/* Matrix Rows */}
          <div className="space-y-1.5">
            {tools.map((expected) => (
              <div key={expected} className="grid grid-cols-12 gap-1.5 items-center">
                {/* Row Header */}
                <div className="truncate text-left font-mono text-xs text-slate-300 pr-2" title={expected}>
                  {getShortLabel(expected)}
                </div>

                {/* Cells */}
                {tools.map((selected) => {
                  const count = confusionMatrix?.[expected]?.[selected] || 0;
                  const isDiag = expected === selected;
                  const colorClass = getCellColor(expected, selected, count);

                  return (
                    <div
                      key={selected}
                      onMouseEnter={() => setHoveredCell({ expected, selected, count })}
                      className={`flex h-10 items-center justify-center rounded-lg text-xs transition-all cursor-pointer ${colorClass}`}
                    >
                      {count > 0 ? count : "-"}
                    </div>
                  );
                })}
              </div>
            ))}
          </div>
        </div>

        {/* Hover Inspector Banner */}
        <div className="mt-6 rounded-xl border border-slate-800 bg-slate-950/70 p-4">
          {hoveredCell ? (
            <div className="flex items-center justify-between text-xs">
              <div className="space-y-0.5">
                <span className="text-slate-400">
                  Expected: <strong className="text-cyan-300 font-mono">{hoveredCell.expected}</strong> &rarr; Model Selected:{" "}
                  <strong className="text-indigo-300 font-mono">{hoveredCell.selected}</strong>
                </span>
                <p className="text-[11px] text-slate-400">
                  {hoveredCell.expected === hoveredCell.selected ? (
                    <span className="text-emerald-400 flex items-center space-x-1">
                      <CheckCircle2 className="h-3.5 w-3.5 inline mr-1" />
                      Accurate routing: {hoveredCell.count} benchmark queries routed accurately.
                    </span>
                  ) : (
                    <span className="text-rose-400 flex items-center space-x-1">
                      <AlertTriangle className="h-3.5 w-3.5 inline mr-1" />
                      Misroute detected: {hoveredCell.count} queries intended for {hoveredCell.expected} were captured by {hoveredCell.selected}.
                    </span>
                  )}
                </p>
              </div>
              <div className="text-right">
                <span className="font-mono text-lg font-bold text-white">{hoveredCell.count}</span>
                <p className="text-[10px] text-slate-500">Queries</p>
              </div>
            </div>
          ) : (
            <div className="flex items-center space-x-2 text-xs text-slate-400">
              <Info className="h-4 w-4 text-slate-500" />
              <span>Hover over any cell in the heatmap to inspect exact routing counts and failure patterns.</span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
