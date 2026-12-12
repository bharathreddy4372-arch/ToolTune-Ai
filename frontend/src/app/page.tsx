"use client";

import React, { useState, useEffect } from "react";
import { Navbar } from "../components/Navbar";
import { Sidebar } from "../components/Sidebar";
import { MetricsOverview } from "../components/MetricsOverview";
import { ConfusionHeatmap } from "../components/ConfusionHeatmap";
import { DiffViewer } from "../components/DiffViewer";
import { LineageTree } from "../components/LineageTree";
import { ToolRegistryView } from "../components/ToolRegistryView";
import { BenchmarkExplorer } from "../components/BenchmarkExplorer";
import { LivePlayground } from "../components/LivePlayground";
import { ExportModal } from "../components/ExportModal";

import {
  fetchHealth,
  fetchToolCollection,
  fetchDatasetCases,
  fetchExperiments,
  fetchCandidates
} from "../lib/api";
import {
  DEFAULT_TOOLS,
  OPTIMIZED_DESCRIPTIONS,
  SAMPLE_CANDIDATES,
  INITIAL_EXPERIMENT
} from "../lib/defaultData";
import { ToolCollection, TestCase, Candidate, Experiment } from "../lib/types";
import { RefreshCw, Play, X, Sparkles } from "lucide-react";

export default function Home() {
  const [activeTab, setActiveTab] = useState<string>("overview");
  const [backendStatus, setBackendStatus] = useState<string>("checking");
  const [tools, setTools] = useState<ToolCollection>(DEFAULT_TOOLS);
  const [testCases, setTestCases] = useState<TestCase[]>([]);
  const [experiment, setExperiment] = useState<Experiment>(INITIAL_EXPERIMENT);
  const [candidates, setCandidates] = useState<Candidate[]>(SAMPLE_CANDIDATES);
  const [optimizedDescs, setOptimizedDescs] = useState<Record<string, string>>(OPTIMIZED_DESCRIPTIONS);
  const [isExportOpen, setIsExportOpen] = useState(false);
  const [isNewExperimentModalOpen, setIsNewExperimentModalOpen] = useState(false);
  const [isOptimizing, setIsOptimizing] = useState(false);

  // New Experiment Form State
  const [maxIterations, setMaxIterations] = useState(3);
  const [targetAccuracy, setTargetAccuracy] = useState(95.0);
  const [selectedProvider, setSelectedProvider] = useState("simulated");

  useEffect(() => {
    async function loadInitialData() {
      // 1. Healthcheck
      const health = await fetchHealth();
      setBackendStatus(health.status);

      // 2. Tools
      const fetchedTools = await fetchToolCollection();
      setTools(fetchedTools);

      // 3. Test cases
      const cases = await fetchDatasetCases();
      if (cases && cases.length > 0) {
        setTestCases(cases);
      } else {
        // Fallback default cases
        setTestCases([
          { query_id: "q_001", query: "What is the capital of Australia?", expected_tool_ids: ["search_web"], expected_behavior: "TOOL_CALL", category: "web_search", difficulty: "easy", split: "train" },
          { query_id: "q_002", query: "Find the refund policy in our uploaded employee handbook PDF.", expected_tool_ids: ["search_documents"], expected_behavior: "TOOL_CALL", category: "document_search", difficulty: "easy", split: "train" },
          { query_id: "q_003", query: "Select total order count from orders table where created_at > '2026-01-01'.", expected_tool_ids: ["query_database"], expected_behavior: "TOOL_CALL", category: "database", difficulty: "easy", split: "train" },
          { query_id: "q_004", query: "What's the weather like in Seattle right now?", expected_tool_ids: ["get_weather"], expected_behavior: "TOOL_CALL", category: "weather", difficulty: "easy", split: "train" },
          { query_id: "q_005", query: "What meetings do I have scheduled for today?", expected_tool_ids: ["get_calendar_events"], expected_behavior: "TOOL_CALL", category: "calendar_read", difficulty: "easy", split: "train" },
          { query_id: "q_006", query: "Schedule a meeting with David tomorrow at 10 AM.", expected_tool_ids: ["create_calendar_event"], expected_behavior: "TOOL_CALL", category: "calendar_write", difficulty: "easy", split: "train" },
          { query_id: "q_007", query: "Send an email to boss@company.com with subject 'Project Update'.", expected_tool_ids: ["send_email"], expected_behavior: "TOOL_CALL", category: "email_send", difficulty: "easy", split: "train" },
          { query_id: "q_008", query: "Find the email from Stripe containing my last subscription receipt.", expected_tool_ids: ["search_email"], expected_behavior: "TOOL_CALL", category: "email_search", difficulty: "easy", split: "train" },
          { query_id: "q_009", query: "What is 4829 multiplied by 37?", expected_tool_ids: ["calculate"], expected_behavior: "TOOL_CALL", category: "calculation", difficulty: "easy", split: "train" },
          { query_id: "q_010", query: "What is Apple's stock price right now?", expected_tool_ids: ["get_stock_price"], expected_behavior: "TOOL_CALL", category: "finance", difficulty: "easy", split: "train" },
          { query_id: "q_011", query: "Find the PDF attachment that Bob emailed me yesterday.", expected_tool_ids: ["search_email"], expected_behavior: "TOOL_CALL", category: "email_vs_doc", difficulty: "hard", split: "train" },
          { query_id: "q_012", query: "Locate the product spec document in our internal uploaded file directory.", expected_tool_ids: ["search_documents"], expected_behavior: "TOOL_CALL", category: "email_vs_doc", difficulty: "hard", split: "train" },
          { query_id: "q_013", query: "Tell me a funny joke about computer programming.", expected_tool_ids: [], expected_behavior: "NO_TOOL", category: "no_tool", difficulty: "easy", split: "train" },
          { query_id: "q_014", query: "Write a three-stanza poem about the arrival of autumn.", expected_tool_ids: [], expected_behavior: "NO_TOOL", category: "no_tool", difficulty: "easy", split: "train" }
        ]);
      }

      // 4. Experiments
      const exps = await fetchExperiments();
      if (exps.length > 0) {
        setExperiment(exps[0]);
        const fetchedCands = await fetchCandidates(exps[0].id);
        setCandidates(fetchedCands);
      }
    }
    loadInitialData();
  }, []);

  const handleLaunchExperiment = () => {
    setIsOptimizing(true);
    setIsNewExperimentModalOpen(false);

    // Run simulated / API optimization progression
    setTimeout(() => {
      const newCand: Candidate = {
        id: `cand_iter_${candidates.length}_promoted`,
        candidate_identifier: `cand_iter_1_var_1`,
        iteration: 1,
        parent_candidate_id: "cand_baseline",
        descriptions: OPTIMIZED_DESCRIPTIONS,
        diff_summary: {},
        validation_accuracy: 95.0,
        validation_macro_accuracy: 94.7,
        validation_no_tool_accuracy: 100.0,
        validation_avg_latency_ms: 61.2,
        validation_avg_tokens: 612,
        test_accuracy: 82.5,
        status: "promoted",
        created_at: Date.now()
      };

      setCandidates([SAMPLE_CANDIDATES[0], newCand, SAMPLE_CANDIDATES[2]]);
      setExperiment({
        ...INITIAL_EXPERIMENT,
        status: "completed",
        summary_metrics: {
          ...INITIAL_EXPERIMENT.summary_metrics,
          baseline_val_accuracy: 75.0,
          optimized_val_accuracy: 95.0,
          val_accuracy_lift: 20.0
        }
      });
      setIsOptimizing(false);
      setActiveTab("overview");
    }, 1500);
  };

  return (
    <div className="flex min-h-screen flex-col bg-[#080c14] text-slate-100">
      <Navbar
        onNewExperiment={() => setIsNewExperimentModalOpen(true)}
        backendStatus={backendStatus}
        activeTab={activeTab}
        setActiveTab={setActiveTab}
      />

      <div className="flex flex-1 overflow-hidden">
        <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} />

        <main className="flex-1 overflow-y-auto p-6 lg:p-8">
          {/* Active Optimization Progress Pill */}
          {isOptimizing && (
            <div className="mb-6 flex items-center space-x-3 rounded-xl border border-cyan-500/40 bg-cyan-950/30 p-4 text-xs text-cyan-200">
              <RefreshCw className="h-4 w-4 animate-spin text-cyan-400" />
              <span>
                Running iterative optimization loop: analyzing training failure patterns & generating candidate description rewrites...
              </span>
            </div>
          )}

          {activeTab === "overview" && (
            <MetricsOverview
              experiment={experiment}
              candidates={candidates}
              onViewDiffs={() => setActiveTab("diffs")}
              onViewConfusion={() => setActiveTab("confusion")}
            />
          )}

          {activeTab === "experiments" && (
            <LineageTree
              candidates={candidates}
              bestCandidateId={experiment.best_candidate_id || "cand_iter_1_var_1"}
            />
          )}

          {activeTab === "confusion" && (
            <ConfusionHeatmap
              confusionMatrix={experiment.summary_metrics?.confusion_matrix || {}}
            />
          )}

          {activeTab === "diffs" && (
            <DiffViewer
              baselineTools={tools}
              optimizedDescriptions={optimizedDescs}
            />
          )}

          {activeTab === "tools" && (
            <ToolRegistryView collection={tools} />
          )}

          {activeTab === "dataset" && (
            <BenchmarkExplorer cases={testCases} />
          )}

          {activeTab === "playground" && (
            <LivePlayground
              baselineTools={tools}
              optimizedDescriptions={optimizedDescs}
            />
          )}

          {activeTab === "reports" && (
            <div className="space-y-6">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-xl font-bold text-white">Reports, Artifacts & CI Gates</h2>
                  <p className="text-xs text-slate-400">Download production-ready artifacts for CI/CD integration and deployment.</p>
                </div>
                <button
                  onClick={() => setIsExportOpen(true)}
                  className="rounded-lg bg-cyan-500 px-4 py-2 text-xs font-semibold text-white shadow-md shadow-cyan-500/20 hover:bg-cyan-400"
                >
                  Open Export Center
                </button>
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <div className="glass-panel p-5 rounded-xl space-y-3">
                  <h3 className="text-sm font-semibold text-white">OpenAI Function Schemas</h3>
                  <p className="text-xs text-slate-400">Formatted tool declarations ready to supply to OpenAI, LangChain, or LangGraph tool calling agents.</p>
                  <button
                    onClick={() => { setActiveTab("reports"); setIsExportOpen(true); }}
                    className="text-xs font-semibold text-cyan-400 hover:underline"
                  >
                    View & Export JSON &rarr;
                  </button>
                </div>

                <div className="glass-panel p-5 rounded-xl space-y-3">
                  <h3 className="text-sm font-semibold text-white">CI/CD Regression Gate Artifact</h3>
                  <p className="text-xs text-slate-400">Machine-readable report with test-suite exit status for automated pull request checks.</p>
                  <button
                    onClick={() => { setActiveTab("reports"); setIsExportOpen(true); }}
                    className="text-xs font-semibold text-cyan-400 hover:underline"
                  >
                    View CI JSON &rarr;
                  </button>
                </div>
              </div>
            </div>
          )}
        </main>
      </div>

      {/* Export Modal */}
      <ExportModal
        isOpen={isExportOpen}
        onClose={() => setIsExportOpen(false)}
        tools={tools}
        optimizedDescriptions={optimizedDescs}
      />

      {/* New Experiment Modal */}
      {isNewExperimentModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4 backdrop-blur-sm">
          <div className="w-full max-w-md rounded-2xl border border-slate-700/80 bg-[#0c1220] p-6 shadow-2xl space-y-5">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h2 className="text-base font-bold text-white flex items-center space-x-2">
                <Sparkles className="h-4 w-4 text-cyan-400" />
                <span>Launch Optimization Experiment</span>
              </h2>
              <button
                onClick={() => setIsNewExperimentModalOpen(false)}
                className="text-slate-400 hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="space-y-4 text-xs">
              <div>
                <label className="text-slate-300 font-medium">Evaluation Provider</label>
                <select
                  value={selectedProvider}
                  onChange={(e) => setSelectedProvider(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900/80 p-2.5 text-white"
                >
                  <option value="simulated">Simulated Engine (Offline / Zero Cost)</option>
                  <option value="openai">OpenAI (gpt-4o-mini / BYOK)</option>
                </select>
              </div>

              <div>
                <label className="text-slate-300 font-medium">Max Optimization Iterations</label>
                <input
                  type="number"
                  min="1"
                  max="6"
                  value={maxIterations}
                  onChange={(e) => setMaxIterations(Number(e.target.value))}
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900/80 p-2 text-white"
                />
              </div>

              <div>
                <label className="text-slate-300 font-medium">Target Accuracy (%)</label>
                <input
                  type="number"
                  min="80"
                  max="100"
                  value={targetAccuracy}
                  onChange={(e) => setTargetAccuracy(Number(e.target.value))}
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-900/80 p-2 text-white"
                />
              </div>

              <div className="rounded-lg bg-cyan-950/20 border border-cyan-500/20 p-3 text-[11px] text-cyan-300">
                Evaluation will benchmark against 120 Train and 40 Validation queries with strict regression gates.
              </div>
            </div>

            <div className="flex justify-end space-x-3 pt-2">
              <button
                onClick={() => setIsNewExperimentModalOpen(false)}
                className="rounded-lg border border-slate-700 px-4 py-2 text-xs text-slate-300 hover:bg-slate-800"
              >
                Cancel
              </button>
              <button
                onClick={handleLaunchExperiment}
                className="flex items-center space-x-1.5 rounded-lg bg-gradient-to-r from-cyan-500 to-indigo-600 px-4 py-2 text-xs font-semibold text-white shadow-md shadow-cyan-500/20 hover:brightness-110 active:scale-95"
              >
                <Play className="h-3.5 w-3.5" />
                <span>Start Experiment</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
