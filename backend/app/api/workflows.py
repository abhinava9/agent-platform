import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.database import get_db
from app.models.workflow import Workflow, WorkflowRun, WorkflowStatus
from app.models.agent import Agent
from app.core.schemas import WorkflowCreate, WorkflowUpdate, WorkflowResponse, RunWorkflowRequest, WorkflowRunResponse
from app.runtime.workflow_runner import run_workflow

router = APIRouter(prefix="/workflows", tags=["workflows"])

@router.get("", response_model=list[WorkflowResponse])
async def list_workflows(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Workflow).order_by(Workflow.created_at.desc()))
    return result.scalars().all()

@router.post("", response_model=WorkflowResponse, status_code=201)
async def create_workflow(data: WorkflowCreate, db: AsyncSession = Depends(get_db)):
    wf = Workflow(**data.model_dump())
    db.add(wf)
    await db.flush()
    return wf

@router.get("/{wf_id}", response_model=WorkflowResponse)
async def get_workflow(wf_id: str, db: AsyncSession = Depends(get_db)):
    wf = await db.get(Workflow, wf_id)
    if not wf:
        raise HTTPException(404, "Workflow not found")
    return wf

@router.put("/{wf_id}", response_model=WorkflowResponse)
async def update_workflow(wf_id: str, data: WorkflowUpdate, db: AsyncSession = Depends(get_db)):
    wf = await db.get(Workflow, wf_id)
    if not wf:
        raise HTTPException(404, "Workflow not found")
    for k, v in data.model_dump(exclude_none=True).items():
        setattr(wf, k, v)
    wf.updated_at = datetime.utcnow()
    return wf

@router.delete("/{wf_id}", status_code=204)
async def delete_workflow(wf_id: str, db: AsyncSession = Depends(get_db)):
    wf = await db.get(Workflow, wf_id)
    if not wf:
        raise HTTPException(404, "Workflow not found")
    await db.delete(wf)

@router.post("/{wf_id}/run", response_model=WorkflowRunResponse)
async def run_workflow_endpoint(wf_id: str, req: RunWorkflowRequest, db: AsyncSession = Depends(get_db)):
    wf = await db.get(Workflow, wf_id)
    if not wf:
        raise HTTPException(404, "Workflow not found")

    agent_ids = [n.get("agent_id") for n in wf.graph.get("nodes", []) if n.get("agent_id")]
    agents_result = await db.execute(select(Agent).where(Agent.id.in_(agent_ids)))
    agents_map = {a.id: a for a in agents_result.scalars().all()}

    run_id = str(uuid.uuid4())
    wf_run = WorkflowRun(id=run_id, workflow_id=wf_id, input_data={"input": req.input, **req.input_data})
    db.add(wf_run)
    await db.flush()

    try:
        result = await run_workflow(
            workflow_id=wf_id, workflow_run_id=run_id,
            graph=wf.graph, input_text=req.input,
            agents_map=agents_map, max_iterations=wf.max_iterations,
            timeout_seconds=wf.timeout_seconds,
        )
        wf_run.status = WorkflowStatus.completed
        wf_run.output_data = {"output": result["output"], "node_results": result["node_results"]}
        wf_run.tokens_used = result["tokens_used"]
        wf_run.cost_usd = result["cost_usd"]
        wf_run.completed_at = datetime.utcnow()
    except Exception as e:
        wf_run.status = WorkflowStatus.failed
        wf_run.error = str(e)
        wf_run.completed_at = datetime.utcnow()

    return wf_run

@router.get("/{wf_id}/runs", response_model=list[WorkflowRunResponse])
async def get_workflow_runs(wf_id: str, limit: int = 20, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(WorkflowRun).where(WorkflowRun.workflow_id == wf_id)
        .order_by(WorkflowRun.started_at.desc()).limit(limit)
    )
    return result.scalars().all()