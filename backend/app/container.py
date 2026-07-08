from __future__ import annotations

from dataclasses import dataclass

from app.application.agent_service import AgentService
from app.application.digest_service import DigestService
from app.application.estimate_service import EstimateService
from app.application.monitor_service import MonitorService
from app.application.notification_service import NotificationService
from app.application.task_service import TaskService
from app.infrastructure.db.repository import LocalTaskRepository
from app.infrastructure.github.tracker import GitHubTaskTracker
from app.infrastructure.graphrag.null_store import NullExperienceStore
from app.infrastructure.llm.openai_compatible import OpenAICompatibleLanguageModel
from app.infrastructure.websearch.null_websearch import NullWebSearch
from app.infrastructure.websearch.tavily import TavilyWebSearch
from app.infrastructure.zalo.notifier import ZaloNotifier
from app.settings import Settings


@dataclass
class Container:
    settings: Settings
    repository: LocalTaskRepository
    tracker: GitHubTaskTracker
    notifier: ZaloNotifier
    llm: OpenAICompatibleLanguageModel
    experience_store: NullExperienceStore
    web_search: TavilyWebSearch | NullWebSearch
    estimate_service: EstimateService
    agent_service: AgentService
    task_service: TaskService
    monitor_service: MonitorService
    notification_service: NotificationService
    digest_service: DigestService


def build_container(settings: Settings, *, project_node_id: str = "") -> Container:
    repository = LocalTaskRepository(settings.db_path)
    tracker = GitHubTaskTracker(settings, project_node_id=project_node_id)
    notifier = ZaloNotifier(settings, default_user_id=settings.zalo_default_user_id)
    llm = OpenAICompatibleLanguageModel(settings)
    experience_store = NullExperienceStore()
    if settings.tavily_api_key:
        web_search: TavilyWebSearch | NullWebSearch = TavilyWebSearch(api_key=settings.tavily_api_key)
    else:
        web_search = NullWebSearch()
    estimate_service = EstimateService(llm=llm, experience_store=experience_store, web_search=web_search)
    agent_service = AgentService(
        llm=llm, estimate_service=estimate_service, repository=repository, tracker=tracker, notifier=notifier,
    )
    task_service = TaskService(repository=repository, tracker=tracker, notifier=notifier)
    monitor_service = MonitorService(repository=repository, notifier=notifier, settings=settings)
    notification_service = NotificationService(llm=llm, notifier=notifier)
    digest_service = DigestService(llm=llm, notifier=notifier, repository=repository)
    return Container(
        settings=settings, repository=repository, tracker=tracker, notifier=notifier,
        llm=llm, experience_store=experience_store, web_search=web_search,
        estimate_service=estimate_service, agent_service=agent_service, task_service=task_service,
        monitor_service=monitor_service, notification_service=notification_service, digest_service=digest_service,
    )
