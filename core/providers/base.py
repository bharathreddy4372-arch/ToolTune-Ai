"""
Base model provider interface for ToolTune.
Conforms to PRD Section 5.4, 5.6, and 9.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional
from core.models import ToolDefinition, EvaluationDecision, FailureAnalysis


class BaseProvider(ABC):
    """Abstract adapter interface for LLM model providers."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        pass

    @property
    @abstractmethod
    def model_name(self) -> str:
        pass

    @abstractmethod
    async def predict_tool(
        self,
        query: str,
        tools: List[ToolDefinition],
        temperature: float = 0.0
    ) -> EvaluationDecision:
        """
        Evaluate single-step tool selection for a query against a toolset.
        Returns EvaluationDecision with selected_tool_id (or None for NO_TOOL), latency, and tokens.
        """
        pass

    @abstractmethod
    async def generate_rewrites(
        self,
        current_tools: List[ToolDefinition],
        failure_analysis: FailureAnalysis,
        count: int = 3,
        max_tokens_per_desc: int = 150
    ) -> List[Dict[str, str]]:
        """
        Generate candidate description rewrites based on failure analysis.
        Returns a list of dicts mapping tool_id -> revised_description.
        """
        pass
