"""
Export engine for ToolTune.
Conforms to PRD Section 5.10.
Supports OpenAI tools schemas, JSON collections, CSV results, Markdown reports, and CI JSON.
"""

import json
import csv
import io
from pathlib import Path
from typing import Dict, List, Optional
from core.models import ToolCollection, EvaluationMetrics, Candidate


class ToolTuneExporter:
    """Exports optimized tool definitions, experiment histories, and CI/CD artifacts."""

    @staticmethod
    def to_openai_tools(tools: ToolCollection) -> List[Dict]:
        """Export as OpenAI-compatible function definitions."""
        return [t.to_openai_tool() for t in tools.tools]

    @staticmethod
    def to_tool_collection_json(tools: ToolCollection, indent: int = 2) -> str:
        """Export as versioned JSON tool collection."""
        return tools.model_dump_json(indent=indent)

    @staticmethod
    def to_results_csv(candidates: List[Candidate]) -> str:
        """Export candidates evaluation progression to CSV."""
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "candidate_id",
            "iteration",
            "status",
            "val_accuracy",
            "val_macro_accuracy",
            "val_no_tool_accuracy",
            "val_avg_latency_ms",
            "val_avg_tokens",
            "rejection_reason"
        ])

        for c in candidates:
            vm = c.validation_metrics
            writer.writerow([
                c.candidate_id,
                c.iteration,
                c.status,
                vm.accuracy if vm else "N/A",
                vm.macro_accuracy if vm else "N/A",
                vm.no_tool_accuracy if vm else "N/A",
                vm.avg_latency_ms if vm else "N/A",
                vm.avg_tokens_per_query if vm else "N/A",
                c.rejection_reason or ""
            ])

        return output.getvalue()

    @staticmethod
    def to_ci_json(
        best_candidate: Candidate,
        baseline_candidate: Candidate,
        test_metrics: Optional[EvaluationMetrics] = None,
        regression_passed: bool = True
    ) -> Dict:
        """Generate machine-readable CI/CD result for regression test gates."""
        base_vm = baseline_candidate.validation_metrics
        opt_vm = best_candidate.validation_metrics

        base_val_acc = base_vm.accuracy if base_vm else 0.0
        opt_val_acc = opt_vm.accuracy if opt_vm else 0.0

        val_lift = opt_val_acc - base_val_acc

        ci_data = {
            "version": "1.0",
            "status": "PASSED" if regression_passed and val_lift >= 0 else "FAILED",
            "summary": {
                "candidate_id": best_candidate.candidate_id,
                "baseline_val_accuracy": base_val_acc,
                "optimized_val_accuracy": opt_val_acc,
                "val_accuracy_lift_pp": round(val_lift, 2),
                "regression_gate_passed": regression_passed
            },
            "held_out_test": {
                "test_accuracy": test_metrics.accuracy if test_metrics else None,
                "macro_accuracy": test_metrics.macro_accuracy if test_metrics else None,
                "no_tool_accuracy": test_metrics.no_tool_accuracy if test_metrics else None,
                "avg_latency_ms": test_metrics.avg_latency_ms if test_metrics else None,
                "avg_tokens": test_metrics.avg_tokens_per_query if test_metrics else None
            } if test_metrics else None,
            "best_descriptions": best_candidate.descriptions
        }
        return ci_data

    @staticmethod
    def to_markdown_report(
        best_candidate: Candidate,
        baseline_candidate: Candidate,
        initial_tools: ToolCollection,
        optimized_tools: ToolCollection,
        baseline_test: Optional[EvaluationMetrics] = None,
        final_test: Optional[EvaluationMetrics] = None,
        total_cost: float = 0.0,
        stopping_reason: str = "Completed"
    ) -> str:
        """Generate comprehensive Markdown evaluation report."""
        base_vm = baseline_candidate.validation_metrics
        opt_vm = best_candidate.validation_metrics

        md = []
        md.append("# ToolTune Optimization & Evaluation Report\n")
        md.append(f"**Experiment Target:** `{initial_tools.name}` (v{initial_tools.version})\n")
        md.append(f"**Outcome:** `{stopping_reason}` | **Total Experiment Cost:** `${total_cost:.4f}`\n\n")

        md.append("## 1. Executive Summary\n\n")
        md.append("| Metric | Baseline | Optimized (Best Candidate) | Change |\n")
        md.append("| :--- | :--- | :--- | :--- |\n")

        val_base = base_vm.accuracy if base_vm else 0.0
        val_opt = opt_vm.accuracy if opt_vm else 0.0
        md.append(f"| **Validation Accuracy** | {val_base:.1f}% | {val_opt:.1f}% | **{val_opt - val_base:+.1f} pp** |\n")

        if base_vm and opt_vm:
            md.append(f"| **Macro Tool Accuracy** | {base_vm.macro_accuracy:.1f}% | {opt_vm.macro_accuracy:.1f}% | {opt_vm.macro_accuracy - base_vm.macro_accuracy:+.1f} pp |\n")
            md.append(f"| **No-Tool Abstention** | {base_vm.no_tool_accuracy:.1f}% | {opt_vm.no_tool_accuracy:.1f}% | {opt_vm.no_tool_accuracy - base_vm.no_tool_accuracy:+.1f} pp |\n")
            md.append(f"| **Avg Tokens / Query** | {base_vm.avg_tokens_per_query:.1f} | {opt_vm.avg_tokens_per_query:.1f} | {opt_vm.avg_tokens_per_query - base_vm.avg_tokens_per_query:+.1f} |\n")
            md.append(f"| **p50 Latency (ms)** | {base_vm.p50_latency_ms:.1f}ms | {opt_vm.p50_latency_ms:.1f}ms | {opt_vm.p50_latency_ms - base_vm.p50_latency_ms:+.1f}ms |\n")

        if baseline_test and final_test:
            test_lift = final_test.accuracy - baseline_test.accuracy
            md.append(f"| **Held-Out Test Accuracy** | {baseline_test.accuracy:.1f}% | {final_test.accuracy:.1f}% | **{test_lift:+.1f} pp** |\n")

        md.append("\n## 2. Description Optimization Diffs\n\n")
        for tool in initial_tools.tools:
            b_desc = tool.description
            o_desc = optimized_tools.get_descriptions().get(tool.id, b_desc)
            if b_desc.strip() != o_desc.strip():
                md.append(f"### Tool: `{tool.name}`\n")
                md.append(f"- **Baseline:** *{b_desc}*\n")
                md.append(f"- **Optimized:** *{o_desc}*\n\n")

        if final_test:
            md.append("## 3. Held-out Test Confusion Analysis\n\n")
            md.append("| Expected Tool | Accuracy (%) | Total Queries |\n")
            md.append("| :--- | :--- | :--- |\n")
            for t_name, acc in final_test.tool_accuracies.items():
                cnt = final_test.tool_counts.get(t_name, 0)
                md.append(f"| `{t_name}` | {acc:.1f}% | {cnt} |\n")

        md.append("\n---\n*Generated by ToolTune — LLM Tool Selection Evaluation & Optimization Platform*\n")
        return "".join(md)
