from __future__ import annotations

from app.application.estimate_service import EstimateService


class FakeLLM:
    def __init__(self, response: str) -> None:
        self._response = response

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        return self._response


class FakeExperienceStore:
    def __init__(self, results: list[dict]) -> None:
        self._results = results

    def query_similar_tasks(self, title: str, description: str) -> list[dict]:
        return self._results


class FakeWebSearch:
    def search(self, query: str) -> list[dict]:
        return [{"url": "https://example.com", "content": "similar effort ~6h"}]


def test_estimate_uses_llm_response_with_high_confidence_when_history_exists() -> None:
    llm = FakeLLM("ESTIMATE_HOURS: 6.5\nCONFIDENCE: 0.8\nREASONING: Similar to past OTA rollback tasks.")
    experience = FakeExperienceStore([{"title": "OTA rollback v1", "actual_hours": 7.0}])
    search = FakeWebSearch()
    service = EstimateService(llm=llm, experience_store=experience, web_search=search)

    result = service.estimate(
        title="OTA rollback module",
        description="Implement rollback for OTA updates",
        project="ota",
        historical_avg_hours=7.0,
    )

    assert result.hours == 6.5
    assert result.confidence == 0.8
    assert "OTA rollback" in result.reasoning


def test_estimate_falls_back_to_web_search_when_no_history() -> None:
    llm = FakeLLM("ESTIMATE_HOURS: 5.0\nCONFIDENCE: 0.4\nREASONING: Based on web reference.")
    experience = FakeExperienceStore([])
    search = FakeWebSearch()
    service = EstimateService(llm=llm, experience_store=experience, web_search=search)

    result = service.estimate(
        title="New feature",
        description="A brand new feature",
        project="newproj",
        historical_avg_hours=0.0,
    )

    assert result.hours == 5.0
    assert result.confidence == 0.4


def test_estimate_handles_malformed_llm_response() -> None:
    llm = FakeLLM("not a valid format")
    experience = FakeExperienceStore([])
    search = FakeWebSearch()
    service = EstimateService(llm=llm, experience_store=experience, web_search=search)

    result = service.estimate(
        title="Task",
        description="Desc",
        project="p",
        historical_avg_hours=0.0,
    )

    assert result.hours == 0.0
    assert result.confidence == 0.0
