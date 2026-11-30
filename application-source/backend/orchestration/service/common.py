"""Shared helpers for services: grounded structured calls and SSE framing."""

from __future__ import annotations

import json
import os
from typing import Any, Iterable, Mapping, Type

from pydantic import BaseModel

from agentic.framework_func import DialogFunc
from agentic.framework_orchestrate import AgentOrchestrator
from knowledge.retriever import Hit, Retriever

REASONING_EFFORT = os.getenv("LLM_REASONING_EFFORT", "low") or None
if REASONING_EFFORT and REASONING_EFFORT.lower() == "default":
    REASONING_EFFORT = None


class LLMUnavailable(RuntimeError):
    """Raised when the model call fails; carries a user-safe message."""


def llm_configured() -> bool:
    return bool(DialogFunc.get_key() or os.getenv("AZURE_OPENAI_API_KEY"))


def run_structured(
    agent: Any,
    schema: Type[BaseModel],
    user_content: str,
    extra: Mapping[str, Any],
    max_tokens: int = 6000,
    reasoning_effort: str | None = REASONING_EFFORT,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Run one agent with a Pydantic response schema; returns (data, metrics)."""
    orchestrator = AgentOrchestrator(
        dailog_func=agent.prompt_func,
        format_func=lambda: schema,
        dialog_max_tokens=max_tokens,
        gpt_func=DialogFunc.get_func6_luna,
        reasoning_effort=reasoning_effort,
    )
    try:
        result = orchestrator.run_inference(
            user_query=user_content,
            gpt_token=DialogFunc.get_key(),
            extra_inputs=extra,
        )
    except RuntimeError as error:
        raise LLMUnavailable(_friendly(str(error))) from error
    answer = result["answer"]
    if isinstance(answer, str):
        answer = schema.model_validate_json(answer).model_dump(mode="json")
    return answer, {"usage": result.get("usage", {}), "time_taken": result.get("time_taken")}


def stream_text(agent: Any, user_content: str, extra: Mapping[str, Any], max_tokens: int = 4000,
                reasoning_effort: str | None = REASONING_EFFORT) -> Iterable[str]:
    orchestrator = AgentOrchestrator(
        dailog_func=agent.prompt_func,
        format_func=lambda: False,
        dialog_max_tokens=max_tokens,
        gpt_func=DialogFunc.get_func6_luna,
        reasoning_effort=reasoning_effort,
    )
    try:
        yield from orchestrator.stream_inference(
            user_query=user_content, gpt_token=DialogFunc.get_key(), extra_inputs=extra,
        )
    except RuntimeError as error:
        raise LLMUnavailable(_friendly(str(error))) from error


def _friendly(message: str) -> str:
    lowered = message.lower()
    if "authentication" in lowered:
        return "The AI model is not configured (missing or invalid API key). Library, search and converter still work."
    if "rate_limit" in lowered:
        return "The AI model is busy (rate limit). Please try again in a minute."
    if "timeout" in lowered or "connection" in lowered:
        return "Could not reach the AI model. Check the network and try again."
    return "The AI model could not complete this request. Please try again."


def sources_payload(hits: list[Hit]) -> list[dict[str, Any]]:
    return [{"n": i, **hit.to_dict(360)} for i, hit in enumerate(hits, 1)]


def resolve_refs(items: list[dict[str, Any]], hits: list[Hit], key: str = "source_id") -> list[dict[str, Any]]:
    """Attach the cited document to each item; drop references to unknown sources."""
    out = []
    for item in items or []:
        index = item.get(key)
        if isinstance(index, int) and 1 <= index <= len(hits):
            doc = hits[index - 1].doc
            out.append({**item, "source": doc.summary(200)})
    return out


def resolve_id_list(ids: list[int], hits: list[Hit]) -> list[dict[str, Any]]:
    return [hits[i - 1].doc.summary(120) for i in ids or [] if isinstance(i, int) and 1 <= i <= len(hits)]


def retrieve(query: str, limit: int = 8, **kwargs) -> tuple[list[Hit], str]:
    retriever = Retriever.get()
    hits = retriever.search(query, limit=limit, **kwargs)
    return hits, retriever.context_block(hits)


def merge_hits(*groups: list[Hit], limit: int = 12) -> list[Hit]:
    seen: set[str] = set()
    out: list[Hit] = []
    for group in groups:
        for hit in group:
            if hit.doc.id not in seen:
                seen.add(hit.doc.id)
                out.append(hit)
    return out[:limit]


def sse(event: str, data: Any) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
