from redis.asyncio import Redis as aioredis
from config import settings

red = aioredis(host=settings.REDIS_HOST, port=settings.REDIS_PORT, db=0)


async def add_to_blacklist(jti: str):
    await red.set(name=jti, value="")


async def is_in_blackist(jti: str):
    return True if await red.get(jti) is not None else False
