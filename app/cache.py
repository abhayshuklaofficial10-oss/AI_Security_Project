
import json
import hashlib
import asyncio
import logging

import numpy as np
import redis.asyncio as aioredis
from sentence_transformers import SentenceTransformer

from app.config import Config

logger = logging.getLogger(__name__)

_MODEL = SentenceTransformer("all-MiniLM-L6-v2")

_CACHE_PREFIX = "semantic:"
_EMB_PREFIX = "emb:"


def _cosine_similarity(a: list, b: list) -> float:
    va = np.asarray(a, dtype=np.float32)
    vb = np.asarray(b, dtype=np.float32)

    denominator = np.linalg.norm(va) * np.linalg.norm(vb)

    if denominator == 0:
        return 0.0

    return float(np.dot(va, vb) / denominator)


def _embed(text: str) -> list:
    return _MODEL.encode(
        text,
        normalize_embeddings=True
    ).tolist()


async def cache_get(
    redis: aioredis.Redis,
    config: Config,
    query: str
) -> str | None:

    query_emb = await asyncio.to_thread(_embed, query)

    async for key in redis.scan_iter(f"{_EMB_PREFIX}*"):
        stored_data = await redis.get(key)

        if stored_data is None:
            continue

        stored_emb = json.loads(stored_data)

        similarity = _cosine_similarity(
            query_emb,
            stored_emb
        )

        if similarity >= config.cache_similarity_threshold:

            cache_key = key.replace(
                _EMB_PREFIX,
                _CACHE_PREFIX,
                1
            )

            cached_result = await redis.get(cache_key)

            if cached_result is not None:
                logger.info(
                    "Semantic cache hit: similarity=%.4f",
                    similarity
                )
                return cached_result

    logger.info("Semantic cache miss")
    return None


async def cache_set(
    redis: aioredis.Redis,
    config: Config,
    query: str,
    result: str
) -> None:

    key_suffix = hashlib.sha256(
        query.encode("utf-8")
    ).hexdigest()

    embedding = await asyncio.to_thread(_embed, query)

    cache_key = f"{_CACHE_PREFIX}{key_suffix}"
    emb_key = f"{_EMB_PREFIX}{key_suffix}"

    await redis.mset({
        cache_key: result,
        emb_key: json.dumps(embedding)
    })

    await redis.expire(cache_key, config.cache_ttl)
    await redis.expire(emb_key, config.cache_ttl)

    logger.info("Semantic cache stored")
