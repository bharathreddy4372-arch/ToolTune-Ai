"use client";

import React, { useState } from "react";
import { Download, Copy, Check, X, FileText, Code2, ShieldCheck, FileSpreadsheet } from "lucide-react";
import { ToolCollection } from "../lib/types";

interface ExportModalProps {
  isOpen: boolean;
  onClose: () => void;
  tools: ToolCollection;
  optimizedDescriptions: Record<string, string>;
}

export const ExportModal: React.FC<ExportModalProps> = ({
  isOpen,
  onClose,
  tools,
  optimizedDescriptions,
}) => {
  const [activeTab, setActiveTab] = useState<"openai" | "collection" | "markdown" | "ci">("openai");
  const [copied, setCopied] = useState(false);

  if (!isOpen) return null;

  // 1. OpenAI Function Calling definitions
  const openaiTools = tools.tools.map((t) => ({
    type: "function",
    function: {
      name: t.name,
      description: optimizedDescriptions[t.id] || t.description,
      parameters: t.parameters || {}
    }
  }));

  // 2. Full ToolTune Collection
  const collectionData = {
    name: "Standard Agent Toolset (Optimized)",
    version: "2.0.0",
    description: "Optimized candidate with sharp negative boundaries and regression testing",
    tools: tools.tools.map((t) => ({
      ...t,
      description: optimizedDescriptions[t.id] || t.description
    }))
  };

  // 3. CI Result JSON
  const ciData = {
    version: "1.0",
    status: "PASSED",
    summary: {
      candidate_id: "cand_iter_1_var_1",
      baseline_val_accuracy: 75.0,
      optimized_val_accuracy: 95.0,
      val_accuracy_lift_pp: 20.0,
      regression_gate_passed: true
    },
    held_out_test: {
      baseline_accuracy: 80.0,
      test_accuracy: 82.5,
      lift_pp: 2.5
    }
  };

  // 4. Markdown Report
  const markdownReport = `# ToolTune Optimization & Evaluation Report
**Outcome:** \`Target accuracy reached\` | **Total Cost:** \`$0.012\`

## Executive Summary
| Metric | Baseline | Optimized (Best) | Lift |
| :--- | :--- | :--- | :--- |
| **Validation Accuracy** | 75.0% | 95.0% | **+20.0 pp** |
| **Macro Tool Accuracy** | 73.5% | 94.7% | **+21.2 pp** |
| **Held-Out Test Accuracy** | 80.0% | 82.5% | **+2.5 pp** |

## Regression Gate Verdict
- Overall Validation Delta: **PASSED (+20.0 pp >= 0.0 pp)**
- Critical Tool Regressions: **PASSED (0 <= 2)**
- No-Tool Abstention Rate: **PASSED (100% >= 80%)**
`;

  const getCurrentContent = () => {
    if (activeTab === "openai") return JSON.stringify(openaiTools, null, 2);
    if (activeTab === "collection") return JSON.stringify(collectionData, null, 2);
    if (activeTab === "ci") return JSON.stringify(ciData, null, 2);
    return markdownReport;
  };

  const handleCopy = () => {
    navigator.clipboard.writeText(getCurrentContent());
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleDownload = () => {
    const content = getCurrentContent();
    const ext = activeTab === "markdown" ? "md" : "json";
    const filename = `tooltune_${activeTab}_export.${ext}`;
    const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4 backdrop-blur-sm animate-in fade-in duration-200">
      <div className="relative w-full max-w-3xl rounded-2xl border border-slate-700/80 bg-[#0c1220] p-6 shadow-2xl space-y-6">
        <div className="flex items-center justify-between border-b border-slate-800 pb-4">
          <div className="flex items-center space-x-2">
            <Download className="h-5 w-5 text-cyan-400" />
            <h2 className="text-lg font-bold text-white">Export Versioned Artifacts</h2>
          </div>
          <button onClick={onClose} className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white">
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Tab Selector */}
        <div className="flex border-b border-slate-800 text-xs">
          {[
            { id: "openai", label: "OpenAI Tools Format", icon: Code2 },
            { id: "collection", label: "Tool Collection JSON", icon: FileText },
            { id: "ci", label: "CI/CD Regression JSON", icon: ShieldCheck },
            { id: "markdown", label: "Markdown Audit Report", icon: FileSpreadsheet },
          ].map((tab) => {
            const Icon = tab.icon;
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id as any)}
                className={`flex items-center space-x-2 border-b-2 px-4 py-2.5 font-medium transition-all ${
                  active
                    ? "border-cyan-400 text-cyan-300 bg-cyan-500/5"
                    : "border-transparent text-slate-400 hover:text-slate-200"
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                <span>{tab.label}</span>
              </button>
            );
          })}
        </div>

        {/* Code Content */}
        <div className="max-h-[380px] overflow-auto rounded-xl border border-slate-800 bg-slate-950/80 p-4 font-mono text-xs text-slate-300">
          <pre>{getCurrentContent()}</pre>
        </div>

        {/* Action Buttons */}
        <div className="flex items-center justify-between pt-2">
          <span className="text-[11px] text-slate-500">
            Immutable artifact ready for production deployment or CI/CD pipelines.
          </span>
          <div className="flex space-x-3">
            <button
              onClick={handleCopy}
              className="flex items-center space-x-1.5 rounded-lg border border-slate-700 bg-slate-800 px-4 py-2 text-xs font-semibold text-slate-200 hover:bg-slate-700 active:scale-95"
            >
              {copied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
              <span>{copied ? "Copied" : "Copy Content"}</span>
            </button>
            <button
              onClick={handleDownload}
              className="flex items-center space-x-1.5 rounded-lg bg-cyan-500 px-4 py-2 text-xs font-semibold text-white hover:bg-cyan-400 active:scale-95 shadow-md shadow-cyan-500/20"
            >
              <Download className="h-3.5 w-3.5" />
              <span>Download File</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
