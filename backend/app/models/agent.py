import uuid, enum
from datetime import datetime
from sqlalchemy import String, Text, JSON, DateTime, Boolean, Enum as SAEnum, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.database import Base

class AgentStatus(str, enum.Enum):
    idle = "idle"
    running = "running"
    error = "error"
    disabled = "disabled"

class Agent(Base):
    __tablename__ = "agents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    system_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    model: Mapped[str] = mapped_column(String(100), default="gpt-4o-mini")
    provider: Mapped[str] = mapped_column(String(50), default="openai")
    tools: Mapped[list] = mapped_column(JSON, default=list)
    channel: Mapped[str | None] = mapped_column(String(50))
    channel_config: Mapped[dict] = mapped_column(JSON, default=dict)
    memory_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    memory_window: Mapped[int] = mapped_column(Integer, default=20)
    schedule: Mapped[str | None] = mapped_column(String(100))
    max_tokens_per_run: Mapped[int] = mapped_column(Integer, default=4000)
    max_runs_per_hour: Mapped[int] = mapped_column(Integer, default=60)
    guardrails: Mapped[dict] = mapped_column(JSON, default=dict)
    personality: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(SAEnum(AgentStatus), default=AgentStatus.idle)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    messages: Mapped[list] = relationship("AgentMessage", back_populates="agent", cascade="all, delete-orphan")
    runs: Mapped[list] = relationship("AgentRun", back_populates="agent", cascade="all, delete-orphan")