from __future__ import annotations

from app.infrastructure.graphrag.null_store import NullExperienceStore


def test_query_similar_tasks_returns_empty() -> None:
    store = NullExperienceStore()
    result = store.query_similar_tasks("title", "description")
    assert result == []
