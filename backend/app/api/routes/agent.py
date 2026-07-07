from __future__ import annotations

from fastapi import APIRouter, Request
from pydantic import BaseModel

router = APIRouter(prefix="/api/agent", tags=["agent"])


class AgentRequest(BaseModel):
    prompt: str


@router.post("")
def post_agent(request: Request, body: AgentRequest) -> dict:
    container = request.app.state.container
    result = container.agent_service.run_agent(body.prompt)
    return {
        "task": result.task.model_dump(mode="json"),
        "estimate_reasoning": result.estimate_reasoning,
        "risk_flags": [rf.model_dump() for rf in result.risk_flags],
    }