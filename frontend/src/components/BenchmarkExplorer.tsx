"use client";

import React, { useState } from "react";
import { Database, Search, Filter, ShieldCheck, Tag, HelpCircle } from "lucide-react";
import { TestCase } from "../lib/types";

interface BenchmarkExplorerProps {
  cases: TestCase[];
}

export const BenchmarkExplorer: React.FC<BenchmarkExplorerProps> = ({ cases }) => {
  const [splitFilter, setSplitFilter] = useState<string>("all");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [selectedDifficulty, setSelectedDifficulty] = useState<string>("all");

  const filteredCases = cases.filter((c) => {
    const matchesSplit = splitFilter === "all" || c.split === splitFilter;
    const matchesDiff = selectedDifficulty === "all" || c.difficulty === selectedDifficulty;
    const matchesQuery =
      searchQuery === "" ||
      c.query.toLowerCase().includes(searchQuery.toLowerCase()) ||
      c.category.toLowerCase().includes(searchQuery.toLowerCase()) ||
      (c.expected_tool_ids || c.expected_tools || []).some((t) =>
        t.toLowerCase().includes(searchQuery.toLowerCase())
      );
    return matchesSplit && matchesDiff && matchesQuery;
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-white flex items-center space-x-2">
            <Database className="h-5 w-5 text-cyan-400" />
            <span>Benchmark Dataset Explorer (200 Labeled Test Cases)</span>
          </h2>
          <p className="mt-1 text-xs text-slate-400">
            PRD Section 5.3 & 6.2: Train (120, 60%), Validation (40, 20%), Test (40, 20%). Partitioned strictly by semantic intent with zero leakage.
          </p>
        </div>

        <div className="flex items-center space-x-2 text-xs">
          <span className="rounded-md bg-emerald-500/10 px-2.5 py-1 font-semibold text-emerald-400 border border-emerald-500/20">
            Train: 120 (60%)
          </span>
          <span className="rounded-md bg-cyan-500/10 px-2.5 py-1 font-semibold text-cyan-400 border border-cyan-500/20">
            Val: 40 (20%)
          </span>
          <span className="rounded-md bg-indigo-500/10 px-2.5 py-1 font-semibold text-indigo-400 border border-indigo-500/20">
            Held-Out Test: 40 (20%)
          </span>
        </div>
      </div>

      {/* Filter Toolbar */}
      <div className="glass-panel flex flex-col gap-4 rounded-xl p-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="relative flex-1 max-w-md">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
          <input
            type="text"
            placeholder="Search queries, categories, or expected tools..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-900/60 py-2 pl-9 pr-4 text-xs text-white placeholder-slate-500 focus:border-cyan-500 focus:outline-none focus:ring-1 focus:ring-cyan-500"
          />
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {/* Split Buttons */}
          <div className="flex rounded-lg border border-slate-700 bg-slate-900/60 p-0.5 text-xs">
            {["all", "train", "validation", "test"].map((s) => (
              <button
                key={s}
                onClick={() => setSplitFilter(s)}
                className={`rounded-md px-2.5 py-1 text-xs font-medium capitalize transition-all ${
                  splitFilter === s ? "bg-cyan-500 text-white shadow-sm" : "text-slate-400 hover:text-slate-200"
                }`}
              >
                {s}
              </button>
            ))}
          </div>

          {/* Difficulty Dropdown */}
          <select
            value={selectedDifficulty}
            onChange={(e) => setSelectedDifficulty(e.target.value)}
            className="rounded-lg border border-slate-700 bg-slate-900/60 px-3 py-1.5 text-xs text-slate-300 focus:border-cyan-500 focus:outline-none"
          >
            <option value="all">All Difficulties</option>
            <option value="easy">Easy</option>
            <option value="medium">Medium</option>
            <option value="hard">Hard (Confusion)</option>
          </select>
        </div>
      </div>

      {/* Query List */}
      <div className="glass-panel overflow-hidden rounded-2xl">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 bg-slate-900/60 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              <tr>
                <th className="py-3 px-4">ID</th>
                <th className="py-3 px-4">Query</th>
                <th className="py-3 px-4">Expected Decision</th>
                <th className="py-3 px-4">Category</th>
                <th className="py-3 px-4">Difficulty</th>
                <th className="py-3 px-4">Split</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 text-slate-300">
              {filteredCases.slice(0, 50).map((tc) => {
                const tools = tc.expected_tool_ids || tc.expected_tools || [];
                const isNoTool = tools.length === 0 || tc.expected_behavior === "NO_TOOL";

                return (
                  <tr key={tc.query_id} className="hover:bg-slate-850/50 transition-colors">
                    <td className="py-3 px-4 font-mono text-[11px] text-slate-500">{tc.query_id}</td>
                    <td className="py-3 px-4 font-medium text-white max-w-md">{tc.query}</td>
                    <td className="py-3 px-4">
                      {isNoTool ? (
                        <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] font-semibold text-slate-400 border border-slate-700">
                          NO_TOOL (Abstain)
                        </span>
                      ) : (
                        <span className="rounded bg-cyan-500/10 px-2 py-0.5 font-mono text-[11px] font-semibold text-cyan-300 border border-cyan-500/30">
                          {tools[0]}
                        </span>
                      )}
                    </td>
                    <td className="py-3 px-4 text-slate-400">{tc.category}</td>
                    <td className="py-3 px-4">
                      <span
                        className={`rounded px-1.5 py-0.5 text-[10px] font-medium capitalize ${
                          tc.difficulty === "hard"
                            ? "bg-rose-500/10 text-rose-300 border border-rose-500/20"
                            : tc.difficulty === "medium"
                            ? "bg-amber-500/10 text-amber-300 border border-amber-500/20"
                            : "bg-slate-800 text-slate-400"
                        }`}
                      >
                        {tc.difficulty}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <span
                        className={`rounded px-1.5 py-0.5 text-[10px] font-semibold uppercase ${
                          tc.split === "train"
                            ? "text-emerald-400"
                            : tc.split === "validation"
                            ? "text-cyan-400"
                            : "text-indigo-400"
                        }`}
                      >
                        {tc.split}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <div className="border-t border-slate-800/80 p-3 text-center text-xs text-slate-500">
          Showing {Math.min(50, filteredCases.length)} of {filteredCases.length} filtered test cases
        </div>
      </div>
    </div>
  );
};
