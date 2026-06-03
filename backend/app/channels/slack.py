from slack_sdk.web.async_client import AsyncWebClient
from slack_sdk.socket_mode.aiohttp import SocketModeClient
from slack_sdk.socket_mode.request import SocketModeRequest
from slack_sdk.socket_mode.response import SocketModeResponse
from app.config import settings
from app.db.database import AsyncSessionLocal
from app.models.agent import Agent
from app.models.run import AgentMessage, AgentRun, MessageRole
from app.runtime.agent_runner import run_agent
from sqlalchemy import select
import uuid
from datetime import datetime

_socket_client = None

async def handle_slack_event(client: SocketModeClient, req: SocketModeRequest):
    if req.type == "events_api":
        await client.send_socket_mode_response(SocketModeResponse(envelope_id=req.envelope_id))
        event = req.payload.get("event", {})
        if event.get("type") == "message" and not event.get("bot_id"):
            text = event.get("text", "")
            channel_id = event.get("channel", "")

            async with AsyncSessionLocal() as db:
                result = await db.execute(select(Agent).where(Agent.channel == "slack"))
                agent = result.scalars().first()
                if not agent:
                    return

                run_id = str(uuid.uuid4())
                run = AgentRun(id=run_id, agent_id=agent.id, trigger="channel",
                               input_data={"input": text, "channel": "slack", "channel_id": channel_id})
                db.add(run)
                msg = AgentMessage(agent_id=agent.id, run_id=run_id, role=MessageRole.user,
                                   content=text, channel="slack", channel_user_id=channel_id)
                db.add(msg)
                await db.flush()

                try:
                    result_data = await run_agent(
                        agent_id=agent.id, run_id=run_id, system_prompt=agent.system_prompt,
                        user_input=text, provider=agent.provider, model=agent.model,
                        tools=agent.tools or [], max_tokens=agent.max_tokens_per_run, max_iterations=5,
                    )
                    output = result_data["output"]
                    run.status = "completed"
                    run.output_data = {"output": output}
                    run.completed_at = datetime.utcnow()
                    ai_msg = AgentMessage(agent_id=agent.id, run_id=run_id, role=MessageRole.assistant,
                                         content=output, channel="slack")
                    db.add(ai_msg)
                    await db.commit()

                    web = AsyncWebClient(token=settings.slack_bot_token)
                    await web.chat_postMessage(channel=channel_id, text=output)
                except Exception as e:
                    await db.rollback()

async def start_slack():
    global _socket_client
    if not settings.slack_bot_token or not settings.slack_app_token:
        return
    _socket_client = SocketModeClient(app_token=settings.slack_app_token,
                                      web_client=AsyncWebClient(token=settings.slack_bot_token))
    _socket_client.socket_mode_request_listeners.append(handle_slack_event)
    await _socket_client.connect()

async def stop_slack():
    global _socket_client
    if _socket_client:
        await _socket_client.close()