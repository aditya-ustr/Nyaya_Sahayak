"""Controller methods that invoke graph flows for the HTTP API."""

from functools import cached_property
from typing import Any, Mapping

from fastapi import HTTPException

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

    def run_legal_chat(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        if not messages or messages[-1]["role"] != "user":
            raise HTTPException(
                status_code=400,
                detail="The last message must be from the user.",
            )
        result = self.legal_chat_flow.graph.invoke(
            {"query": messages[-1]["content"], "history": messages[:-1]}
        )
        return {
            "answer": result["answer"],
            **self._metrics(result),
        }
