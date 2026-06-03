import asyncio, json
from datetime import datetime, timedelta
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.db.database import get_db
from app.db.redis_client import get_redis, global_log_channel
from app.models.agent import Agent
from app.models.workflow import Workflow, WorkflowRun
from app.models.run import AgentRun, AgentMessage
from app.core.schemas import PlatformStats

router = APIRouter(tags=["monitoring"])

@router.get("/stats", response_model=PlatformStats)
async def get_stats(db: AsyncSession = Depends(get_db)):
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    total_agents = (await db.execute(select(func.count(Agent.id)))).scalar()
    active_agents = (await db.execute(select(func.count(Agent.id)).where(Agent.status == "running"))).scalar()
    total_workflows = (await db.execute(select(func.count(Workflow.id)))).scalar()
    runs_today = (await db.execute(select(func.count(AgentRun.id)).where(AgentRun.started_at >= today))).scalar()
    tokens_today = (await db.execute(select(func.sum(AgentRun.tokens_used)).where(AgentRun.started_at >= today))).scalar()
    cost_today = (await db.execute(select(func.sum(AgentRun.cost_usd)).where(AgentRun.started_at >= today))).scalar()
    msgs_today = (await db.execute(select(func.count(AgentMessage.id)).where(AgentMessage.created_at >= today))).scalar()
    return PlatformStats(
        total_agents=total_agents or 0,
        active_agents=active_agents or 0,
        total_workflows=total_workflows or 0,
        total_runs_today=runs_today or 0,
        total_tokens_today=tokens_today or 0,
        total_cost_today=round(cost_today or 0.0, 6),
        messages_today=msgs_today or 0,
    )

@router.websocket("/ws/logs")
async def websocket_logs(ws: WebSocket):
    await ws.accept()
    r = await get_redis()
    pubsub = r.pubsub()
    await pubsub.subscribe(global_log_channel())
    try:
        async for message in pubsub.listen():
            if message["type"] == "message":
                await ws.send_text(message["data"])
    except WebSocketDisconnect:
        pass
    finally:
        await pubsub.unsubscribe(global_log_channel())
        await pubsub.close()