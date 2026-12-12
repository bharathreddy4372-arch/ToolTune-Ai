"use client";

import React from "react";
import { Wrench, Sparkles, Activity, Plus, ShieldCheck, Terminal } from "lucide-react";

interface NavbarProps {
  onNewExperiment: () => void;
  backendStatus: string;
  activeTab: string;
  setActiveTab: (tab: string) => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  onNewExperiment,
  backendStatus,
  activeTab,
  setActiveTab,
}) => {
  return (
    <header className="sticky top-0 z-50 flex h-16 w-full items-center justify-between border-b border-slate-800/80 bg-[#090d16]/90 px-6 backdrop-blur-md">
      <div className="flex items-center space-x-6">
        <div 
          onClick={() => setActiveTab("overview")}
          className="flex cursor-pointer items-center space-x-3 transition-opacity hover:opacity-90"
        >
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-tr from-cyan-600 to-indigo-600 shadow-lg shadow-cyan-500/20">
            <Wrench className="h-5 w-5 text-white" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <span className="text-lg font-bold tracking-tight text-white">ToolTune</span>
              <span className="rounded-full bg-cyan-500/10 px-2 py-0.5 text-[10px] font-semibold text-cyan-400 border border-cyan-500/20">
                PROD v1.0
              </span>
            </div>
            <p className="text-[11px] text-slate-400 font-medium">LLM Tool Selection & Optimization</p>
          </div>
        </div>

        <div className="hidden h-5 w-px bg-slate-800 md:block" />

        <div className="hidden items-center space-x-2 md:flex">
          <span className="text-xs text-slate-400">Workspace:</span>
          <span className="rounded-md bg-slate-800/60 px-2.5 py-1 text-xs font-medium text-slate-200 border border-slate-700/50">
            Primary AI Engineering
          </span>
        </div>
      </div>

      <div className="flex items-center space-x-4">
        {/* Connection status badge */}
        <div className="flex items-center space-x-2 rounded-full bg-slate-900/80 px-3 py-1 text-xs border border-slate-800">
          <span className={`h-2 w-2 rounded-full ${backendStatus === "healthy" ? "bg-emerald-400 animate-pulse" : "bg-cyan-400"}`} />
          <span className="text-slate-300">
            {backendStatus === "healthy" ? "FastAPI Connected" : "Local Engine Ready"}
          </span>
        </div>

        <div className="hidden items-center space-x-1.5 rounded-md bg-slate-800/50 px-2.5 py-1 text-xs font-mono text-slate-300 border border-slate-700/60 sm:flex">
          <Terminal className="h-3.5 w-3.5 text-cyan-400" />
          <span>simulated-agent-v1</span>
        </div>

        <button
          onClick={onNewExperiment}
          className="flex items-center space-x-2 rounded-lg bg-gradient-to-r from-cyan-500 to-indigo-600 px-4 py-2 text-xs font-semibold text-white shadow-md shadow-cyan-500/20 transition-all hover:brightness-110 hover:shadow-cyan-500/30 active:scale-95"
        >
          <Sparkles className="h-3.5 w-3.5" />
          <span>Run Optimization</span>
        </button>
      </div>
    </header>
  );
};
