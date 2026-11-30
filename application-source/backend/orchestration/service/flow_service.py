"""LangGraph flow for the Nyay Sahayak legal chat: retrieve -> answer."""

from __future__ import annotations

import time
from typing import Any, Iterator, TypedDict

from langgraph.graph import END, START, StateGraph

from agentic.agent_persona_langchain import LegalChatAgent
from agentic.framework_func import DialogFunc
from agentic.framework_orchestrate import AgentOrchestrator
from knowledge.retriever import Retriever
from orchestration.logger.logger import logger
from orchestration.service.common import REASONING_EFFORT, LLMUnavailable, _friendly, sources_payload, sse


class LegalChatGraphState(TypedDict, total=False):
    query: str
    history: list[dict[str, str]]
    persona: str
    language: str
    sources: list[dict[str, Any]]
    sources_block: str
    answer: str
    usage: dict[str, object]
    time_taken: float | None


def _retrieval_query(query: str, history: list[dict[str, str]]) -> str:
    """Short follow-ups ("what is the punishment?") need the previous turn."""
    if len(query.split()) >= 8 or not history:
        return query
    previous_user = next((m["content"] for m in reversed(history) if m["role"] == "user"), "")
    return f"{previous_user[-400:]}\n{query}"


class LegalChatGraphFlow:
    """Answer Indian-law questions grounded on retrieved statutes and cases."""

    def __init__(self) -> None:
        graph = StateGraph(LegalChatGraphState)
        graph.add_node("retrieve_sources", self.retrieve_sources)
        graph.add_node("answer_legal_query", self.answer_legal_query)
        graph.add_edge(START, "retrieve_sources")
        graph.add_edge("retrieve_sources", "answer_legal_query")
        graph.add_edge("answer_legal_query", END)
        self.graph = graph.compile()

    # ---------------------------------------------------------------- nodes
    def retrieve_sources(self, state: LegalChatGraphState) -> LegalChatGraphState:
        query = state.get("query")
        if not query:
            raise ValueError("query must be provided.")
        try:
            retriever = Retriever.get()
            hits = retriever.search(_retrieval_query(query, state.get("history") or []), limit=7)
            return {"sources": sources_payload(hits), "sources_block": retriever.context_block(hits)}
        except Exception as error:  # retrieval must never block an answer
            logger.warning("Retrieval failed: %s", error)
            return {"sources": [], "sources_block": ""}

    def _orchestrator(self) -> tuple[LegalChatAgent, AgentOrchestrator]:
        prompt_agent = LegalChatAgent()
        orchestrator = AgentOrchestrator(
            dailog_func=prompt_agent.prompt_func,
            format_func=lambda: False,
            dialog_max_tokens=4096,
            dialog_temperature=0,
            dialog_top_p=1,
            gpt_func=DialogFunc.get_func6_luna,
            reasoning_effort=REASONING_EFFORT,
        )
        return prompt_agent, orchestrator

    @staticmethod
    def _extra(state: LegalChatGraphState) -> dict[str, Any]:
        return {
            "history": state.get("history") or [],
            "persona": state.get("persona") or "citizen",
            "language": state.get("language") or "auto",
            "sources_block": state.get("sources_block") or "",
        }

    def answer_legal_query(self, state: LegalChatGraphState) -> LegalChatGraphState:
        query = state.get("query")
        if not query:
            raise ValueError("query must be provided.")
        _, orchestrator = self._orchestrator()
        result = orchestrator.run_inference(
            user_query=query,
            gpt_token=DialogFunc.get_key(),
            extra_inputs=self._extra(state),
        )
        answer = result["answer"]
        if not isinstance(answer, str) or not answer.strip():
            raise RuntimeError("The legal chat agent returned an empty answer.")
        return {
            "answer": answer,
            "usage": result["usage"],
            "time_taken": result["time_taken"],
        }

    # ------------------------------------------------------------ streaming
    def stream(self, state: LegalChatGraphState) -> Iterator[str]:
        """Server-sent events: `sources`, many `delta`, then `done` or `error`."""
        started = time.perf_counter()
        state = {**state, **self.retrieve_sources(state)}
        yield sse("sources", state.get("sources") or [])
        _, orchestrator = self._orchestrator()
        parts: list[str] = []
        try:
            for delta in orchestrator.stream_inference(
                user_query=state["query"], gpt_token=DialogFunc.get_key(), extra_inputs=self._extra(state),
            ):
                parts.append(delta)
                yield sse("delta", {"text": delta})
        except RuntimeError as error:
            yield sse("error", {"message": _friendly(str(error))})
            return
        except LLMUnavailable as error:
            yield sse("error", {"message": str(error)})
            return
        yield sse("done", {"time_taken": round(time.perf_counter() - started, 2), "chars": sum(map(len, parts))})
