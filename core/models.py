"""
Pydantic data models for ToolTune.
Conforms strictly to PRD Section 5, 6, 7, and 10.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, AliasChoices
import time
import uuid


class ToolParameterProperty(BaseModel):
    type: str
    description: Optional[str] = None
    enum: Optional[List[str]] = None
    items: Optional[Dict[str, Any]] = None


class ToolParametersSchema(BaseModel):
    type: str = "object"
    properties: Dict[str, Any] = Field(default_factory=dict)
    required: List[str] = Field(default_factory=list)
    additionalProperties: bool = False


class ToolDefinition(BaseModel):
    id: str
    name: str
    description: str
    parameters: Dict[str, Any] = Field(default_factory=lambda: {"type": "object", "properties": {}})
    category: Optional[str] = "general"
    tags: List[str] = Field(default_factory=list)
    positive_examples: Optional[List[str]] = None
    negative_examples: Optional[List[str]] = None

    def to_openai_tool(self) -> Dict[str, Any]:
        """Convert to standard OpenAI Function Calling schema format."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters
            }
        }


class ToolCollection(BaseModel):
    id: str = Field(default_factory=lambda: f"col_{uuid.uuid4().hex[:8]}")
    name: str = Field(default="Standard Agent Toolset", validation_alias=AliasChoices("name", "collection_name"))
    version: str = "1.0.0"
    description: Optional[str] = ""
    tools: List[ToolDefinition] = Field(default_factory=list)

    def get_tool(self, tool_id_or_name: str) -> Optional[ToolDefinition]:
        for t in self.tools:
            if t.id == tool_id_or_name or t.name == tool_id_or_name:
                return t
        return None

    def get_descriptions(self) -> Dict[str, str]:
        return {t.id: t.description for t in self.tools}

    def with_descriptions(self, descriptions: Dict[str, str], new_version: str = None) -> ToolCollection:
        """Create a new version of this tool collection with revised descriptions."""
        updated_tools = []
        for t in self.tools:
            new_desc = descriptions.get(t.id, t.description)
            updated_tools.append(
                ToolDefinition(
                    id=t.id,
                    name=t.name,
                    description=new_desc,
                    parameters=t.parameters,
                    category=t.category,
                    tags=t.tags,
                    positive_examples=t.positive_examples,
                    negative_examples=t.negative_examples
                )
            )
        return ToolCollection(
            id=self.id,
            name=self.name,
            version=new_version or f"{self.version}.opt",
            description=f"Optimized from {self.version}",
            tools=updated_tools
        )


class TestCase(BaseModel):
    __test__ = False
    query_id: str
    query: str
    expected_tool_ids: List[str] = Field(default_factory=list)
    expected_behavior: str = "TOOL_CALL"  # "TOOL_CALL" or "NO_TOOL"
    category: str = "general"
    difficulty: str = "medium"  # "easy", "medium", "hard"
    split: str = "train"        # "train", "validation", "test"
    metadata: Dict[str, Any] = Field(default_factory=dict)


class EvaluationDecision(BaseModel):
    selected_tool_id: Optional[str] = None  # None indicates NO_TOOL
    raw_response: Optional[str] = None
    reasoning: Optional[str] = None
    latency_ms: float = 0.0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost: float = 0.0
    model_name: Optional[str] = None


class TestCaseResult(BaseModel):
    test_case: TestCase
    decision: EvaluationDecision
    correct: bool
    error_type: Optional[str] = None  # "CONFUSION", "UNNECESSARY_CALL", "MISSED_CALL", "NONE"
    notes: Optional[str] = None


class EvaluationMetrics(BaseModel):
    dataset_split: str
    total_queries: int
    correct_decisions: int
    accuracy: float                       # Primary Metric: (correct / total) * 100
    macro_accuracy: float                 # Macro tool accuracy across classes
    no_tool_accuracy: float               # Correct abstention rate
    tool_accuracies: Dict[str, float]     # Per-tool accuracy percentages
    tool_counts: Dict[str, int]           # Expected occurrences per tool
    confusion_matrix: Dict[str, Dict[str, int]]  # expected -> selected -> count
    avg_latency_ms: float
    p50_latency_ms: float
    p95_latency_ms: float
    total_prompt_tokens: int
    total_completion_tokens: int
    total_tokens: int
    avg_tokens_per_query: float
    total_estimated_cost: float
    failure_breakdown: Dict[str, int]
    timestamp: float = Field(default_factory=time.time)


class Candidate(BaseModel):
    candidate_id: str = Field(default_factory=lambda: f"cand_{uuid.uuid4().hex[:8]}")
    iteration: int
    parent_candidate_id: Optional[str] = None
    descriptions: Dict[str, str]
    diff_summary: Dict[str, Dict[str, Any]] = Field(default_factory=dict)  # tool_id -> {"before": ..., "after": ..., "is_modified": bool}
    train_metrics: Optional[EvaluationMetrics] = None
    validation_metrics: Optional[EvaluationMetrics] = None
    test_metrics: Optional[EvaluationMetrics] = None
    status: str = "evaluated"  # "pending", "evaluated", "rejected", "promoted"
    rejection_reason: Optional[str] = None
    timestamp: float = Field(default_factory=time.time)


class RegressionPolicy(BaseModel):
    min_overall_accuracy_delta: float = 0.0   # Validation accuracy must not decrease (>= parent)
    max_tool_regressions: int = 2             # No single tool may lose more than X correct queries
    min_no_tool_accuracy: float = 80.0        # Abstention accuracy threshold %
    max_description_tokens_budget: int = 180  # Max words/tokens per description to prevent prompt inflation


class FailurePattern(BaseModel):
    pattern_type: str  # "CONFUSION_PAIR", "UNNECESSARY_CALL", "MISSED_CALL", "AMBIGUOUS_SCOPE"
    tool_a: str
    tool_b: Optional[str] = None
    count: int
    sample_queries: List[str] = Field(default_factory=list)
    suggested_action: str


class FailureAnalysis(BaseModel):
    total_failures: int
    patterns: List[FailurePattern] = Field(default_factory=list)
    affected_tools: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
