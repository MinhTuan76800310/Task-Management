from __future__ import annotations


class NullWebSearch:
    """WebSearch adapter used when no web search provider is configured.

    Returns an empty result list so callers (e.g. EstimateService) fall back
    to LLM-only estimation without raising.
    """

    def search(self, query: str) -> list[dict]:
        return []