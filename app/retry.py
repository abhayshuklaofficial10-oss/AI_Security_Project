import asyncio
import logging
import random
from typing import Any, Awaitable, Callable, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")


async def with_retry(
    coro_fn: Callable[..., Awaitable[T]],
    *args: Any,
    max_retries: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    jitter: bool = True,
    retry_exceptions: tuple[type[Exception], ...] | type[Exception] = Exception,
    **kwargs: Any,
) -> T:
    """Execute an async function with exponential backoff and optional jitter.

    Parameters:
        coro_fn: The async function to execute.
        *args: Positional arguments to pass to coro_fn.
        max_retries: Maximum number of attempts (must be >= 1).
        delay: Initial retry delay in seconds (must be >= 0).
        backoff: Exponential backoff multiplier (must be >= 1).
        jitter: Whether to add random jitter to the wait time.
        retry_exceptions: Exception type or tuple of types that should trigger a retry.
            Non-matching exceptions are raised immediately.
        **kwargs: Keyword arguments to pass to coro_fn.

    Returns:
        The result of coro_fn.

    Raises:
        The last caught exception if all attempts fail, or any non-retryable exception immediately.
    """
    if max_retries < 1:
        raise ValueError("max_retries must be at least 1")

    if delay < 0 or backoff < 1:
        raise ValueError("delay must be >= 0 and backoff must be >= 1")

    last_exc: Exception | None = None
    wait = delay

    for attempt in range(1, max_retries + 1):
        try:
            return await coro_fn(*args, **kwargs)
        except retry_exceptions as exc:
            last_exc = exc

            if attempt < max_retries:
                # Add jitter up to 25% of current wait interval
                sleep_duration = wait + (random.uniform(0, 0.25 * wait) if jitter else 0.0)
                logger.warning(
                    "Attempt %s/%s failed: %s (%s). Retrying in %.2fs",
                    attempt,
                    max_retries,
                    type(exc).__name__,
                    exc,
                    sleep_duration,
                )
                await asyncio.sleep(sleep_duration)
                wait *= backoff

    if last_exc is not None:
        raise last_exc

    raise RuntimeError("Retry loop exited without an exception or return value")
