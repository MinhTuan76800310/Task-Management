from __future__ import annotations

import re
from dataclasses import dataclass

from app.application.estimate_service import EstimateService
from app.domain.entities import RiskFlag, Task
from app.domain.enums import Priority, TaskStatus
from app.domain.ports import LanguageModel, Notifier, TaskRepository, TaskTracker
from app.domain.policies import is_estimate_outlier


@dataclass(frozen=True)
class AgentResult:
    task: Task
    estimate_reasoning: str
    risk_flags: list[RiskFlag]


_TITLE_RE = re.compile(r"TITLE:\s*(.+)")
_PROJECT_RE = re.compile(r"PROJECT:\s*(.+)")
_PRIORITY_RE = re.compile(r"PRIORITY:\s*(.+)")
_DESCRIPTION_RE = re.compile(r"DESCRIPTION:\s*(.+)")


class AgentService:
    def __init__(
        self,
        llm: LanguageModel,
        estimate_service: EstimateService,
        repository: TaskRepository,
        tracker: TaskTracker,
        notifier: Notifier,
    ) -> None:
        self._llm = llm
        self._estimate_service = estimate_service
        self._repository = repository
        self._tracker = tracker
        self._notifier = notifier

    def run_agent(self, user_prompt: str) -> AgentResult:
        plan = self._plan(user_prompt)
        historical_avg = self._repository.historical_avg_hours(plan.project)
        estimate = self._estimate_service.estimate(
            title=plan.title, description=plan.description,
            project=plan.project, historical_avg_hours=historical_avg,
        )
        risk_flags: list[RiskFlag] = []
        if is_estimate_outlier(estimate.hours, historical_avg):
            risk_flags.append(RiskFlag(
                kind="estimate_outlier", severity="high",
                task_id=None,
                message=f"Estimated {estimate.hours}h vs project average {historical_avg}h.",
            ))
        task = self._build_task(plan, estimate.hours)
        created = self._tracker.create(task)
        self._repository.upsert(created)
        if risk_flags:
            self._notifier.send(f"Risk detected for '{created.title}': " + "; ".join(rf.message for rf in risk_flags))
        return AgentResult(task=created, estimate_reasoning=estimate.reasoning, risk_flags=risk_flags)

    def _plan(self, prompt: str):
        system = (
            "Parse the user's task description into structured fields. "
            "Respond in exactly this format:\n"
            "TITLE: <one line>\nPROJECT: <lowercase label>\nPRIORITY: <low|medium|high|urgent>\nDESCRIPTION: <one paragraph>"
        )
        response = self._llm.complete(system, prompt)
        return self._parse_plan(response)

    @staticmethod
    def _parse_plan(response: str):
        title_match = _TITLE_RE.search(response)
        project_match = _PROJECT_RE.search(response)
        priority_match = _PRIORITY_RE.search(response)
        description_match = _DESCRIPTION_RE.search(response)
        if not title_match or not project_match or not priority_match:
            raise ValueError(f"Could not parse agent plan from LLM response: {response!r}")
        priority_value = priority_match.group(1).strip().lower()
        try:
            priority = Priority(priority_value)
        except ValueError:
            priority = Priority.MEDIUM
        from dataclasses import dataclass as _dc
        @_dc(frozen=True)
        class _Plan:
            title: str
            project: str
            priority: Priority
            description: str
        return _Plan(
            title=title_match.group(1).strip(),
            project=project_match.group(1).strip().lower(),
            priority=priority,
            description=description_match.group(1).strip() if description_match else "",
        )

    @staticmethod
    def _build_task(plan, estimate_hours: float) -> Task:
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        return Task(
            id="temp",
            title=plan.title,
            description=plan.description,
            status=TaskStatus.BACKLOG,
            project=plan.project,
            priority=plan.priority,
            estimate_hours=estimate_hours,
            created_at=now,
            updated_at=now,
        )
