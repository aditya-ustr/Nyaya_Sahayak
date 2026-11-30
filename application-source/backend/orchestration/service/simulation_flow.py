"""AI Courtroom Simulation (FR-7): a LangGraph multi-agent hearing.

Agents are isolated (architecture pillar 3): each advocate sees the public
case record, the hearing transcript and only its *own* private brief; the
judge sees the record and the transcript; the evaluator sees everything after
the hearing. The graph loops petitioner -> respondent -> judge for N rounds and
then runs the evaluator.
"""

from __future__ import annotations

import operator
from typing import Annotated, Any, Iterator, TypedDict

from langgraph.graph import END, START, StateGraph

from agentic.agent_persona_langchain import (
    CourtroomAdvocateAgent,
    CourtroomJudgeAgent,
    SimulationEvaluatorAgent,
)
from agentic.framework_func import DialogFunc
from agentic.framework_orchestrate import AgentOrchestrator
from agentic.schemas import SimulationEvaluation
from knowledge.retriever import Retriever
from orchestration.service.common import REASONING_EFFORT, LLMUnavailable, _friendly, run_structured, sources_payload, sse

SPEAKERS = {
    "petitioner": "Advocate A (Petitioner)",
    "respondent": "Advocate B (Respondent)",
    "judge": "Presiding Judge",
}


class SimulationState(TypedDict, total=False):
    facts: str
    petitioner_brief: str
    respondent_brief: str
    court: str
    rounds: int
    round: int
    sources_block: str
    transcript: Annotated[list[dict[str, Any]], operator.add]
    evaluation: dict[str, Any]


def _transcript_text(transcript: list[dict[str, Any]]) -> str:
    if not transcript:
        return "(The hearing is just beginning.)"
    return "\n\n".join(f"[Round {t['round']}] {SPEAKERS[t['speaker']]}: {t['text']}" for t in transcript)


def _say(agent, content: str, sources_block: str) -> str:
    orchestrator = AgentOrchestrator(
        dailog_func=agent.prompt_func,
        format_func=lambda: False,
        dialog_max_tokens=1800,
        gpt_func=DialogFunc.get_func6_luna,
        reasoning_effort=REASONING_EFFORT,
    )
    try:
        result = orchestrator.run_inference(
            user_query=content, gpt_token=DialogFunc.get_key(),
            extra_inputs={"persona": agent.persona_key, "sources_block": sources_block},
        )
    except RuntimeError as error:
        raise LLMUnavailable(_friendly(str(error))) from error
    return (result["answer"] or "").strip()


class CourtroomSimulation:
    def __init__(self) -> None:
        graph = StateGraph(SimulationState)
        graph.add_node("petitioner", self.petitioner)
        graph.add_node("respondent", self.respondent)
        graph.add_node("judge", self.judge)
        graph.add_node("evaluate", self.evaluate)
        graph.add_edge(START, "petitioner")
        graph.add_edge("petitioner", "respondent")
        graph.add_edge("respondent", "judge")
        graph.add_conditional_edges("judge", self._next, {"continue": "petitioner", "finish": "evaluate"})
        graph.add_edge("evaluate", END)
        self.graph = graph.compile()

    @staticmethod
    def _next(state: SimulationState) -> str:
        return "continue" if state.get("round", 1) < state.get("rounds", 2) else "finish"

    @staticmethod
    def _record(state: SimulationState) -> str:
        return f"Court: {state.get('court') or 'Trial court'}\nCase record (agreed facts and allegations):\n\"\"\"\n{state['facts']}\n\"\"\""

    def _advocate(self, state: SimulationState, side: str) -> dict[str, Any]:
        brief = state.get(f"{side}_brief") or "(no private instructions)"
        content = (
            f"{self._record(state)}\n\nYour client's private instructions (the other side cannot see these):\n"
            f"\"\"\"\n{brief}\n\"\"\"\n\nHearing transcript so far:\n{_transcript_text(state.get('transcript', []))}\n\n"
            f"This is round {state.get('round', 1)} of {state.get('rounds', 2)}. Make your submission now."
        )
        text = _say(CourtroomAdvocateAgent(side), content, state.get("sources_block", ""))
        return {"transcript": [{"round": state.get("round", 1), "speaker": side, "text": text}]}

    def petitioner(self, state: SimulationState) -> dict[str, Any]:
        return self._advocate(state, "petitioner")

    def respondent(self, state: SimulationState) -> dict[str, Any]:
        return self._advocate(state, "respondent")

    def judge(self, state: SimulationState) -> dict[str, Any]:
        final = state.get("round", 1) >= state.get("rounds", 2)
        content = (
            f"{self._record(state)}\n\nHearing transcript so far:\n{_transcript_text(state.get('transcript', []))}\n\n"
            + ("This is the final round: give brief closing observations (no judgment)."
               if final else "Put your questions to counsel for the next round.")
        )
        text = _say(CourtroomJudgeAgent(), content, state.get("sources_block", ""))
        return {
            "transcript": [{"round": state.get("round", 1), "speaker": "judge", "text": text}],
            "round": state.get("round", 1) + 1,
        }

    def evaluate(self, state: SimulationState) -> dict[str, Any]:
        content = (
            f"{self._record(state)}\n\nPetitioner's instructions:\n{state.get('petitioner_brief') or '-'}\n\n"
            f"Respondent's instructions:\n{state.get('respondent_brief') or '-'}\n\n"
            f"Full hearing transcript:\n{_transcript_text(state.get('transcript', []))}"
        )
        data, _ = run_structured(SimulationEvaluatorAgent(), SimulationEvaluation, content,
                                 {"persona": "judge", "sources_block": state.get("sources_block", "")}, max_tokens=5000)
        for key in ("petitioner_score", "respondent_score", "confidence"):
            data[key] = max(0, min(100, int(data.get(key) or 0)))
        return {"evaluation": data}

    def stream(self, facts: str, petitioner_brief: str, respondent_brief: str, court: str = "",
               rounds: int = 2) -> Iterator[str]:
        retriever = Retriever.get()
        hits = retriever.search(f"{facts}\n{petitioner_brief}\n{respondent_brief}"[:3000], limit=8,
                                kinds=["statute", "case"], include_repealed=True)
        yield sse("sources", sources_payload(hits))
        state: SimulationState = {
            "facts": facts, "petitioner_brief": petitioner_brief, "respondent_brief": respondent_brief,
            "court": court, "rounds": max(1, min(rounds, 4)), "round": 1,
            "sources_block": retriever.context_block(hits, text_chars=700), "transcript": [],
        }
        yield sse("thinking", {"speaker": "petitioner", "label": SPEAKERS["petitioner"]})
        try:
            for update in self.graph.stream(state, stream_mode="updates"):
                for node, payload in update.items():
                    for turn in (payload or {}).get("transcript", []):
                        yield sse("turn", {**turn, "label": SPEAKERS[turn["speaker"]]})
                    if node == "evaluate":
                        yield sse("evaluation", payload["evaluation"])
                    elif node == "judge" and payload.get("round", 1) > state["rounds"]:
                        yield sse("thinking", {"speaker": "evaluator", "label": "Independent evaluator"})
                    elif node in SPEAKERS:
                        nxt = {"petitioner": "respondent", "respondent": "judge", "judge": "petitioner"}[node]
                        yield sse("thinking", {"speaker": nxt, "label": SPEAKERS[nxt]})
        except LLMUnavailable as error:
            yield sse("error", {"message": str(error)})
            return
        yield sse("done", {})
