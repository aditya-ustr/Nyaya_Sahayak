"""FastAPI application and HTTP routes for the legal chat."""

from typing import Any, Literal

from fastapi import APIRouter, FastAPI
from pydantic import BaseModel, Field

from orchestration.controller.flow_controller import FlowController

app = FastAPI(title="Nyay Sahayak API")
router = APIRouter(prefix="/flows", tags=["flows"])
controller = FlowController()


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=8000)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=40)


@router.post("/chat")
def run_legal_chat(request: ChatRequest) -> dict[str, Any]:
    return controller.run_legal_chat(
        messages=[message.model_dump() for message in request.messages],
    )


app.include_router(router)
