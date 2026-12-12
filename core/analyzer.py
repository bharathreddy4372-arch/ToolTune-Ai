"""
Error analysis engine for ToolTune.
Conforms to PRD Section 5.5.
Identifies structured failure patterns, tool confusion clusters, and boundary omissions.
"""

from collections import defaultdict
from typing import Dict, List, Optional
from core.models import TestCaseResult, FailureAnalysis, FailurePattern, ToolCollection


class ErrorAnalyzer:
    """Analyzes failed evaluation decisions and synthesizes structured findings."""

    def analyze(
        self,
        results: List[TestCaseResult],
        tools: ToolCollection
    ) -> FailureAnalysis:
        failures = [r for r in results if not r.correct]
        if not failures:
            return FailureAnalysis(
                total_failures=0,
                patterns=[],
                affected_tools=[],
                recommendations=["All queries routed accurately. No regressions detected."]
            )

        # Track confusion pairs: (expected, got) -> list of sample queries
        confusion_pairs = defaultdict(list)
        unnecessary_calls = defaultdict(list)
        missed_calls = defaultdict(list)
        affected_tools_set = set()

        for r in failures:
            tc = r.test_case
            exp = tc.expected_tool_ids[0] if tc.expected_tool_ids else "NO_TOOL"
            got = r.decision.selected_tool_id or "NO_TOOL"

            if r.error_type == "CONFUSION":
                confusion_pairs[(exp, got)].append(tc.query)
                affected_tools_set.add(exp)
                affected_tools_set.add(got)
            elif r.error_type == "UNNECESSARY_CALL":
                unnecessary_calls[got].append(tc.query)
                affected_tools_set.add(got)
            elif r.error_type == "MISSED_CALL":
                missed_calls[exp].append(tc.query)
                affected_tools_set.add(exp)

        patterns: List[FailurePattern] = []

        # 1. Confusion pair patterns
        for (exp, got), queries in sorted(confusion_pairs.items(), key=lambda x: len(x[1]), reverse=True):
            patterns.append(
                FailurePattern(
                    pattern_type="CONFUSION_PAIR",
                    tool_a=exp,
                    tool_b=got,
                    count=len(queries),
                    sample_queries=queries[:3],
                    suggested_action=(
                        f"Add negative boundaries between '{exp}' and '{got}'. "
                        f"Explicitly specify in '{got}' description: 'Do NOT use for {exp} tasks'."
                    )
                )
            )

        # 2. Unnecessary calls (hallucinated tool selection on conversational/abstention queries)
        for tool_name, queries in sorted(unnecessary_calls.items(), key=lambda x: len(x[1]), reverse=True):
            patterns.append(
                FailurePattern(
                    pattern_type="UNNECESSARY_CALL",
                    tool_a=tool_name,
                    tool_b=None,
                    count=len(queries),
                    sample_queries=queries[:3],
                    suggested_action=(
                        f"Tool '{tool_name}' has an overly broad description that captures general conversation. "
                        f"Narrow its scope and require explicit invocation intent."
                    )
                )
            )

        # 3. Missed calls (model abstained or failed to trigger tool)
        for tool_name, queries in sorted(missed_calls.items(), key=lambda x: len(x[1]), reverse=True):
            patterns.append(
                FailurePattern(
                    pattern_type="MISSED_CALL",
                    tool_a=tool_name,
                    tool_b=None,
                    count=len(queries),
                    sample_queries=queries[:3],
                    suggested_action=(
                        f"Tool '{tool_name}' description lacks clear trigger keywords for these user requests. "
                        f"Add explicit invocation conditions and relevant domain terms."
                    )
                )
            )

        # High-level recommendations
        recommendations = []
        if confusion_pairs:
            top_pair = max(confusion_pairs.items(), key=lambda x: len(x[1]))
            recommendations.append(
                f"High-priority conflict: '{top_pair[0][0]}' vs '{top_pair[0][1]}' ({len(top_pair[1])} misroutes). "
                f"Establish contrastive disambiguation phrases."
            )
        if unnecessary_calls:
            recommendations.append(
                f"Abstention failures: {sum(len(q) for q in unnecessary_calls.values())} queries triggered tools unnecessarily. "
                f"Tighten preconditions to prevent false positive triggers."
            )
        if missed_calls:
            recommendations.append(
                f"Coverage gaps: {sum(len(q) for q in missed_calls.values())} tool requests were missed. "
                f"Enrich descriptions with positive invocation examples."
            )

        return FailureAnalysis(
            total_failures=len(failures),
            patterns=patterns,
            affected_tools=sorted(list(affected_tools_set)),
            recommendations=recommendations
        )
