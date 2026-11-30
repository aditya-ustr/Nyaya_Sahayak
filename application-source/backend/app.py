"""FastAPI application for Nyay Sahayak.

Routes are served both at the root (Vite dev proxy strips ``/api``) and under
``/api`` (when this app also serves the built frontend from ``frontend/dist``).
"""

import time
from pathlib import Path
from typing import Any

from fastapi import APIRouter, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from api.routes import SSE_HEADERS
from api.routes import router as api_router
from api.schemas import ChatMessage, ChatRequest  # noqa: F401  (re-exported for clients/tests)
from orchestration.controller.flow_controller import FlowController
from orchestration.logger.logger import logger
from orchestration.service.common import LLMUnavailable
from orchestration.storage.database import record_audit

app = FastAPI(
    title="Nyay Sahayak API",
    description="AI-assisted access to Indian law for citizens, advocates, judges, students and court administrators.",
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

router = APIRouter(prefix="/flows", tags=["flows"])
controller = FlowController()


@router.post("/chat")
def run_legal_chat(request: ChatRequest) -> dict[str, Any]:
    return controller.run_legal_chat(
        messages=[message.model_dump() for message in request.messages],
        persona=request.persona,
        language=request.language,
    )


@router.post("/chat/stream")
def stream_legal_chat(request: ChatRequest) -> StreamingResponse:
    messages = [message.model_dump() for message in request.messages]
    controller._validate(messages)
    return StreamingResponse(
        controller.stream_legal_chat(messages, request.persona, request.language),
        media_type="text/event-stream",
        headers=SSE_HEADERS,
    )


for prefix in ("", "/api"):
    app.include_router(router, prefix=prefix)
    app.include_router(api_router, prefix=prefix)


@app.exception_handler(LLMUnavailable)
async def llm_unavailable(_: Request, error: LLMUnavailable) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(error)})


@app.middleware("http")
async def audit_requests(request: Request, call_next):
    started = time.perf_counter()
    persona = request.headers.get("x-persona")
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        path = request.url.path
        if request.method != "OPTIONS" and not path.startswith(("/assets", "/docs", "/openapi")) and path not in ("/", "/health", "/api/health"):
            redactions = sum(getattr(request.state, "redactions", {}).values()) if hasattr(request.state, "redactions") else 0
            record_audit(persona, request.method, path, status, int((time.perf_counter() - started) * 1000), redactions)


@app.on_event("startup")
def warm_up() -> None:
    # Load the corpus and build the BM25 index once, before the first request.
    from knowledge.retriever import Retriever
    from knowledge.vector_index import VectorIndex

    started = time.perf_counter()
    Retriever.get()
    VectorIndex.get()
    logger.info("Knowledge base ready in %.1fs", time.perf_counter() - started)


# Serve the production frontend build when present (single-process deployment).
_DIST = Path(__file__).resolve().parents[1] / "frontend" / "dist"
if _DIST.exists():
    app.mount("/assets", StaticFiles(directory=_DIST / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        candidate = _DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(_DIST / "index.html")
