"""
Regression testing engine and acceptance policy gates for ToolTune.
Conforms to PRD Section 5.9 and Section 7.3.
"""

from typing import Dict, List, Optional, Tuple
from core.models import EvaluationMetrics, RegressionPolicy


class RegressionGate:
    """Evaluates candidate performance against strict regression prevention rules."""

    def __init__(self, policy: Optional[RegressionPolicy] = None):
        self.policy = policy or RegressionPolicy()

    def check_candidate(
        self,
        candidate_metrics: EvaluationMetrics,
        baseline_metrics: EvaluationMetrics,
        candidate_descriptions: Dict[str, str]
    ) -> Tuple[bool, List[str]]:
        """
        Evaluate if a candidate passes all regression gates.
        Returns (passed, list_of_violations).
        """
        violations = []

        # 1. Overall validation accuracy must not decrease
        acc_delta = candidate_metrics.accuracy - baseline_metrics.accuracy
        if acc_delta < self.policy.min_overall_accuracy_delta:
            violations.append(
                f"Overall accuracy regressed: {candidate_metrics.accuracy:.1f}% vs baseline {baseline_metrics.accuracy:.1f}% "
                f"(delta {acc_delta:+.1f}pp < min threshold {self.policy.min_overall_accuracy_delta:+.1f}pp)"
            )

        # 2. No-tool abstention accuracy threshold
        if candidate_metrics.no_tool_accuracy < self.policy.min_no_tool_accuracy:
            violations.append(
                f"No-tool abstention accuracy dropped below threshold: "
                f"{candidate_metrics.no_tool_accuracy:.1f}% < required {self.policy.min_no_tool_accuracy:.1f}%"
            )

        # 3. Per-tool regression checks: No tool may lose more than max_tool_regressions
        for tool_name, base_acc in baseline_metrics.tool_accuracies.items():
            cand_acc = candidate_metrics.tool_accuracies.get(tool_name, 0.0)
            base_count = baseline_metrics.tool_counts.get(tool_name, 0)
            if base_count > 0:
                base_correct = (base_acc / 100.0) * base_count
                cand_correct = (cand_acc / 100.0) * base_count
                loss = base_correct - cand_correct
                if loss > self.policy.max_tool_regressions:
                    violations.append(
                        f"Critical regression on tool '{tool_name}': lost {int(loss)} correct queries "
                        f"(allowed max {self.policy.max_tool_regressions})"
                    )

        # 4. Description token/length limits
        for tool_name, desc in candidate_descriptions.items():
            approx_tokens = len(desc.split()) * 1.3
            if approx_tokens > self.policy.max_description_tokens_budget:
                violations.append(
                    f"Tool '{tool_name}' description exceeds token budget: "
                    f"~{int(approx_tokens)} tokens > limit {self.policy.max_description_tokens_budget}"
                )

        passed = (len(violations) == 0)
        return passed, violations
