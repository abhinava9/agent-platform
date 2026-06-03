import json
import redis.asyncio as aioredis
from app.config import settings

_redis = None

async def get_redis():
    global _redis
    if _redis is None:
        _redis = await aioredis.from_url(settings.redis_url, decode_responses=True)
    return _redis

async def publish(channel: str, data: dict):
    r = await get_redis()
    await r.publish(channel, json.dumps(data))

async def set_key(key: str, value: dict, ttl: int = 3600):
    r = await get_redis()
    await r.setex(key, ttl, json.dumps(value))

async def get_key(key: str):
    r = await get_redis()
    val = await r.get(key)
    return json.loads(val) if val else None

def agent_log_channel(agent_id: str):
    return f"agent:logs:{agent_id}"

def workflow_log_channel(workflow_id: str):
    return f"workflow:logs:{workflow_id}"

def global_log_channel():
    return "platform:logs"