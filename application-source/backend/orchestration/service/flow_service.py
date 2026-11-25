"""LangGraph flow for the Nyay Sahayak legal chat."""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from agentic.agent_persona_langchain import LegalChatAgent
from agentic.framework_func import DialogFunc
from agentic.framework_orchestrate import AgentOrchestrator


class LegalChatGraphState(TypedDict, total=False):
    query: str
    history: list[dict[str, str]]
    answer: str
    usage: dict[str, object]
    time_taken: float | None


class LegalChatGraphFlow:
    """Answer Indian-law questions with GPT, using prior conversation turns."""

    def __init__(self) -> None:
        graph = StateGraph(LegalChatGraphState)
        graph.add_node("answer_legal_query", self.answer_legal_query)
        graph.add_edge(START, "answer_legal_query")
        graph.add_edge("answer_legal_query", END)
        self.graph = graph.compile()

    def answer_legal_query(self, state: LegalChatGraphState) -> LegalChatGraphState:
        query = state.get("query")
        if not query:
            raise ValueError("query must be provided.")
        prompt_agent = LegalChatAgent()
        orchestrator = AgentOrchestrator(
            dailog_func=prompt_agent.prompt_func,
            format_func=lambda: False,
            dialog_max_tokens=2048,
            dialog_temperature=0,
            dialog_top_p=1,
            gpt_func=DialogFunc.get_func6_luna,
        )
        result = orchestrator.run_inference(
            user_query=query,
            gpt_token=DialogFunc.get_key(),
            extra_inputs={"history": state.get("history") or []},
        )
        answer = result["answer"]
        if not isinstance(answer, str) or not answer.strip():
            raise RuntimeError("The legal chat agent returned an empty answer.")
        return {
            "answer": answer,
            "usage": result["usage"],
            "time_taken": result["time_taken"],
        }
