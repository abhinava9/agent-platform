from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class AgentCreate(BaseModel):
    name: str
    role: str
    description: Optional[str] = None
    system_prompt: str
    model: str = "gpt-4o-mini"
    provider: str = "openai"
    tools: list[str] = []
    channel: Optional[str] = None
    channel_config: dict = {}
    memory_enabled: bool = True
    memory_window: int = 20
    schedule: Optional[str] = None
    max_tokens_per_run: int = 4000
    max_runs_per_hour: int = 60
    guardrails: dict = {}
    personality: dict = {}

class AgentUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    description: Optional[str] = None
    system_prompt: Optional[str] = None
    model: Optional[str] = None
    provider: Optional[str] = None
    tools: Optional[list[str]] = None
    channel: Optional[str] = None
    channel_config: Optional[dict] = None
    memory_enabled: Optional[bool] = None
    memory_window: Optional[int] = None
    schedule: Optional[str] = None
    max_tokens_per_run: Optional[int] = None
    max_runs_per_hour: Optional[int] = None
    guardrails: Optional[dict] = None
    personality: Optional[dict] = None
    status: Optional[str] = None

class AgentResponse(BaseModel):
    id: str
    name: str
    role: str
    description: Optional[str]
    system_prompt: str
    model: str
    provider: str
    tools: list[str]
    channel: Optional[str]
    channel_config: dict
    memory_enabled: bool
    memory_window: int
    schedule: Optional[str]
    max_tokens_per_run: int
    max_runs_per_hour: int
    guardrails: dict
    personality: dict
    status: str
    created_at: datetime
    updated_at: datetime
    class Config:
        from_attributes = True

class WorkflowCreate(BaseModel):
    name: str
    description: Optional[str] = None
    template: Optional[str] = None
    graph: dict = Field(default_factory=lambda: {"nodes": [], "edges": []})
    max_iterations: int = 10
    timeout_seconds: int = 300

class WorkflowUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    graph: Optional[dict] = None
    max_iterations: Optional[int] = None
    timeout_seconds: Optional[int] = None
    status: Optional[str] = None

class WorkflowResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    template: Optional[str]
    graph: dict
    max_iterations: int
    timeout_seconds: int
    is_template: bool
    status: str
    created_at: datetime
    updated_at: datetime
    class Config:
        from_attributes = True

class RunAgentRequest(BaseModel):
    input: str
    context: dict = {}

class RunWorkflowRequest(BaseModel):
    input: str
    input_data: dict = {}

class AgentRunResponse(BaseModel):
    id: str
    agent_id: str
    status: str
    trigger: str
    input_data: dict
    output_data: Optional[dict]
    error: Optional[str]
    tokens_used: int
    cost_usd: float
    started_at: datetime
    completed_at: Optional[datetime]
    class Config:
        from_attributes = True

class WorkflowRunResponse(BaseModel):
    id: str
    workflow_id: str
    status: str
    input_data: dict
    output_data: Optional[dict]
    error: Optional[str]
    tokens_used: int
    cost_usd: float
    started_at: datetime
    completed_at: Optional[datetime]
    class Config:
        from_attributes = True

class MessageResponse(BaseModel):
    id: str
    agent_id: str
    run_id: Optional[str]
    role: str
    content: str
    from_agent_id: Optional[str]
    to_agent_id: Optional[str]
    channel: Optional[str]
    tokens: int
    created_at: datetime
    class Config:
        from_attributes = True

class PlatformStats(BaseModel):
    total_agents: int
    active_agents: int
    total_workflows: int
    total_runs_today: int
    total_tokens_today: int
    total_cost_today: float
    messages_today: int