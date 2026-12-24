import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, status
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.store import build_store

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.store = build_store()
    yield
    await app.state.store.close_async()


app = FastAPI(title="RAG agentic", lifespan=lifespan)
# The API has no login, so only accept requests addressed to this machine.
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])


@app.get("/health")
async def health(request: Request) -> dict[str, str | int]:
    store = request.app.state.store
    try:
        chunks = await store.count_documents_async()
    except Exception as error:
        logger.warning("Elasticsearch check failed: %s", error)
        # The store creates its index on first connect only. Reset it so the next call tries again.
        await store.close_async()
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Elasticsearch is not available.") from error
    return {"status": "ok", "chunks": chunks}
