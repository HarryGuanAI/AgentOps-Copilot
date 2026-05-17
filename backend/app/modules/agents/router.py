from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.agents import service
from app.modules.agents.schemas import (
    AgentHealthResponse,
    AgentListResponse,
    AgentResponse,
    AgentVersionListResponse,
)

router = APIRouter(tags=["agents"])


@router.get("/agents", response_model=AgentListResponse)
def list_agents(
    page: int = 1,
    page_size: int = 20,
    include_demo: bool = True,
    db: Session = Depends(get_db),
) -> AgentListResponse:
    items, total = service.list_agents(db, page=page, page_size=page_size, include_demo=include_demo)
    return AgentListResponse(
        items=[service.agent_response(db, item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/agents/{agent_id}", response_model=AgentResponse)
def get_agent(agent_id: str, db: Session = Depends(get_db)) -> AgentResponse:
    agent = service.get_agent(db, agent_id)
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent 不存在")
    return service.agent_response(db, agent)


@router.get("/agents/{agent_id}/versions", response_model=AgentVersionListResponse)
def list_agent_versions(
    agent_id: str,
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
) -> AgentVersionListResponse:
    if service.get_agent(db, agent_id) is None:
        raise HTTPException(status_code=404, detail="Agent 不存在")
    items, total = service.list_agent_versions(db, agent_id, page=page, page_size=page_size)
    return AgentVersionListResponse(
        items=[service.version_response(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/agents/{agent_id}/health", response_model=AgentHealthResponse)
def get_agent_health(agent_id: str, db: Session = Depends(get_db)) -> AgentHealthResponse:
    if service.get_agent(db, agent_id) is None:
        raise HTTPException(status_code=404, detail="Agent 不存在")
    return service.agent_health_response(db, agent_id)
