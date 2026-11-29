
import asyncio
import logging
from typing import Callable, Awaitable, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")

async def with_retry(
    coro_fn: Callable[[], Awaitable[T]],
    max_retries: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
) -> T:
    """
    Execute an async function with exponential backoff.
    Raises the last exception if all attempts fail.
    """

    if max_retries < 1:
        raise ValueError("max_retries must be at least 1")

    if delay < 0 or backoff < 1:
        raise ValueError("delay must be >= 0 and backoff must be >= 1")

    last_exc = None
    wait = delay

    for attempt in range(1, max_retries + 1):
        try:
            return await coro_fn()

        except Exception as exc:
            last_exc = exc

            if attempt < max_retries:
                logger.warning(
                    "Attempt %s/%s failed: %s. Retrying in %.1fs",
                    attempt,
                    max_retries,
                    exc,
                    wait,
                )

                await asyncio.sleep(wait)
                wait *= backoff

    raise last_exc