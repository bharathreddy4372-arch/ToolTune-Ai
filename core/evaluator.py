"""
Evaluation engine for ToolTune.
Conforms to PRD Section 5.4, 6.3, and 6.4.
Evaluates model routing decisions against labeled benchmarks, computes primary & secondary metrics.
"""

import asyncio
import math
from typing import Dict, List, Optional, Tuple
from core.models import (
    ToolCollection,
    TestCase,
    EvaluationDecision,
    TestCaseResult,
    EvaluationMetrics
)
from core.providers.base import BaseProvider


class ToolEvaluator:
    """Evaluates LLM tool selection against a labeled benchmark split."""

    def __init__(self, provider: BaseProvider):
        self.provider = provider

    async def evaluate_single(
        self,
        test_case: TestCase,
        tools: ToolCollection,
        temperature: float = 0.0
    ) -> TestCaseResult:
        """Evaluate a single test case."""
        decision = await self.provider.predict_tool(
            query=test_case.query,
            tools=tools.tools,
            temperature=temperature
        )

        selected = decision.selected_tool_id
        expected_ids = set(test_case.expected_tool_ids)
        expected_is_no_tool = (len(expected_ids) == 0 or test_case.expected_behavior == "NO_TOOL")

        # Determine correctness
        if expected_is_no_tool:
            correct = (selected is None)
            error_type = "NONE" if correct else "UNNECESSARY_CALL"
        else:
            if selected is None:
                correct = False
                error_type = "MISSED_CALL"
            elif selected in expected_ids:
                correct = True
                error_type = "NONE"
            else:
                correct = False
                error_type = "CONFUSION"

        return TestCaseResult(
            test_case=test_case,
            decision=decision,
            correct=correct,
            error_type=error_type,
            notes=f"Expected: {list(expected_ids) if expected_ids else 'NO_TOOL'}, Got: {selected or 'NO_TOOL'}"
        )

    async def evaluate_split(
        self,
        test_cases: List[TestCase],
        tools: ToolCollection,
        split_name: str = "custom",
        temperature: float = 0.0,
        concurrency: int = 10
    ) -> Tuple[EvaluationMetrics, List[TestCaseResult]]:
        """
        Evaluate a complete benchmark split with controlled concurrency.
        """
        semaphore = asyncio.Semaphore(concurrency)

        async def _bounded_eval(tc: TestCase):
            async with semaphore:
                return await self.evaluate_single(tc, tools, temperature)

        tasks = [_bounded_eval(tc) for tc in test_cases]
        results: List[TestCaseResult] = await asyncio.gather(*tasks)

        # Compute metrics
        total = len(results)
        if total == 0:
            raise ValueError("Cannot evaluate an empty test case set.")

        correct_count = sum(1 for r in results if r.correct)
        accuracy = (correct_count / total) * 100.0

        # Confusion Matrix and Tool-specific stats
        # Keys include all tool names plus "NO_TOOL"
        all_keys = [t.id for t in tools.tools] + ["NO_TOOL"]
        confusion_matrix: Dict[str, Dict[str, int]] = {k1: {k2: 0 for k2 in all_keys} for k1 in all_keys}

        tool_expected_counts: Dict[str, int] = {k: 0 for k in all_keys}
        tool_correct_counts: Dict[str, int] = {k: 0 for k in all_keys}
        failure_breakdown = {"CONFUSION": 0, "UNNECESSARY_CALL": 0, "MISSED_CALL": 0}

        latencies = []
        total_prompt_tokens = 0
        total_completion_tokens = 0
        total_cost = 0.0

        for r in results:
            tc = r.test_case
            exp_key = tc.expected_tool_ids[0] if tc.expected_tool_ids else "NO_TOOL"
            got_key = r.decision.selected_tool_id or "NO_TOOL"

            confusion_matrix[exp_key][got_key] = confusion_matrix[exp_key].get(got_key, 0) + 1
            tool_expected_counts[exp_key] = tool_expected_counts.get(exp_key, 0) + 1

            if r.correct:
                tool_correct_counts[exp_key] = tool_correct_counts.get(exp_key, 0) + 1
            else:
                if r.error_type in failure_breakdown:
                    failure_breakdown[r.error_type] += 1

            latencies.append(r.decision.latency_ms)
            total_prompt_tokens += r.decision.prompt_tokens
            total_completion_tokens += r.decision.completion_tokens
            total_cost += r.decision.estimated_cost

        # Per-tool accuracy percentages
        tool_accuracies: Dict[str, float] = {}
        tool_acc_values = []
        for k in all_keys:
            exp_c = tool_expected_counts.get(k, 0)
            if exp_c > 0:
                acc = (tool_correct_counts.get(k, 0) / exp_c) * 100.0
                tool_accuracies[k] = round(acc, 2)
                tool_acc_values.append(acc)

        macro_accuracy = float(sum(tool_acc_values) / len(tool_acc_values)) if tool_acc_values else 0.0
        no_tool_acc = tool_accuracies.get("NO_TOOL", 100.0)

        # Latency percentiles
        sorted_lat = sorted(latencies) if latencies else [0.0]
        avg_lat = float(sum(sorted_lat) / len(sorted_lat)) if sorted_lat else 0.0
        p50 = float(sorted_lat[int(len(sorted_lat) * 0.50)]) if sorted_lat else 0.0
        p95 = float(sorted_lat[min(int(len(sorted_lat) * 0.95), len(sorted_lat) - 1)]) if sorted_lat else 0.0

        metrics = EvaluationMetrics(
            dataset_split=split_name,
            total_queries=total,
            correct_decisions=correct_count,
            accuracy=round(accuracy, 2),
            macro_accuracy=round(macro_accuracy, 2),
            no_tool_accuracy=round(no_tool_acc, 2),
            tool_accuracies=tool_accuracies,
            tool_counts=tool_expected_counts,
            confusion_matrix=confusion_matrix,
            avg_latency_ms=round(avg_lat, 2),
            p50_latency_ms=round(p50, 2),
            p95_latency_ms=round(p95, 2),
            total_prompt_tokens=total_prompt_tokens,
            total_completion_tokens=total_completion_tokens,
            total_tokens=total_prompt_tokens + total_completion_tokens,
            avg_tokens_per_query=round((total_prompt_tokens + total_completion_tokens) / total, 1),
            total_estimated_cost=round(total_cost, 6),
            failure_breakdown=failure_breakdown
        )

        return metrics, results
