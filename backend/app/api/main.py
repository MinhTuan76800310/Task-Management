from __future__ import annotations

from fastapi import FastAPI

from app.api.routes import agent as agent_routes
from app.api.routes import dashboard as dashboard_routes
from app.api.routes import notifications as notifications_routes
from app.api.routes import tasks as tasks_routes
from app.container import Container
from app.scheduler import start_scheduler


def create_app(container: Container, *, start_scheduled_jobs: bool = False) -> FastAPI:
    app = FastAPI(title="Personal Task Management")
    app.state.container = container
    app.include_router(agent_routes.router)
    app.include_router(tasks_routes.router)
    app.include_router(dashboard_routes.router)
    app.include_router(notifications_routes.router)

    if start_scheduled_jobs and container.settings.enable_scheduler:
        scheduler = start_scheduler(container)
        app.state.scheduler = scheduler

        @app.on_event("shutdown")
        def _shutdown_scheduler() -> None:
            scheduler.shutdown(wait=False)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
