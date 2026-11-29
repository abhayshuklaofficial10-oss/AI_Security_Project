import asyncio
import asyncpg
from app.config import Config, config as default_config

_pool: asyncpg.Pool | None = None
_lock: asyncio.Lock | None = None


def _get_lock() -> asyncio.Lock:
    global _lock
    if _lock is None:
        _lock = asyncio.Lock()
    return _lock


async def init_pool(config: Config | None = None) -> asyncpg.Pool:
    global _pool

    async with _get_lock():
        if _pool is not None:
            return _pool

        cfg = config or default_config
        _pool = await asyncpg.create_pool(
            dsn=cfg.database_url,
            min_size=cfg.db_pool_min,
            max_size=cfg.db_pool_max,
            command_timeout=60,
        )
        return _pool


async def close_pool() -> None:
    global _pool

    async with _get_lock():
        if _pool is not None:
            try:
                await _pool.close()
            finally:
                _pool = None


def get_pool() -> asyncpg.Pool:
    if _pool is None:
        raise RuntimeError("Database pool not initialized")

    return _pool
