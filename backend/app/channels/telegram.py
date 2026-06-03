from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes
from app.config import settings
from app.db.database import AsyncSessionLocal
from app.models.agent import Agent
from app.models.run import AgentMessage, AgentRun, MessageRole
from app.runtime.agent_runner import run_agent
from sqlalchemy import select
import uuid
from datetime import datetime

_app = None

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    chat_id = str(update.message.chat_id)

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Agent).where(Agent.channel == "telegram"))
        agent = result.scalars().first()
        if not agent:
            await update.message.reply_text("No Telegram agent configured.")
            return

        run_id = str(uuid.uuid4())
        run = AgentRun(id=run_id, agent_id=agent.id, trigger="channel",
                       input_data={"input": text, "channel": "telegram", "chat_id": chat_id})
        db.add(run)
        msg = AgentMessage(agent_id=agent.id, run_id=run_id, role=MessageRole.user,
                           content=text, channel="telegram", channel_user_id=chat_id)
        db.add(msg)
        await db.flush()

        try:
            result = await run_agent(
                agent_id=agent.id, run_id=run_id, system_prompt=agent.system_prompt,
                user_input=text, provider=agent.provider, model=agent.model,
                tools=agent.tools or [], max_tokens=agent.max_tokens_per_run, max_iterations=5,
            )
            output = result["output"]
            run.status = "completed"
            run.output_data = {"output": output}
            run.tokens_used = result["tokens_used"]
            run.cost_usd = result["cost_usd"]
            run.completed_at = datetime.utcnow()
            ai_msg = AgentMessage(agent_id=agent.id, run_id=run_id, role=MessageRole.assistant,
                                  content=output, channel="telegram", tokens=result["tokens_used"])
            db.add(ai_msg)
            await db.commit()
            await update.message.reply_text(output)
        except Exception as e:
            await db.rollback()
            await update.message.reply_text(f"Error: {e}")

async def start_telegram():
    global _app
    if not settings.telegram_bot_token:
        return
    _app = Application.builder().token(settings.telegram_bot_token).build()
    _app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    await _app.initialize()
    await _app.start()
    await _app.updater.start_polling()

async def stop_telegram():
    global _app
    if _app:
        await _app.updater.stop()
        await _app.stop()
        await _app.shutdown()