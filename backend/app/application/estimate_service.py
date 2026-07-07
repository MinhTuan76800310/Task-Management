from __future__ import annotations

import re
from dataclasses import dataclass

from app.domain.ports import ExperienceStore, LanguageModel, WebSearch

_ESTIMATE_RE = re.compile(r"ESTIMATE_HOURS:\s*([\d.]+)")
_CONFIDENCE_RE = re.compile(r"CONFIDENCE:\s*([\d.]+)")
_REASONING_RE = re.compile(r"REASONING:\s*(.+)", re.DOTALL)

CONFIDENCE_THRESHOLD_FOR_WEB_SEARCH = 0.6


@dataclass(frozen=True)
class EstimateResult:
    hours: float
    confidence: float
    reasoning: str


class EstimateService:
    def __init__(
        self,
        llm: LanguageModel,
        experience_store: ExperienceStore,
        web_search: WebSearch,
    ) -> None:
        self._llm = llm
        self._experience_store = experience_store
        self._web_search = web_search

    def estimate(
        self,
        title: str,
        description: str,
        project: str,
        historical_avg_hours: float,
    ) -> EstimateResult:
        similar = self._experience_store.query_similar_tasks(title, description)
        web_refs: list[dict] = []
        if not similar or historical_avg_hours <= 0:
            web_refs = self._web_search.search(f"{title} effort estimate hours")

        system_prompt = (
            "You are an effort estimation assistant. Respond in exactly this format:\n"
            "ESTIMATE_HOURS: <number>\nCONFIDENCE: <0.0-1.0>\nREASONING: <one sentence>"
        )
        user_prompt = (
            f"Task: {title}\nDescription: {description}\nProject: {project}\n"
            f"Historical average hours for this project: {historical_avg_hours}\n"
            f"Similar tasks found: {similar}\n"
            f"Web references: {web_refs}"
        )
        response = self._llm.complete(system_prompt, user_prompt)
        return self._parse(response)

    @staticmethod
    def _parse(response: str) -> EstimateResult:
        hours_match = _ESTIMATE_RE.search(response)
        confidence_match = _CONFIDENCE_RE.search(response)
        reasoning_match = _REASONING_RE.search(response)
        if not hours_match or not confidence_match:
            return EstimateResult(hours=0.0, confidence=0.0, reasoning="Could not parse LLM estimate response.")
        return EstimateResult(
            hours=float(hours_match.group(1)),
            confidence=float(confidence_match.group(1)),
            reasoning=reasoning_match.group(1).strip() if reasoning_match else "",
        )
