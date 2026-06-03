# Agent Platform

AI Agent Orchestration Platform — create, configure, and connect agents into collaborative workflows. Agents run on LangGraph, communicate asynchronously via Redis, and are reachable through Telegram or Slack.

## Architecture
┌─────────────────────────────────────────────────────┐
│                    Frontend (Next.js)                │
│   Dashboard · Agents · Workflow Builder · Monitor   │
└────────────────────┬────────────────────────────────┘
│ HTTP + WebSocket
┌────────────────────▼────────────────────────────────┐
│                  Backend (FastAPI)                   │
│   /agents  /workflows  /stats  /ws/logs             │
│                                                      │
│   ┌──────────────┐    ┌─────────────────────────┐  │
│   │ LangGraph    │    │ Channel Adapters        │  │
│   │ Agent Runner │    │ Telegram · Slack        │  │
│   └──────┬───────┘    └─────────────────────────┘  │
└──────────┼──────────────────────────────────────────┘
│
┌─────▼──────┐    ┌───────────────┐
│ PostgreSQL  │    │ Redis Pub/Sub │
│  (persist)  │    │  (streaming)  │
└─────────────┘    └───────────────┘

## Stack decisions

**Python + FastAPI**: async-first, Pydantic validation throughout, built-in WebSocket support, minimal overhead.

**LangGraph over CrewAI/AutoGen**: typed state per node, deterministic conditional branching for workflow edges, streaming events at each step, works with any LangChain-compatible LLM. CrewAI abstracts away too much for a configurable platform; AutoGen has a heavier setup. LangGraph gives full control.

**PostgreSQL**: JSON columns for graph/tools/config (always read/written whole), relational joins for runs and messages.

**Redis Pub/Sub**: decouples the agent runtime from WebSocket clients. Any number of frontend tabs get live events without polling.

**React Flow**: only mature library for interactive node/edge graphs in React with drag-and-drop, custom node types, and edge labels.

## Setup

```bash
git clone <repo>
cd agent-platform
cp .env.example .env
# edit .env — add OPENAI_API_KEY at minimum
# for Telegram: add TELEGRAM_BOT_TOKEN
# for Slack: add SLACK_BOT_TOKEN + SLACK_APP_TOKEN
docker compose up --build
```

Open `http://localhost:3000`.

## Adding a new tool

1. Add a `@tool` function to `backend/app/runtime/tools.py`
2. Add it to `TOOL_REGISTRY` and `TOOL_DESCRIPTIONS`
3. It becomes available in the agent form tool selector immediately

## Adding a new messaging channel

1. Create `backend/app/channels/yourplatform.py` with `start_yourplatform()` and `stop_yourplatform()` functions
2. In `start_yourplatform`, subscribe to incoming messages, query the DB for an agent with `channel == "yourplatform"`, call `run_agent()`, reply
3. Register both functions in `backend/app/channels/manager.py`

## Running tests

```bash
cd backend
pip install pytest pytest-asyncio aiosqlite httpx
pytest tests/ -v
```
