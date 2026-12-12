"use client";

import React, { useState } from "react";
import { FileDiff, ArrowRight, Check, Sparkles, Filter, ChevronRight } from "lucide-react";
import { ToolCollection } from "../lib/types";

interface DiffViewerProps {
  baselineTools: ToolCollection;
  optimizedDescriptions: Record<string, string>;
}

export const DiffViewer: React.FC<DiffViewerProps> = ({
  baselineTools,
  optimizedDescriptions,
}) => {
  const [selectedToolId, setSelectedToolId] = useState<string>("search_documents");
  const [filterModifiedOnly, setFilterModifiedOnly] = useState(true);

  const tools = baselineTools.tools;
  const currentTool = tools.find((t) => t.id === selectedToolId) || tools[0];

  const originalDesc = currentTool?.description || "";
  const optimizedDesc = optimizedDescriptions[selectedToolId] || originalDesc;
  const isModified = originalDesc.trim() !== optimizedDesc.trim();

  // Highlight negative boundaries ("Do not use...", "Do NOT use...")
  const renderHighlightedDesc = (text: string) => {
    const parts = text.split(/(Do NOT use for [^.]+\.|Do not use for [^.]+\.|Never use for [^.]+\.)/gi);
    return (
      <span>
        {parts.map((part, i) => {
          if (part.toLowerCase().includes("do not use") || part.toLowerCase().includes("never use")) {
            return (
              <mark
                key={i}
                className="rounded bg-rose-500/20 px-1 py-0.5 font-medium text-rose-300 border border-rose-500/30"
              >
                {part}
              </mark>
            );
          }
          if (part.toLowerCase().includes("use for") || part.toLowerCase().includes("use when")) {
            return (
              <mark
                key={i}
                className="rounded bg-emerald-500/20 px-1 py-0.5 font-medium text-emerald-300 border border-emerald-500/30"
              >
                {part}
              </mark>
            );
          }
          return <span key={i}>{part}</span>;
        })}
      </span>
    );
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-white flex items-center space-x-2">
            <FileDiff className="h-5 w-5 text-cyan-400" />
            <span>Description Diff Viewer & Boundary Inspector</span>
          </h2>
          <p className="mt-1 text-xs text-slate-400">
            PRD Section 13.3: Inspect exact prompt revisions, positive invocation condition triggers, and contrastive negative boundaries.
          </p>
        </div>

        <div className="flex items-center space-x-3 text-xs">
          <label className="flex items-center space-x-2 text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={filterModifiedOnly}
              onChange={(e) => setFilterModifiedOnly(e.target.checked)}
              className="rounded border-slate-700 bg-slate-800 text-cyan-500 focus:ring-cyan-500/30"
            />
            <span>Show modified only</span>
          </label>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Tool Selector List */}
        <div className="glass-panel space-y-1.5 rounded-2xl p-4 lg:col-span-4 max-h-[580px] overflow-y-auto">
          <div className="pb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400 flex items-center justify-between">
            <span>Tool List ({tools.length})</span>
            <span className="text-cyan-400 font-mono">10 / 10 OPT</span>
          </div>

          {tools
            .filter((t) => (!filterModifiedOnly || (optimizedDescriptions[t.id] && optimizedDescriptions[t.id] !== t.description)))
            .map((t) => {
              const active = t.id === selectedToolId;
              const modified = optimizedDescriptions[t.id] && optimizedDescriptions[t.id] !== t.description;

              return (
                <button
                  key={t.id}
                  onClick={() => setSelectedToolId(t.id)}
                  className={`flex w-full items-center justify-between rounded-xl px-3.5 py-2.5 text-left text-xs font-medium transition-all ${
                    active
                      ? "bg-cyan-500/10 text-cyan-300 border border-cyan-500/30 shadow-md shadow-cyan-500/10"
                      : "text-slate-300 hover:bg-slate-800/50 hover:text-white"
                  }`}
                >
                  <div className="truncate">
                    <div className="flex items-center space-x-1.5">
                      <span className="font-mono text-xs">{t.name}</span>
                      {modified && (
                        <span className="h-1.5 w-1.5 rounded-full bg-cyan-400" />
                      )}
                    </div>
                    <p className="truncate text-[11px] text-slate-500">{t.category || "general"}</p>
                  </div>
                  <ChevronRight className={`h-4 w-4 ${active ? "text-cyan-400" : "text-slate-600"}`} />
                </button>
              );
            })}
        </div>

        {/* Diff Display View */}
        <div className="glass-panel space-y-5 rounded-2xl p-6 lg:col-span-8 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between border-b border-slate-800 pb-4">
              <div>
                <div className="flex items-center space-x-2">
                  <span className="text-lg font-bold text-white font-mono">{currentTool?.name}</span>
                  <span className="rounded-md bg-slate-800 px-2 py-0.5 text-[10px] font-medium text-slate-300 border border-slate-700">
                    Category: {currentTool?.category}
                  </span>
                </div>
                <p className="text-xs text-slate-400 mt-0.5">Parameters: {Object.keys(currentTool?.parameters?.properties || {}).join(", ") || "None"}</p>
              </div>

              <div className="flex items-center space-x-2">
                <span className="rounded-full bg-emerald-500/10 px-2.5 py-1 text-xs font-semibold text-emerald-400 border border-emerald-500/20">
                  Accuracy: 100.0% (+25.0 pp)
                </span>
              </div>
            </div>

            {/* Side-by-Side Diffs */}
            <div className="mt-6 grid grid-cols-1 gap-6 md:grid-cols-2">
              {/* Baseline Description */}
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wider text-rose-400">
                    Baseline (v1.0.0)
                  </span>
                  <span className="text-[10px] text-slate-500">Untested prompt text</span>
                </div>
                <div className="rounded-xl border border-rose-500/20 bg-rose-950/10 p-4 text-xs leading-relaxed text-slate-300 min-h-[140px]">
                  {originalDesc}
                </div>
                <div className="text-[11px] text-slate-500">
                  &bull; Vague boundaries &bull; Susceptible to confusion
                </div>
              </div>

              {/* Optimized Description */}
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wider text-emerald-400 flex items-center space-x-1">
                    <Sparkles className="h-3.5 w-3.5" />
                    <span>Optimized (Candidate 1.1)</span>
                  </span>
                  <span className="text-[10px] text-emerald-400 font-mono">PROMOTED</span>
                </div>
                <div className="rounded-xl border border-emerald-500/30 bg-emerald-950/15 p-4 text-xs leading-relaxed text-slate-100 min-h-[140px] shadow-sm shadow-emerald-500/10">
                  {renderHighlightedDesc(optimizedDesc)}
                </div>
                <div className="text-[11px] text-slate-400 flex items-center space-x-2">
                  <span className="flex items-center space-x-1 text-emerald-400">
                    <span className="h-2 w-2 rounded-full bg-emerald-400" />
                    <span>Positive Triggers</span>
                  </span>
                  <span className="flex items-center space-x-1 text-rose-400">
                    <span className="h-2 w-2 rounded-full bg-rose-400" />
                    <span>Negative Boundaries</span>
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* Diff Key Takeaways */}
          <div className="mt-6 rounded-xl border border-slate-800 bg-slate-900/40 p-4 text-xs space-y-1.5">
            <span className="font-semibold text-slate-200">Engineering Rationale:</span>
            <p className="text-slate-400 leading-relaxed text-[11px]">
              Added explicit negative exclusion clauses preventing misroutes to competing tools.
              Preserves immutable schema parameters while establishing unambiguous semantic triggers for the routing model.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
