"""
OpenAI-compatible Model Provider for ToolTune.
Supports OpenAI models (gpt-4o, gpt-4o-mini, etc.) and any OpenAI-compatible API base URL.
Conforms to PRD Section 5.4, 5.6, and 12.
"""

import os
import json
import time
from typing import Dict, List, Optional
import httpx
from core.models import ToolDefinition, EvaluationDecision, FailureAnalysis
from core.providers.base import BaseProvider


class OpenAIProvider(BaseProvider):
    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: str = "gpt-4o-mini",
        base_url: str = "https://api.openai.com/v1"
    ):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY", "")
        self._model_name = model_name
        self.base_url = base_url.rstrip("/")

    @property
    def provider_name(self) -> str:
        return "openai"

    @property
    def model_name(self) -> str:
        return self._model_name

    async def predict_tool(
        self,
        query: str,
        tools: List[ToolDefinition],
        temperature: float = 0.0
    ) -> EvaluationDecision:
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY must be provided for live OpenAI evaluations.")

        formatted_tools = [t.to_openai_tool() for t in tools]
        payload = {
            "model": self._model_name,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a helpful assistant. Select the single most appropriate tool to answer the user request, or respond directly without calling any tool if none is appropriate."
                },
                {"role": "user", "content": query}
            ],
            "tools": formatted_tools,
            "tool_choice": "auto",
            "temperature": temperature
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        t0 = time.time()
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        latency_ms = (time.time() - t0) * 1000.0
        choice = data["choices"][0]["message"]
        usage = data.get("usage", {})
        prompt_tokens = usage.get("prompt_tokens", 0)
        completion_tokens = usage.get("completion_tokens", 0)

        # Cost estimate for gpt-4o-mini
        cost = (prompt_tokens * 0.00000015) + (completion_tokens * 0.0000006)

        selected_tool_id = None
        tool_calls = choice.get("tool_calls")
        if tool_calls and len(tool_calls) > 0:
            selected_tool_id = tool_calls[0]["function"]["name"]

        return EvaluationDecision(
            selected_tool_id=selected_tool_id,
            raw_response=json.dumps(choice),
            reasoning=choice.get("content"),
            latency_ms=round(latency_ms, 2),
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            estimated_cost=round(cost, 6),
            model_name=self._model_name
        )

    async def generate_rewrites(
        self,
        current_tools: List[ToolDefinition],
        failure_analysis: FailureAnalysis,
        count: int = 3,
        max_tokens_per_desc: int = 150
    ) -> List[Dict[str, str]]:
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY must be provided for live OpenAI candidate generation.")

        tools_summary = "\n".join([f"- {t.name}: {t.description}" for t in current_tools])
        failures_summary = "\n".join([
            f"- Pattern: {p.pattern_type} | Confused {p.tool_a} with {p.tool_b} ({p.count} times). Examples: {p.sample_queries[:2]}"
            for p in failure_analysis.patterns
        ])

        system_prompt = f"""You are an expert AI Agent Architect specializing in LLM tool selection optimization.
Your goal is to rewrite tool descriptions to eliminate routing ambiguities, reduce confusion between similar tools, and establish sharp negative boundaries ("Do NOT use for...").

Rules:
1. Do NOT change tool names or schemas.
2. Provide explicit positive triggers and sharp negative boundaries.
3. Keep descriptions under {max_tokens_per_desc} words.
4. Output a JSON object mapping each tool name to its revised description.
"""

        user_prompt = f"""Current Tools:
{tools_summary}

Observed Failure Patterns:
{failures_summary}

Generate a JSON object with keys for each tool name and the improved description value:
{{
  "search_web": "...",
  "search_documents": "...",
  ...
}}"""

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        candidates = []
        for i in range(count):
            temp = 0.4 + (i * 0.2)
            payload = {
                "model": self._model_name,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                "response_format": {"type": "json_object"},
                "temperature": temp
            }

            async with httpx.AsyncClient(timeout=45.0) as client:
                resp = await client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
                resp.raise_for_status()
                data = resp.json()

            content = data["choices"][0]["message"]["content"]
            parsed = json.loads(content)
            candidates.append(parsed)

        return candidates
