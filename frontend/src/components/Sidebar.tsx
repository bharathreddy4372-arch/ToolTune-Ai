"use client";

import React from "react";
import {
  LayoutDashboard,
  GitCompare,
  Grid3X3,
  FileDiff,
  Wrench,
  Database,
  PlayCircle,
  FileText,
  Settings,
  ShieldCheck
} from "lucide-react";

interface SidebarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ activeTab, setActiveTab }) => {
  const navItems = [
    { id: "overview", label: "Overview", icon: LayoutDashboard, badge: null },
    { id: "experiments", label: "Optimization Runs", icon: GitCompare, badge: "3 Runs" },
    { id: "confusion", label: "Confusion Matrix", icon: Grid3X3, badge: "Heatmap" },
    { id: "diffs", label: "Description Diffs", icon: FileDiff, badge: "Live Diffs" },
    { id: "tools", label: "Tool Registry", icon: Wrench, badge: "10 Tools" },
    { id: "dataset", label: "Benchmark Dataset", icon: Database, badge: "200 Qs" },
    { id: "playground", label: "Live Playground", icon: PlayCircle, badge: "Interactive" },
    { id: "reports", label: "Reports & CI Export", icon: FileText, badge: "Exports" },
  ];

  return (
    <aside className="w-64 flex-shrink-0 border-r border-slate-800/80 bg-[#090d16]/70 p-4 flex flex-col justify-between">
      <div className="space-y-6">
        <div>
          <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            EVALUATION & OPTIMIZATION
          </p>
          <nav className="mt-2 space-y-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => setActiveTab(item.id)}
                  className={`group flex w-full items-center justify-between rounded-lg px-3 py-2 text-xs font-medium transition-all ${
                    isActive
                      ? "bg-cyan-500/10 text-cyan-300 border border-cyan-500/30 shadow-sm shadow-cyan-500/10"
                      : "text-slate-400 hover:bg-slate-800/40 hover:text-slate-200"
                  }`}
                >
                  <div className="flex items-center space-x-3">
                    <Icon className={`h-4 w-4 transition-colors ${isActive ? "text-cyan-400" : "text-slate-500 group-hover:text-slate-300"}`} />
                    <span>{item.label}</span>
                  </div>
                  {item.badge && (
                    <span className={`rounded px-1.5 py-0.5 text-[10px] font-medium ${
                      isActive ? "bg-cyan-500/20 text-cyan-300" : "bg-slate-800/60 text-slate-400"
                    }`}>
                      {item.badge}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>
        </div>

        <div>
          <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            REGRESSION GATES
          </p>
          <div className="mt-2 rounded-lg border border-slate-800 bg-slate-900/40 p-3 text-xs space-y-2">
            <div className="flex items-center justify-between text-slate-300">
              <span className="flex items-center space-x-1.5">
                <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" />
                <span className="font-medium">Active Policy</span>
              </span>
              <span className="text-[10px] text-emerald-400 font-semibold bg-emerald-500/10 px-1.5 py-0.5 rounded border border-emerald-500/20">
                STRICT
              </span>
            </div>
            <p className="text-[11px] text-slate-400">
              Delta &ge; 0.0 pp &bull; Max regression &le; 2 queries &bull; Abstention &ge; 80%
            </p>
          </div>
        </div>
      </div>

      <div className="pt-4 border-t border-slate-800/60">
        <div className="flex items-center justify-between text-xs text-slate-500 px-2">
          <span>Engine: Simulated 1.0</span>
          <span>v1.0.0-rc</span>
        </div>
      </div>
    </aside>
  );
};
