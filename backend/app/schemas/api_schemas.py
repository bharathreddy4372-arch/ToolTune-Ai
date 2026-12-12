"""
Pydantic API request and response schemas conforming to PRD Section 11 REST API.
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, ConfigDict


# --- Projects ---
class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = ""
    workspace_id: Optional[str] = "ws_default"


class ProjectResponse(BaseModel):
    id: str
    workspace_id: str
    name: str
    description: Optional[str] = ""
    created_at: float

    model_config = ConfigDict(from_attributes=True)


# --- Tool Collections & Definitions ---
class ToolDefinitionCreate(BaseModel):
    tool_identifier: str
    name: str
    description: str
    parameters_schema: Optional[Dict[str, Any]] = Field(default_factory=dict, alias="schema_json")
    category: Optional[str] = "general"
    tags: Optional[List[str]] = Field(default_factory=list)


class ToolCollectionCreate(BaseModel):
    name: str
    description: Optional[str] = ""
    tools: Optional[List[ToolDefinitionCreate]] = None


class ToolCollectionVersionResponse(BaseModel):
    id: str
    collection_id: str
    version_number: str
    created_at: float
    tools: List[Dict[str, Any]]

    model_config = ConfigDict(from_attributes=True)


# --- Datasets ---
class TestCaseCreate(BaseModel):
    query_id: str
    query: str
    expected_tools: List[str] = Field(default_factory=list)
    expected_behavior: str = "TOOL_CALL"
    category: str = "general"
    difficulty: str = "medium"
    split: str = "train"
    metadata_json: Optional[Dict[str, Any]] = Field(default_factory=dict)


class DatasetCreate(BaseModel):
    name: str
    description: Optional[str] = ""
    test_cases: Optional[List[TestCaseCreate]] = None


class DatasetVersionResponse(BaseModel):
    id: str
    dataset_id: str
    version_number: str
    created_at: float
    total_cases: int

    model_config = ConfigDict(from_attributes=True)


# --- Experiments ---
class TargetModelConfig(BaseModel):
    provider: str = "simulated"  # "simulated", "openai", "gemini"
    model: str = "simulated-agent-v1"
    temperature: float = 0.0
    api_key: Optional[str] = None


class OptimizerConfig(BaseModel):
    maxIterations: int = 3
    candidatesPerIteration: int = 3
    targetAccuracy: float = 95.0
    maxDescriptionTokens: int = 150


class BudgetConfig(BaseModel):
    currency: str = "USD"
    maxEstimatedCost: float = 15.0


class ExperimentCreate(BaseModel):
    projectId: str
    name: Optional[str] = "Optimization Experiment"
    toolCollectionVersionId: str
    datasetVersionId: str
    targetModel: TargetModelConfig = Field(default_factory=TargetModelConfig)
    optimizer: OptimizerConfig = Field(default_factory=OptimizerConfig)
    budget: BudgetConfig = Field(default_factory=BudgetConfig)


class CandidateResponse(BaseModel):
    id: str
    candidate_identifier: str
    iteration: int
    parent_candidate_id: Optional[str] = None
    descriptions: Dict[str, str]
    diff_summary: Dict[str, Any]
    validation_accuracy: Optional[float] = None
    validation_macro_accuracy: Optional[float] = None
    validation_no_tool_accuracy: Optional[float] = None
    validation_avg_latency_ms: Optional[float] = None
    validation_avg_tokens: Optional[float] = None
    test_accuracy: Optional[float] = None
    status: str
    rejection_reason: Optional[str] = None
    created_at: float

    model_config = ConfigDict(from_attributes=True)


class ExperimentResponse(BaseModel):
    id: str
    project_id: str
    name: str
    tool_collection_version_id: str
    dataset_version_id: str
    target_provider: str
    target_model: str
    status: str
    stopping_reason: Optional[str] = None
    best_candidate_id: Optional[str] = None
    summary_metrics: Dict[str, Any]
    created_at: float
    completed_at: Optional[float] = None

    model_config = ConfigDict(from_attributes=True)
