"""Execute a prompt through a configured model function."""

import time
from typing import Any, Callable, Iterator, Mapping, Optional, Sequence


class DialogAgent:
    def __init__(
        self,
        prompt_func: Callable[..., Mapping[str, Any]],
        gpt_func: Callable[..., Any],
        max_tokens: int = 4096,
        temperature: float = 0,
        top_p: float = 1,
        tools: Optional[Sequence[Mapping[str, Any]]] = None,
        reasoning_effort: Optional[str] = None,
    ) -> None:
        self.prompt_func = prompt_func
        self.gpt_func = gpt_func
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.top_p = top_p
        self.tools = tools
        self.reasoning_effort = reasoning_effort

    def forward(
        self,
        user_query: Any,
        search_output: Mapping[str, Any],
        gpt_token: Optional[str],
        is_json_response: Any = False,
        tools: Optional[Sequence[Mapping[str, Any]]] = None,
    ) -> Any:
        return self.forward_with_metrics(
            user_query=user_query,
            search_output=search_output,
            gpt_token=gpt_token,
            is_json_response=is_json_response,
            tools=tools,
        )["reasoner_inference"]

    def forward_with_metrics(
        self,
        user_query: Any,
        search_output: Mapping[str, Any],
        gpt_token: Optional[str],
        is_json_response: Any = False,
        tools: Optional[Sequence[Mapping[str, Any]]] = None,
    ) -> dict[str, Any]:
        return self.run_reasoner(
            user_query=user_query,
            search_output=search_output,
            gpt_token=gpt_token,
            is_json_response=is_json_response,
            tools=tools,
        )

    @staticmethod
    def parse_inference(generated: Any) -> Any:
        if not isinstance(generated, str):
            return generated

        for language in ("json", "python"):
            marker = f"```{language}"
            if marker in generated:
                generated = generated.split(marker, 1)[1].split("```", 1)[0].strip()
                break
        return generated

    def run_reasoner(
        self,
        user_query: Any,
        search_output: Mapping[str, Any],
        gpt_token: Optional[str],
        is_json_response: Any = False,
        tools: Optional[Sequence[Mapping[str, Any]]] = None,
    ) -> dict[str, Any]:
        start = time.perf_counter()
        context_prompt = self.prompt_func(
            user_query,
            relevant_items=search_output,
        )
        call_kwargs: dict[str, Any] = {
            "context_prompt": context_prompt,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
            "top_p": self.top_p,
            "api_token": gpt_token,
            "is_json_response": is_json_response,
            "tools": tools if tools is not None else self.tools,
        }
        if self.reasoning_effort is not None:
            call_kwargs["reasoning_effort"] = self.reasoning_effort

        transformer_out = self.gpt_func(**call_kwargs)
        if transformer_out.exception:
            raise RuntimeError(
                f"LLM invocation failed: {transformer_out.exception}"
            )

        return {
            "reasoner_inference": self.parse_inference(transformer_out.answer),
            "reasoner_prompt": context_prompt,
            "reasoner_elapsed": time.perf_counter() - start,
            "usage": transformer_out.usage,
            "model_time_taken": transformer_out.time_taken,
        }

    def stream(
        self,
        user_query: Any,
        search_output: Mapping[str, Any],
        gpt_token: Optional[str],
        stream_func: Callable[..., Iterator[str]],
    ) -> Iterator[str]:
        """Build the prompt and yield the model's answer as text deltas."""
        context_prompt = self.prompt_func(user_query, relevant_items=search_output)
        call_kwargs: dict[str, Any] = {
            "context_prompt": context_prompt,
            "max_tokens": self.max_tokens,
            "api_token": gpt_token,
        }
        if self.reasoning_effort is not None:
            call_kwargs["reasoning_effort"] = self.reasoning_effort
        yield from stream_func(**call_kwargs)
