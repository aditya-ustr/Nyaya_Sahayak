"""Controller methods that invoke graph flows for the HTTP API."""

from functools import cached_property
from typing import Any, Iterator, Mapping

from fastapi import HTTPException

from orchestration.security.privacy import redact_messages, redaction_notice
from orchestration.service.common import sse
from orchestration.service.flow_service import LegalChatGraphFlow


class FlowController:
    """Invoke graph flows and adapt their outputs for API responses."""

    @cached_property
    def legal_chat_flow(self) -> LegalChatGraphFlow:
        return LegalChatGraphFlow()

    @staticmethod
    def _metrics(result: Mapping[str, Any]) -> dict[str, Any]:
        return {
            "usage": result.get("usage", {}),
            "time_taken": result.get("time_taken"),
        }

    @staticmethod
    def _validate(messages: list[dict[str, str]]) -> None:
        if not messages or messages[-1]["role"] != "user":
            raise HTTPException(
                status_code=400,
                detail="The last message must be from the user.",
            )

    def run_legal_chat(self, messages: list[dict[str, str]], persona: str = "citizen",
                       language: str = "auto") -> dict[str, Any]:
        self._validate(messages)
        messages, found = redact_messages(messages)
        state: dict[str, Any] = {"query": messages[-1]["content"], "history": messages[:-1]}
        if persona != "citizen" or language != "auto":
            state.update(persona=persona, language=language)
        result = self.legal_chat_flow.graph.invoke(state)
        response = {
            "answer": result["answer"],
            "sources": result.get("sources", []),
            **self._metrics(result),
        }
        if found:
            response["privacy_notice"] = redaction_notice(found)
        return response

    def stream_legal_chat(self, messages: list[dict[str, str]], persona: str = "citizen",
                          language: str = "auto") -> Iterator[str]:
        self._validate(messages)
        messages, found = redact_messages(messages)
        if found:
            yield sse("privacy", {"message": redaction_notice(found)})
        yield from self.legal_chat_flow.stream({
            "query": messages[-1]["content"], "history": messages[:-1],
            "persona": persona, "language": language,
        })
