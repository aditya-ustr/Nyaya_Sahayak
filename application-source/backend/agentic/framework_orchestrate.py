"""Compose prompt, model-call, and response-format helpers into an agent."""

import os
from typing import Any, BinaryIO, Callable, Iterator, Mapping, Optional, Sequence, Union

from agentic.agent_dialog_interaction import DialogAgent
from agentic.framework_func import DialogFunc


class AgentOrchestrator:
    """Run one prompt/model/response cycle using the configured agent helpers."""

    def __init__(
        self,
        dailog_func: Optional[Callable[..., Mapping[str, Any]]] = None,
        format_func: Optional[Callable[[], Any]] = None,
        dialog_max_tokens: int = 32000,
        dialog_temperature: float = 0,
        dialog_top_p: float = 1,
        gpt_func: Callable[..., Any] = DialogFunc.get_func6_luna,
        image_func: Optional[Callable[..., Any]] = None,
        tools: Optional[Sequence[Mapping[str, Any]]] = None,
        reasoning_effort: Optional[str] = None,
    ) -> None:
        if dailog_func is None and image_func is None:
            raise ValueError("Configure a dialog prompt builder or image function.")
        if dialog_max_tokens <= 0:
            raise ValueError("dialog_max_tokens must be greater than zero.")

        self.is_json_response = format_func() if format_func else False
        self.tools = tools
        self.gpt_func = gpt_func
        self.image_func = image_func
        self.dialog_agent = (
            DialogAgent(
                prompt_func=dailog_func,
                gpt_func=gpt_func,
                max_tokens=dialog_max_tokens,
                temperature=dialog_temperature,
                top_p=dialog_top_p,
                tools=tools,
                reasoning_effort=reasoning_effort,
            )
            if dailog_func is not None
            else None
        )

    def run_inference(
        self,
        user_query: Any,
        gpt_token: Optional[str],
        extra_inputs: Optional[Mapping[str, Any]] = None,
    ) -> dict[str, Any]:
        if self.dialog_agent is None:
            raise RuntimeError("This orchestrator is configured for image generation.")
        search_output: dict[str, Any] = {"search_context": None}
        if extra_inputs:
            search_output["extra_inputs"] = dict(extra_inputs)

        reasoner_result = self.dialog_agent.forward_with_metrics(
            user_query=user_query,
            search_output=search_output,
            gpt_token=gpt_token,
            is_json_response=self.is_json_response,
            tools=self.tools,
        )
        return {
            "answer": reasoner_result["reasoner_inference"],
            "usage": reasoner_result["usage"],
            "time_taken": reasoner_result["model_time_taken"],
        }

    def stream_inference(
        self,
        user_query: Any,
        gpt_token: Optional[str],
        extra_inputs: Optional[Mapping[str, Any]] = None,
        stream_func: Callable[..., Iterator[str]] = DialogFunc.stream_func6_luna,
    ) -> Iterator[str]:
        """Stream the answer for one prompt as text deltas."""
        if self.dialog_agent is None:
            raise RuntimeError("This orchestrator is configured for image generation.")
        search_output: dict[str, Any] = {"search_context": None}
        if extra_inputs:
            search_output["extra_inputs"] = dict(extra_inputs)
        yield from self.dialog_agent.stream(
            user_query=user_query,
            search_output=search_output,
            gpt_token=gpt_token,
            stream_func=stream_func,
        )

    def forward(
        self,
        user_query: Any,
        search_output: Mapping[str, Any],
        gpt_token: Optional[str],
    ) -> Any:
        if self.dialog_agent is None:
            raise RuntimeError("This orchestrator is configured for image generation.")
        return self.dialog_agent.forward(
            user_query=user_query,
            search_output=search_output,
            gpt_token=gpt_token,
            is_json_response=self.is_json_response,
            tools=self.tools,
        )

    def run_image_generation(
        self,
        prompt: str,
        gpt_token: Optional[str],
        size: str = "768x1024",
        quality: str = "low",
        images: Optional[
            Sequence[Union[str, os.PathLike[str], BinaryIO]]
        ] = None,
    ) -> Any:
        """Generate an image, optionally editing the supplied source images."""
        if self.image_func is None:
            raise RuntimeError("This orchestrator has no image function configured.")
        call_kwargs: dict[str, Any] = {
            "prompt": prompt,
            "api_token": gpt_token,
            "size": size,
            "quality": quality,
        }
        if images is not None:
            call_kwargs["images"] = images
        return self.image_func(**call_kwargs)
