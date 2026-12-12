"use client";

import React, { useState } from "react";
import { Wrench, Code2, Tag, Copy, Check, Download, Layers } from "lucide-react";
import { ToolCollection } from "../lib/types";

interface ToolRegistryViewProps {
  collection: ToolCollection;
}

export const ToolRegistryView: React.FC<ToolRegistryViewProps> = ({ collection }) => {
  const [selectedToolId, setSelectedToolId] = useState<string>("search_documents");
  const [copied, setCopied] = useState(false);

  const tools = collection.tools;
  const currentTool = tools.find((t) => t.id === selectedToolId) || tools[0];

  const handleCopySchema = () => {
    navigator.clipboard.writeText(JSON.stringify(currentTool?.parameters || {}, null, 2));
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-white flex items-center space-x-2">
            <Wrench className="h-5 w-5 text-cyan-400" />
            <span>Agent Tool Registry</span>
          </h2>
          <p className="mt-1 text-xs text-slate-400">
            PRD Section 5.2: OpenAI-compatible function definitions, immutable parameter schemas, categories, and tags.
          </p>
        </div>

        <div className="flex items-center space-x-3 text-xs">
          <span className="rounded-lg bg-slate-800/80 px-3 py-1.5 font-mono text-slate-300 border border-slate-700">
            {tools.length} Tools Registered
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Tool List Sidebar */}
        <div className="glass-panel space-y-1.5 rounded-2xl p-4 lg:col-span-4 max-h-[600px] overflow-y-auto">
          {tools.map((t) => {
            const active = t.id === selectedToolId;
            return (
              <button
                key={t.id}
                onClick={() => setSelectedToolId(t.id)}
                className={`flex w-full items-center justify-between rounded-xl px-3.5 py-3 text-left transition-all ${
                  active
                    ? "bg-cyan-500/10 text-cyan-300 border border-cyan-500/30 shadow-md shadow-cyan-500/10"
                    : "text-slate-300 hover:bg-slate-800/50 hover:text-white"
                }`}
              >
                <div>
                  <div className="flex items-center space-x-2">
                    <span className="font-mono text-xs font-semibold">{t.name}</span>
                    <span className="rounded bg-slate-800 px-1.5 py-0.2 text-[9px] uppercase tracking-wider text-slate-400">
                      {t.category || "tool"}
                    </span>
                  </div>
                  <p className="mt-1 truncate text-[11px] text-slate-400 max-w-[200px]">
                    {t.description}
                  </p>
                </div>
              </button>
            );
          })}
        </div>

        {/* Selected Tool Inspector */}
        <div className="glass-panel space-y-6 rounded-2xl p-6 lg:col-span-8">
          <div className="flex items-start justify-between border-b border-slate-800 pb-4">
            <div>
              <div className="flex items-center space-x-2">
                <h3 className="text-lg font-bold font-mono text-white">{currentTool?.name}</h3>
                <span className="rounded bg-cyan-500/10 px-2 py-0.5 text-[10px] font-semibold text-cyan-400 border border-cyan-500/20">
                  {currentTool?.category}
                </span>
              </div>
              <p className="mt-2 text-xs text-slate-300 leading-relaxed max-w-2xl">
                {currentTool?.description}
              </p>
            </div>

            <button
              onClick={handleCopySchema}
              className="flex items-center space-x-1.5 rounded-lg border border-slate-700 bg-slate-800/80 px-3 py-1.5 text-xs font-medium text-slate-300 hover:bg-slate-700"
            >
              {copied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
              <span>{copied ? "Copied" : "Copy Schema"}</span>
            </button>
          </div>

          {/* Tags */}
          <div>
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 flex items-center space-x-1.5">
              <Tag className="h-3 w-3" />
              <span>Semantic Tags</span>
            </span>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {(currentTool?.tags || []).map((tag) => (
                <span
                  key={tag}
                  className="rounded-md bg-slate-800/60 px-2 py-0.5 text-xs text-slate-300 border border-slate-700/60"
                >
                  #{tag}
                </span>
              ))}
            </div>
          </div>

          {/* Parameters JSON Schema */}
          <div>
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 flex items-center space-x-1.5">
              <Code2 className="h-3.5 w-3.5 text-cyan-400" />
              <span>OpenAI Function Parameters Schema (Immutable)</span>
            </span>
            <div className="mt-2 overflow-x-auto rounded-xl border border-slate-800 bg-slate-950/80 p-4 font-mono text-xs text-slate-300">
              <pre>{JSON.stringify(currentTool?.parameters || {}, null, 2)}</pre>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
