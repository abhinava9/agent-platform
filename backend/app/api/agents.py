import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.database import get_db
from app.models.agent import Agent
from app.models.run import AgentRun, AgentMessage, MessageRole
from app.core.schemas import AgentCreate, AgentUpdate, AgentResponse, RunAgentRequest, AgentRunResponse, MessageResponse
from app.runtime.agent_runner import run_agent

router = APIRouter(prefix="/agents", tags=["agents"])

@router.get("", response_model=list[AgentResponse])
async def list_agents(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Agent).order_by(Agent.created_at.desc()))
    return result.scalars().all()

@router.post("", response_model=AgentResponse, status_code=201)
async def create_agent(data: AgentCreate, db: AsyncSession = Depends(get_db)):
    agent = Agent(**data.model_dump())
    db.add(agent)
    await db.flush()
    return agent

@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(agent_id: str, db: AsyncSession = Depends(get_db)):
    agent = await db.get(Agent, agent_id)
    if not agent:
        raise HTTPException(404, "Agent not found")
    return agent

@router.put("/{agent_id}", response_model=AgentResponse)
async def update_agent(agent_id: str, data: AgentUpdate, db: AsyncSession = Depends(get_db)):
    agent = await db.get(Agent, agent_id)
    if not agent:
        raise HTTPException(404, "Agent not found")
    for k, v in data.model_dump(exclude_none=True).items():
        setattr(agent, k, v)
    agent.updated_at = datetime.utcnow()
    return agent

@router.delete("/{agent_id}", status_code=204)
async def delete_agent(agent_id: str, db: AsyncSession = Depends(get_db)):
    agent = await db.get(Agent, agent_id)
    if not agent:
        raise HTTPException(404, "Agent not found")
    await db.delete(agent)

@router.post("/{agent_id}/run", response_model=AgentRunResponse)
async def run_agent_endpoint(agent_id: str, req: RunAgentRequest, db: AsyncSession = Depends(get_db)):
    agent = await db.get(Agent, agent_id)
    if not agent:
        raise HTTPException(404, "Agent not found")

    run_id = str(uuid.uuid4())
    agent_run = AgentRun(
        id=run_id, agent_id=agent_id, trigger="manual",
        input_data={"input": req.input, **req.context},
    )
    db.add(agent_run)

    user_msg = AgentMessage(agent_id=agent_id, run_id=run_id, role=MessageRole.user, content=req.input)
    db.add(user_msg)
    await db.flush()

    memory = []
    if agent.memory_enabled:
        result = await db.execute(
            select(AgentMessage).where(AgentMessage.agent_id == agent_id)
            .order_by(AgentMessage.created_at.desc()).limit(agent.memory_window * 2)
        )
        msgs = list(reversed(result.scalars().all()))
        memory = [{"role": m.role, "content": m.content} for m in msgs]

    try:
        result = await run_agent(
            agent_id=agent_id, run_id=run_id,
            system_prompt=agent.system_prompt, user_input=req.input,
            provider=agent.provider, model=agent.model,
            tools=agent.tools or [], max_tokens=agent.max_tokens_per_run,
            max_iterations=10, memory_messages=memory,
        )
        agent_run.status = "completed"
        agent_run.output_data = {"output": result["output"]}
        agent_run.tokens_used = result["tokens_used"]
        agent_run.cost_usd = result["cost_usd"]
        agent_run.completed_at = datetime.utcnow()

        ai_msg = AgentMessage(
            agent_id=agent_id, run_id=run_id, role=MessageRole.assistant,
            content=result["output"], tokens=result["tokens_used"],
        )
        db.add(ai_msg)
    except Exception as e:
        agent_run.status = "error"
        agent_run.error = str(e)
        agent_run.completed_at = datetime.utcnow()

    return agent_run

@router.get("/{agent_id}/messages", response_model=list[MessageResponse])
async def get_messages(agent_id: str, limit: int = 50, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(AgentMessage).where(AgentMessage.agent_id == agent_id)
        .order_by(AgentMessage.created_at.desc()).limit(limit)
    )
    return list(reversed(result.scalars().all()))

@router.get("/{agent_id}/runs", response_model=list[AgentRunResponse])
async def get_runs(agent_id: str, limit: int = 20, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(AgentRun).where(AgentRun.agent_id == agent_id)
        .order_by(AgentRun.started_at.desc()).limit(limit)
    )
    return result.scalars().all()