"""
Optimization engine for ToolTune.
Conforms strictly to PRD Section 7 and Section 15.
Implements the multi-round iterative candidate generation, regression gating,
lineage preservation, and held-out test evaluation.
"""

import asyncio
import difflib
from typing import Callable, Dict, List, Optional
from core.models import (
    ToolCollection,
    TestCase,
    Candidate,
    EvaluationMetrics,
    RegressionPolicy,
    FailureAnalysis
)
from core.evaluator import ToolEvaluator
from core.analyzer import ErrorAnalyzer
from core.regression import RegressionGate
from core.providers.base import BaseProvider


class OptimizationEngine:
    """Orchestrates iterative LLM description rewriting and empirical validation."""

    def __init__(
        self,
        provider: BaseProvider,
        evaluator: Optional[ToolEvaluator] = None,
        analyzer: Optional[ErrorAnalyzer] = None,
        regression_gate: Optional[RegressionGate] = None,
        max_iterations: int = 4,
        candidates_per_iteration: int = 3,
        patience: int = 2,
        target_accuracy: float = 95.0,
        max_budget: float = 15.0
    ):
        self.provider = provider
        self.evaluator = evaluator or ToolEvaluator(provider)
        self.analyzer = analyzer or ErrorAnalyzer()
        self.regression_gate = regression_gate or RegressionGate()
        self.max_iterations = max_iterations
        self.candidates_per_iteration = candidates_per_iteration
        self.patience = patience
        self.target_accuracy = target_accuracy
        self.max_budget = max_budget

    def _compute_diff(self, original_desc: str, new_desc: str) -> Dict[str, str]:
        return {
            "before": original_desc,
            "after": new_desc,
            "is_modified": original_desc.strip() != new_desc.strip()
        }

    async def run_optimization(
        self,
        initial_tools: ToolCollection,
        train_cases: List[TestCase],
        val_cases: List[TestCase],
        test_cases: Optional[List[TestCase]] = None,
        progress_callback: Optional[Callable[[Dict], None]] = None
    ) -> Dict[str, any]:
        """
        Execute the full optimization loop conforming to PRD Section 7.1.
        Preserves complete candidate history, enforces regression gates,
        and finally validates the best candidate on the held-out test set.
        """
        experiment_cost = 0.0
        all_candidates: List[Candidate] = []

        def _notify(stage: str, message: str, data: dict = None):
            if progress_callback:
                payload = {"stage": stage, "message": message}
                if data:
                    payload.update(data)
                progress_callback(payload)

        _notify("start", f"Beginning optimization experiment with target {self.target_accuracy}% accuracy")

        # Step 1: Baseline Evaluation on Train and Validation
        _notify("baseline_eval", "Evaluating baseline tool descriptions on Train and Validation splits...")
        train_baseline_metrics, train_baseline_results = await self.evaluator.evaluate_split(
            train_cases, initial_tools, split_name="train"
        )
        val_baseline_metrics, val_baseline_results = await self.evaluator.evaluate_split(
            val_cases, initial_tools, split_name="validation"
        )
        experiment_cost += (train_baseline_metrics.total_estimated_cost + val_baseline_metrics.total_estimated_cost)

        baseline_candidate = Candidate(
            candidate_id="cand_baseline",
            iteration=0,
            parent_candidate_id=None,
            descriptions=initial_tools.get_descriptions(),
            train_metrics=train_baseline_metrics,
            validation_metrics=val_baseline_metrics,
            status="baseline"
        )
        all_candidates.append(baseline_candidate)

        _notify(
            "baseline_completed",
            f"Baseline established. Train: {train_baseline_metrics.accuracy}%, Val: {val_baseline_metrics.accuracy}%",
            {
                "baseline_train_acc": train_baseline_metrics.accuracy,
                "baseline_val_acc": val_baseline_metrics.accuracy,
                "macro_acc": val_baseline_metrics.macro_accuracy,
                "no_tool_acc": val_baseline_metrics.no_tool_accuracy
            }
        )

        best_candidate = baseline_candidate
        best_val_score = val_baseline_metrics.accuracy
        best_candidate_tools = initial_tools

        rounds_without_improvement = 0
        stopping_reason = "Max iterations reached"

        # Step 2: Iterative Optimization Loop
        for iteration in range(1, self.max_iterations + 1):
            _notify("iteration_start", f"Starting optimization iteration {iteration}/{self.max_iterations}")

            # Check stopping conditions: budget
            if experiment_cost >= self.max_budget:
                stopping_reason = f"Budget limit reached (${experiment_cost:.2f} >= ${self.max_budget:.2f})"
                _notify("stopping", stopping_reason)
                break

            # Analyze failures from best candidate on training dataset
            # (Note: we only inspect training failures, keeping validation & test unseen by optimizer prompt!)
            train_metrics, train_results = await self.evaluator.evaluate_split(
                train_cases, best_candidate_tools, split_name="train"
            )
            experiment_cost += train_metrics.total_estimated_cost

            failure_analysis = self.analyzer.analyze(train_results, best_candidate_tools)
            _notify(
                "analysis_done",
                f"Iteration {iteration}: Error analysis found {failure_analysis.total_failures} failures across {len(failure_analysis.patterns)} patterns",
                {"failure_analysis": failure_analysis.model_dump()}
            )

            if failure_analysis.total_failures == 0:
                stopping_reason = "Zero training failures achieved"
                _notify("stopping", stopping_reason)
                break

            # Generate candidate rewrites using provider
            _notify("generating_rewrites", f"Generating {self.candidates_per_iteration} description candidates...")
            candidate_rewrites = await self.provider.generate_rewrites(
                current_tools=best_candidate_tools.tools,
                failure_analysis=failure_analysis,
                count=self.candidates_per_iteration
            )

            iteration_promoted = False

            # Evaluate each candidate
            for c_idx, rewrites in enumerate(candidate_rewrites, start=1):
                cand_id = f"cand_iter_{iteration}_var_{c_idx}"
                _notify("evaluating_candidate", f"Evaluating {cand_id}...")

                candidate_tools = initial_tools.with_descriptions(rewrites, new_version=f"v{iteration}.{c_idx}")

                # Diff computation against initial baseline
                diffs = {}
                for t in initial_tools.tools:
                    diffs[t.id] = self._compute_diff(initial_tools.get_descriptions()[t.id], rewrites.get(t.id, t.description))

                # Evaluate on validation split
                cand_val_metrics, cand_val_results = await self.evaluator.evaluate_split(
                    val_cases, candidate_tools, split_name="validation"
                )
                experiment_cost += cand_val_metrics.total_estimated_cost

                # Evaluate regression gate against baseline and parent
                passed_gate, violations = self.regression_gate.check_candidate(
                    candidate_metrics=cand_val_metrics,
                    baseline_metrics=val_baseline_metrics,
                    candidate_descriptions=rewrites
                )

                candidate_obj = Candidate(
                    candidate_id=cand_id,
                    iteration=iteration,
                    parent_candidate_id=best_candidate.candidate_id,
                    descriptions=rewrites,
                    diff_summary=diffs,
                    validation_metrics=cand_val_metrics,
                    status="promoted" if passed_gate and cand_val_metrics.accuracy > best_val_score else ("rejected" if not passed_gate else "evaluated"),
                    rejection_reason="; ".join(violations) if not passed_gate else None
                )
                all_candidates.append(candidate_obj)

                _notify(
                    "candidate_evaluated",
                    f"{cand_id}: Val Accuracy {cand_val_metrics.accuracy}% (Gate: {'PASSED' if passed_gate else 'REJECTED'})",
                    {
                        "candidate_id": cand_id,
                        "val_accuracy": cand_val_metrics.accuracy,
                        "passed_gate": passed_gate,
                        "violations": violations
                    }
                )

                # Promotion decision
                if passed_gate:
                    # Preference rule (PRD Section 7.3): If tie, prefer lower tokens
                    if cand_val_metrics.accuracy > best_val_score or (
                        cand_val_metrics.accuracy == best_val_score and cand_val_metrics.avg_tokens_per_query < best_candidate.validation_metrics.avg_tokens_per_query
                    ):
                        best_candidate = candidate_obj
                        best_val_score = cand_val_metrics.accuracy
                        best_candidate_tools = candidate_tools
                        iteration_promoted = True
                        _notify("candidate_promoted", f"New best candidate promoted: {cand_id} with {best_val_score}% accuracy")

            if iteration_promoted:
                rounds_without_improvement = 0
            else:
                rounds_without_improvement += 1

            # Check target accuracy
            if best_val_score >= self.target_accuracy:
                stopping_reason = f"Target accuracy reached ({best_val_score}% >= {self.target_accuracy}%)"
                _notify("stopping", stopping_reason)
                break

            # Check patience
            if rounds_without_improvement >= self.patience:
                stopping_reason = f"Early stopping triggered: no validation improvement for {self.patience} rounds"
                _notify("stopping", stopping_reason)
                break

        # Step 3: Final Unbiased Evaluation on Held-out Test Set (PRD Section 6.2 & 15)
        # "Run one final evaluation on the untouched test set."
        test_baseline_metrics = None
        final_test_metrics = None
        if test_cases and len(test_cases) > 0:
            _notify("final_test_eval", "Running final evaluation on untouched held-out test set...")
            test_baseline_metrics, _ = await self.evaluator.evaluate_split(
                test_cases, initial_tools, split_name="test"
            )
            final_test_metrics, final_test_results = await self.evaluator.evaluate_split(
                test_cases, best_candidate_tools, split_name="test"
            )
            experiment_cost += (test_baseline_metrics.total_estimated_cost + final_test_metrics.total_estimated_cost)
            best_candidate.test_metrics = final_test_metrics

            _notify(
                "final_test_completed",
                f"Held-out Test: Baseline {test_baseline_metrics.accuracy}% -> Optimized {final_test_metrics.accuracy}% "
                f"({final_test_metrics.accuracy - test_baseline_metrics.accuracy:+.1f}pp lift)"
            )

        return {
            "experiment_id": f"exp_{best_candidate.candidate_id}",
            "baseline_candidate": baseline_candidate,
            "best_candidate": best_candidate,
            "best_tools": best_candidate_tools,
            "all_candidates": all_candidates,
            "stopping_reason": stopping_reason,
            "total_iterations": iteration if 'iteration' in locals() else 0,
            "total_cost": round(experiment_cost, 4),
            "baseline_train": train_baseline_metrics,
            "baseline_val": val_baseline_metrics,
            "baseline_test": test_baseline_metrics,
            "final_test": final_test_metrics
        }
