import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from app.config import config
from app.pool import init_pool, close_pool

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("ai_security_project")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    logger.info("Starting up application resources...")
    try:
        await init_pool(config)
        logger.info("Database pool initialized successfully.")
    except Exception as exc:
        logger.warning("Database pool could not be initialized (continuing): %s", exc)

    yield

    logger.info("Shutting down application resources...")
    await close_pool()
    logger.info("Application shutdown complete.")


app = FastAPI(
    title="AI Security Project",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {
        "status": "healthy",
        "environment": config.environment,
    }


def main() -> None:
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)


if __name__ == "__main__":
    main()
