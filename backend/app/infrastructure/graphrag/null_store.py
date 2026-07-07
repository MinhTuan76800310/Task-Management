from __future__ import annotations


class NullExperienceStore:
    def query_similar_tasks(self, title: str, description: str) -> list[dict]:
        return []
