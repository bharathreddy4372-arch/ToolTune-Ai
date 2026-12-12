"""
Unit and integration test suite for ToolTune core evaluation and optimization engine.
Conforms to PRD Section 15.
"""

import pytest
import asyncio
import json
from pathlib import Path

from core.models import ToolCollection, ToolDefinition, TestCase, RegressionPolicy
from core.dataset import DatasetManager
from core.evaluator import ToolEvaluator
from core.analyzer import ErrorAnalyzer
from core.regression import RegressionGate
from core.optimizer import OptimizationEngine
from core.exporter import ToolTuneExporter
from core.providers.simulated import SimulatedProvider


@pytest.fixture
def sample_tools():
    return ToolCollection(
        name="Test Toolset",
        version="1.0.0",
        tools=[
            ToolDefinition(
                id="search_documents",
                name="search_documents",
                description="Search internal uploaded files and PDFs. Do not use for general web search."
            ),
            ToolDefinition(
                id="search_web",
                name="search_web",
                description="Search public internet web pages. Do not use for uploaded files."
            ),
            ToolDefinition(
                id="calculate",
                name="calculate",
                description="Compute arithmetic and math expressions."
            )
        ]
    )


@pytest.fixture
def sample_dataset():
    cases = [
        TestCase(query_id="q1", query="Search our uploaded PDF contract.", expected_tool_ids=["search_documents"], split="train"),
        TestCase(query_id="q2", query="What is the capital of France on Wikipedia?", expected_tool_ids=["search_web"], split="train"),
        TestCase(query_id="q3", query="Calculate 25 * 40.", expected_tool_ids=["calculate"], split="train"),
        TestCase(query_id="q4", query="Tell me a bedtime story.", expected_tool_ids=[], expected_behavior="NO_TOOL", split="train"),

        TestCase(query_id="q5", query="Search uploaded handbook for leave policy.", expected_tool_ids=["search_documents"], split="validation"),
        TestCase(query_id="q6", query="What is the latest world population online?", expected_tool_ids=["search_web"], split="validation"),
        TestCase(query_id="q7", query="What is 100 divided by 4?", expected_tool_ids=["calculate"], split="validation"),
        TestCase(query_id="q8", query="Write a poem about rain.", expected_tool_ids=[], expected_behavior="NO_TOOL", split="validation"),

        TestCase(query_id="q9", query="Find the quarterly report PDF.", expected_tool_ids=["search_documents"], split="test"),
        TestCase(query_id="q10", query="Search google for news.", expected_tool_ids=["search_web"], split="test"),
    ]
    return DatasetManager(cases)


def test_dataset_manager_splits_and_leakage(sample_dataset):
    val_status = sample_dataset.validate_splits()
    assert val_status["is_valid"] is True
    assert val_status["leakage_train_val_count"] == 0
    assert val_status["leakage_train_test_count"] == 0
    assert len(sample_dataset.get_split("train")) == 4
    assert len(sample_dataset.get_split("validation")) == 4
    assert len(sample_dataset.get_split("test")) == 2


@pytest.mark.asyncio
async def test_tool_evaluator(sample_tools, sample_dataset):
    provider = SimulatedProvider()
    evaluator = ToolEvaluator(provider)
    val_cases = sample_dataset.get_split("validation")

    metrics, results = await evaluator.evaluate_split(val_cases, sample_tools, split_name="validation")

    assert metrics.total_queries == 4
    assert metrics.accuracy >= 75.0
    assert metrics.no_tool_accuracy == 100.0
    assert "search_documents" in metrics.tool_accuracies
    assert metrics.avg_latency_ms > 0
    assert metrics.total_tokens > 0


def test_error_analyzer(sample_tools):
    analyzer = ErrorAnalyzer()
    # Mock a confusion failure
    from core.models import TestCaseResult, EvaluationDecision
    fail_case = TestCase(query_id="q_fail", query="Search email attachment", expected_tool_ids=["search_email"])
    decision = EvaluationDecision(selected_tool_id="search_documents")
    fail_result = TestCaseResult(test_case=fail_case, decision=decision, correct=False, error_type="CONFUSION")

    analysis = analyzer.analyze([fail_result], sample_tools)
    assert analysis.total_failures == 1
    assert len(analysis.patterns) == 1
    assert analysis.patterns[0].pattern_type == "CONFUSION_PAIR"
    assert analysis.patterns[0].tool_a == "search_email"
    assert analysis.patterns[0].tool_b == "search_documents"


def test_regression_gate(sample_tools):
    gate = RegressionGate(RegressionPolicy(min_overall_accuracy_delta=0.0, max_tool_regressions=1))
    from core.models import EvaluationMetrics

    baseline_metrics = EvaluationMetrics(
        dataset_split="val", total_queries=10, correct_decisions=8,
        accuracy=80.0, macro_accuracy=80.0, no_tool_accuracy=90.0,
        tool_accuracies={"tool1": 80.0}, tool_counts={"tool1": 10},
        confusion_matrix={}, avg_latency_ms=50.0, p50_latency_ms=50.0,
        p95_latency_ms=55.0, total_prompt_tokens=100, total_completion_tokens=20,
        total_tokens=120, avg_tokens_per_query=12.0, total_estimated_cost=0.001,
        failure_breakdown={}
    )

    # Regressed candidate
    regressed_metrics = baseline_metrics.model_copy()
    regressed_metrics.accuracy = 65.0
    passed, violations = gate.check_candidate(regressed_metrics, baseline_metrics, {"tool1": "short desc"})
    assert passed is False
    assert any("accuracy regressed" in v for v in violations)


def test_exporter(sample_tools):
    openai_tools = ToolTuneExporter.to_openai_tools(sample_tools)
    assert len(openai_tools) == 3
    assert openai_tools[0]["type"] == "function"
    assert openai_tools[0]["function"]["name"] == "search_documents"

    collection_json = ToolTuneExporter.to_tool_collection_json(sample_tools)
    assert "search_documents" in collection_json


@pytest.mark.asyncio
async def test_optimization_engine_end_to_end():
    vague_tools = ToolCollection(
        name="Ambiguous Toolset",
        tools=[
            ToolDefinition(id="search_documents", name="search_documents", description="Search files and documents."),
            ToolDefinition(id="search_web", name="search_web", description="Search information online.")
        ]
    )
    # Include an ambiguous query where search_documents captures it erroneously
    train_cases = [
        TestCase(query_id="q1", query="Search our uploaded PDF contract.", expected_tool_ids=["search_documents"], split="train"),
        TestCase(query_id="q2", query="Find the message Alice sent to my email inbox.", expected_tool_ids=["search_web"], split="train"), # will fail initially
    ]
    val_cases = [
        TestCase(query_id="q3", query="Search uploaded handbook.", expected_tool_ids=["search_documents"], split="validation"),
        TestCase(query_id="q4", query="Search public news online.", expected_tool_ids=["search_web"], split="validation"),
    ]
    test_cases = [
        TestCase(query_id="q5", query="Look in uploaded files.", expected_tool_ids=["search_documents"], split="test"),
        TestCase(query_id="q6", query="Search internet.", expected_tool_ids=["search_web"], split="test"),
    ]

    provider = SimulatedProvider()
    engine = OptimizationEngine(provider=provider, max_iterations=2, candidates_per_iteration=2)

    result = await engine.run_optimization(
        initial_tools=vague_tools,
        train_cases=train_cases,
        val_cases=val_cases,
        test_cases=test_cases
    )

    assert "best_candidate" in result
    assert "baseline_candidate" in result
    assert len(result["all_candidates"]) >= 2
    assert result["final_test"] is not None
