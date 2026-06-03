from app.channels.telegram import start_telegram, stop_telegram
from app.channels.slack import start_slack, stop_slack

async def start_all():
    await start_telegram()
    await start_slack()

async def stop_all():
    await stop_telegram()
    await stop_slack()