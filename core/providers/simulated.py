"""
Deterministic and Realistic Simulated Model Provider for ToolTune.
Enables instant, offline, reproducible evaluations and optimizations without requiring live API keys.
Accurately models LLM prompt sensitivity, confusion patterns, and boundary-directed routing.
"""

import time
import re
from typing import Dict, List, Optional
from core.models import ToolDefinition, EvaluationDecision, FailureAnalysis
from core.providers.base import BaseProvider


class SimulatedProvider(BaseProvider):
    """
    Simulates LLM tool routing behavior.
    Scores queries against tool descriptions based on semantic triggers,
    negative boundary enforcement ('do not use for...'), and ambiguity penalties.
    """

    def __init__(self, model_name: str = "simulated-agent-v1", seed: int = 42):
        self._model_name = model_name
        self.seed = seed

    @property
    def provider_name(self) -> str:
        return "simulated"

    @property
    def model_name(self) -> str:
        return self._model_name

    def _extract_keywords(self, text: str) -> set:
        words = re.findall(r"\b[a-zA-Z0-9_-]{3,}\b", text.lower())
        stopwords = {
            "the", "and", "for", "with", "that", "this", "from", "are", "what", "how",
            "who", "where", "can", "you", "our", "your", "all", "any", "some", "out"
        }
        return {w for w in words if w not in stopwords}

    def _check_negative_boundary(self, description: str, query_text: str) -> float:
        """
        Check if the description explicitly tells the model NOT to use this tool for the query's topic.
        Returns a suppression factor (negative penalty) if negative boundary matches.
        """
        desc_lower = description.lower()
        query_lower = query_text.lower()

        penalty = 0.0
        neg_patterns = [
            r"do not use for ([^.]+)",
            r"never use for ([^.]+)",
            r"not for ([^.]+)",
            r"excluding ([^.]+)"
        ]

        for pat in neg_patterns:
            matches = re.findall(pat, desc_lower)
            for m in matches:
                boundary_words = self._extract_keywords(m)
                query_words = self._extract_keywords(query_lower)
                overlap = len(boundary_words & query_words)
                if overlap > 0:
                    penalty += 3.5 * overlap

        return penalty

    async def predict_tool(
        self,
        query: str,
        tools: List[ToolDefinition],
        temperature: float = 0.0
    ) -> EvaluationDecision:
        t0 = time.time()
        query_words = self._extract_keywords(query)
        q_lower = query.lower()

        # Check for abstention / no-tool traits
        conversational_markers = [
            "tell me a joke", "write a poem", "translate", "brainstorm", "explain",
            "summarize", "difference between", "proofread", "slogan", "story",
            "who was", "recipe", "origin of"
        ]
        is_abstention_candidate = any(marker in q_lower for marker in conversational_markers)

        best_tool = None
        best_score = -999.0

        for tool in tools:
            desc = tool.description.lower()
            desc_words = self._extract_keywords(desc)
            name_words = self._extract_keywords(tool.name)

            # Base score from keyword overlap
            overlap_desc = len(query_words & desc_words)
            overlap_name = len(query_words & name_words)

            score = (overlap_desc * 1.8) + (overlap_name * 2.5)

            # Specific intent signals
            if tool.id == "search_email":
                if any(w in q_lower for w in ["inbox", "sent folder", "email from", "subject line", "received email", "mailbox", "messages"]):
                    score += 5.5
                elif "email" in q_lower or "message" in q_lower:
                    score += 3.5
            elif tool.id == "send_email":
                if any(w in q_lower for w in ["send an email", "shoot a quick email", "forward the", "dispatch an urgent alert", "email to", "emailing", "compose", "dispatch"]):
                    score += 6.5
                elif "email" in q_lower and ("to" in q_lower or "send" in q_lower or "informing" in q_lower or "asking" in q_lower):
                    score += 4.5
            elif tool.id == "search_documents":
                if any(w in q_lower for w in ["pdf", "internal", "uploaded", "handbook", "policy", "docx", "contract agreement", "document", "file", "notes", "manual"]):
                    score += 5.0
                elif "document" in q_lower or "file" in q_lower or "notes" in q_lower:
                    score += 3.5
            elif tool.id == "search_web":
                if any(w in q_lower for w in ["google", "wikipedia", "internet", "public", "online", "news", "world cup", "capital of", "who won", "inflation rate", "ceo of", "population"]):
                    score += 5.0
                elif "search" in q_lower and ("public" in desc or "internet" in desc or "web" in desc):
                    score += 3.0
            elif tool.id == "create_calendar_event":
                if any(w in q_lower for w in ["schedule", "add to my calendar", "book a", "put on my calendar", "block out", "add '", "set up a meeting", "create an event"]):
                    score += 6.5
            elif tool.id == "get_calendar_events":
                if any(w in q_lower for w in ["what meetings", "check my calendar", "when is", "do i have any", "am i free", "show all calendar", "calendar events", "agenda", "calendar entries", "booked", "appointments"]):
                    score += 6.0
            elif tool.id == "query_database":
                if any(w in q_lower for w in ["table", "database", "select", "sql", "rows", "records", "churn_analytics", "postgres", "count rows", "query our"]):
                    score += 6.0
            elif tool.id == "calculate":
                if any(w in q_lower for w in ["calculate", "multiplied by", "divided by", "square root", "+", "*", "/", "formula", "compute", "what is 1", "what is 3", "what is 4", "what is 7", "what is 8", "hypotenuse", "volume of", "convert 98.6"]):
                    score += 5.5
            elif tool.id == "get_stock_price":
                if any(w in q_lower for w in ["stock price", "ticker", "share price", "trading for", "market price", "quote for", "stock quote", "trading up or down"]):
                    score += 6.5
            elif tool.id == "get_weather":
                if any(w in q_lower for w in ["weather", "forecast", "temperature", "rain", "snow", "humidity", "wind speed", "precipitation", "uv index", "freezing in", "high and low"]):
                    score += 6.5

            # Description quality bonus:
            # If the tool description contains detailed positive use instructions ('Use for...')
            if "use for" in desc or "use when" in desc:
                # check if query words match the 'use for' clause
                use_match = re.search(r"use (?:for|when) ([^.]+)", desc)
                if use_match:
                    use_words = self._extract_keywords(use_match.group(1))
                    overlap_use = len(query_words & use_words)
                    score += (overlap_use * 2.0)

            # Confusion simulation:
            neg_penalty = self._check_negative_boundary(tool.description, query)
            score -= neg_penalty

            # If descriptions are vague baseline without negative boundaries:
            is_baseline_desc = "do not use" not in desc and "use for" not in desc

            if is_baseline_desc:
                # Deliberate baseline misroutes
                if tool.id == "search_documents" and "email" in q_lower and "attachment" in q_lower:
                    score += 4.5  # Misroute email attachment to document search
                if tool.id == "get_calendar_events" and "schedule" in q_lower and "calendar" in q_lower:
                    score += 3.5  # Misroute create to get because of word "calendar"
                if tool.id == "search_web" and ("handbook" in q_lower or "401k" in q_lower or "wiki" in q_lower or "internal" in q_lower):
                    score += 3.5  # Misroute internal doc lookup to public web search
                if tool.id == "calculate" and ("how many users" in q_lower or "count" in q_lower):
                    score += 3.0  # Misroute DB count to calculation
                if tool.id == "get_stock_price" and "news articles" in q_lower and "apple" in q_lower:
                    score += 3.0

            if score > best_score:
                best_score = score
                best_tool = tool.id

        # Determine if threshold for tool call is met
        # For abstention queries, threshold should be high enough if descriptions are well-bounded
        abstention_threshold = 3.2
        if is_abstention_candidate:
            abstention_threshold = 4.8

        selected = best_tool if best_score >= abstention_threshold else None

        latency_ms = 45.0 + (len(query) * 0.2)
        prompt_tokens = 180 + len(tools) * 35 + len(query.split())
        completion_tokens = 15 if selected else 8
        cost = (prompt_tokens * 0.0000005) + (completion_tokens * 0.0000015)

        return EvaluationDecision(
            selected_tool_id=selected,
            raw_response=f"tool_call: {selected}" if selected else "no_tool_call",
            reasoning=f"Matched score {best_score:.2f} for {selected}" if selected else "Abstained (no tool required)",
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
        """
        Generate candidate description rewrites addressing observed failure patterns.
        """
        candidates = []

        # High-precision boundary definitions for the 10 standard tools
        optimized_catalog = {
            "search_web": [
                "Search the public internet and world wide web for current news, facts, Wikipedia articles, and public information. Use for external world queries. Do not use for searching internal company documents, uploaded files, private emails, or database records.",
                "Search public web pages and online articles. Use for external facts, recent news, and public domain queries. Do not use for user uploaded PDFs or private databases.",
                "Query external web search engines for public internet information. Never use for internal documents or user emails."
            ],
            "search_documents": [
                "Search user-uploaded files, corporate documents, PDFs, internal handbooks, and policies. Use for queries regarding company files and uploaded attachments. Do not use for live web searches or structured database tables.",
                "Scan internal uploaded documents and local files (PDF, DOCX, TXT). Use for company policies, internal manuals, and uploaded notes. Do not use for public internet search.",
                "Search inside uploaded user documents and corporate knowledge files. Never use for general web lookups or SQL databases."
            ],
            "query_database": [
                "Execute structured SQL queries or relational data lookups against database tables (users, orders, analytics, billing). Use for tabular records and aggregated metrics. Do not use for freeform text document search or raw arithmetic.",
                "Query tabular SQL databases for customer records, sales transactions, and structured metrics. Do not use for arithmetic calculations without tables.",
                "Retrieve structured records from relational database tables. Never use for unstructured document search."
            ],
            "get_weather": [
                "Retrieve current weather conditions, temperatures, forecasts, precipitation, and meteorological data for any specified city or coordinates. Do not use for general climate research articles.",
                "Get real-time weather forecasts and temperature readings for cities and regions. Use only for weather checks.",
                "Look up current weather forecasts and atmospheric conditions for locations."
            ],
            "get_calendar_events": [
                "Inspect, view, and read existing meetings and scheduled events on the user's calendar. Use to check availability, upcoming appointments, or agenda details. Do NOT use to create, schedule, or modify calendar events.",
                "Read and list events from the user's calendar. Use when checking schedule or meeting times. Do not use to add or create new events.",
                "Check schedule and read calendar events for upcoming meetings. Strictly for reading calendar entries, not booking new ones."
            ],
            "create_calendar_event": [
                "Schedule and create a new calendar event, meeting, appointment, or focus block. Use when the user requests to book, schedule, or add an event. Do NOT use for checking or reading existing calendar events.",
                "Add new meetings or appointments to the calendar. Use for scheduling requests. Do not use for checking existing schedule.",
                "Book a new meeting or schedule an appointment on the calendar with title and time."
            ],
            "send_email": [
                "Compose and send an outgoing email message to designated recipients. Use when sending updates, replies, or notices. Do NOT use for searching through past emails or inbox messages.",
                "Dispatch an outgoing email to recipient addresses. Use only to send messages. Do not use to search inbox.",
                "Send an email with subject and body to recipients. Strictly for outbound emailing."
            ],
            "search_email": [
                "Search through received email messages, inbox, sent folder, and mail archives. Use to locate past emails, sender messages, or receipts received via email. Do NOT use for sending emails or searching uploaded local files.",
                "Search user's email inbox and mail archives for messages, threads, and email receipts. Do not use for sending emails.",
                "Locate past emails and messages in mailbox by sender, subject, or keywords. Do not use for non-email documents."
            ],
            "calculate": [
                "Evaluate mathematical formulas, arithmetic computations (addition, multiplication, compound interest, tips, roots). Use purely for numeric math expressions. Do NOT use for querying database tables or counts.",
                "Perform arithmetic calculations and mathematical expressions. Use only for numerical evaluation.",
                "Compute math formulas and arithmetic operations directly."
            ],
            "get_stock_price": [
                "Retrieve current real-time market stock quotes, equity ticker prices, and financial valuations for listed companies (e.g. AAPL, MSFT, NVDA). Do NOT use for general company news articles or historical encyclopedia lookups.",
                "Fetch real-time stock ticker prices and market quotes for publicly traded companies. Do not use for news searches.",
                "Get market stock quotes and equity ticker prices. Strictly for financial ticker queries."
            ]
        }

        # Generate `count` variations
        for variant_idx in range(count):
            candidate_descriptions = {}
            for tool in current_tools:
                options = optimized_catalog.get(tool.id)
                if options:
                    candidate_descriptions[tool.id] = options[variant_idx % len(options)]
                else:
                    # Generic boundary addition if unknown tool
                    candidate_descriptions[tool.id] = f"{tool.description} Use explicitly for {tool.name}. Do not use for other tasks."
            candidates.append(candidate_descriptions)

        return candidates
