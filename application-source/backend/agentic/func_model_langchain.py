"""OpenAI SDK-backed chat completions and image editing."""

import base64
import binascii
import os
from contextlib import ExitStack
from enum import Enum
from pathlib import Path
from time import perf_counter
from typing import Any, BinaryIO, Dict, Iterator, List, Mapping, Optional, Sequence, Type, Union

from openai import (
    APIConnectionError,
    APIResponseValidationError,
    APIStatusError,
    APITimeoutError,
    APIError,
    AuthenticationError,
    AzureOpenAI,
    OpenAI,
    RateLimitError,
)
from pydantic import BaseModel

from orchestration.architecture.singleton import Singleton
from orchestration.logger.logger import logger

__all__ = [
    "Gpt",
    "GptPost",
    "GptImagePost",
    "Gpt6Luna",
    "GptImage25Flare",
    "TransformerOutput",
    "LLMErrorDetails",
    "classify_llm_error",
]

_REQUEST_TIMEOUT_SECONDS = float(os.getenv("LLM_TIMEOUT_SECONDS", "180"))


class ErrorCategory(Enum):
    AUTHENTICATION = "authentication"
    RATE_LIMIT = "rate_limit"
    INVALID_REQUEST = "invalid_request"
    SERVER = "server"
    TIMEOUT = "timeout"
    CONNECTION = "connection"
    INVALID_RESPONSE = "invalid_response"
    UNKNOWN = "unknown"


class _InvalidModelResponseError(ValueError):
    pass


class LLMErrorDetails:
    """Normalized details for a failed model request."""

    def __init__(
        self,
        category: ErrorCategory,
        message: str,
        http_status_code: Optional[int] = None,
    ) -> None:
        self.category = category
        self.message = message
        self.error_type = category.value
        self.http_status_code = http_status_code


def classify_llm_error(error: Exception) -> LLMErrorDetails:
    """Convert OpenAI SDK failures into stable error categories."""
    status_code = None
    if isinstance(error, (AuthenticationError,)):
        category = ErrorCategory.AUTHENTICATION
        status_code = error.status_code
    elif isinstance(error, RateLimitError):
        category = ErrorCategory.RATE_LIMIT
        status_code = error.status_code
    elif isinstance(error, APITimeoutError):
        category = ErrorCategory.TIMEOUT
    elif isinstance(error, APIConnectionError):
        category = ErrorCategory.CONNECTION
    elif isinstance(error, APIStatusError):
        status_code = error.status_code
        category = (
            ErrorCategory.SERVER
            if status_code >= 500
            else ErrorCategory.INVALID_REQUEST
        )
    elif isinstance(error, (APIResponseValidationError, _InvalidModelResponseError)):
        category = ErrorCategory.INVALID_RESPONSE
    elif isinstance(error, (TypeError, ValueError)):
        category = ErrorCategory.INVALID_REQUEST
    else:
        category = ErrorCategory.UNKNOWN

    return LLMErrorDetails(category, str(error), status_code)


class Gpt(metaclass=Singleton):
    """OpenAI SDK client configuration for OpenAI or Azure OpenAI."""

    def __init__(self, llm_name: str, api_version: str, api_base: str) -> None:
        if not api_version:
            raise ValueError("api_version must be provided.")
        if not api_base:
            raise ValueError("api_base must be provided.")

        self.llm_name = llm_name
        self.api_version = api_version
        self.api_base = api_base.rstrip("/")

    def _client(self, api_token: str) -> Union[OpenAI, AzureOpenAI]:
        if "openai.azure.com" in self.api_base:
            return AzureOpenAI(
                api_key=api_token,
                api_version=self.api_version,
                azure_endpoint=self.api_base,
                timeout=_REQUEST_TIMEOUT_SECONDS,
            )
        return OpenAI(
            api_key=api_token,
            base_url=self.api_base,
            timeout=_REQUEST_TIMEOUT_SECONDS,
        )


class GptPost(Gpt):
    """Invoke text/chat completions, including vision inputs and tools."""

    supports_temperature = True

    def forward(
        self,
        context_prompt: Mapping[str, Any],
        max_tokens: int,
        temperature: float,
        top_p: float,
        api_token: Optional[str] = None,
        is_json_response: Union[bool, Type[BaseModel]] = False,
        tools: Optional[Sequence[Mapping[str, Any]]] = None,
        reasoning_effort: Optional[str] = None,
    ) -> "TransformerOutput":
        response_data: Any = None
        answer = ""
        tool_calls: List[Dict[str, Any]] = []
        code = ""
        message: Any = None
        exception = ""
        usage: Dict[str, Any] = {}
        rate_limits: Dict[str, str] = {}
        request_config: Dict[str, Any] = {}
        error_details: Optional[LLMErrorDetails] = None
        structured_output: Optional[BaseModel] = None
        time_taken: Optional[float] = None

        try:
            api_token = api_token or os.getenv("OPENAI_API_KEY") or os.getenv(
                "AZURE_OPENAI_API_KEY"
            )
            if not api_token:
                raise ValueError(
                    "Pass api_token or set OPENAI_API_KEY/AZURE_OPENAI_API_KEY."
                )
            if not self.llm_name:
                raise ValueError(
                    "Configure LLM_MODEL before making a chat completion request."
                )
            if not isinstance(context_prompt, Mapping):
                raise TypeError("context_prompt must be a mapping.")
            if "template" not in context_prompt or "prompt" not in context_prompt:
                raise ValueError("context_prompt must include 'template' and 'prompt'.")
            if max_tokens <= 0:
                raise ValueError("max_tokens must be greater than zero.")

            messages = _build_messages(
                context_prompt["template"], context_prompt["prompt"]
            )
            payload: Dict[str, Any] = {
                "model": self.llm_name,
                "messages": messages,
                "max_completion_tokens": max_tokens,
                "top_p": top_p,
            }
            if self.supports_temperature:
                payload["temperature"] = temperature
            if is_json_response is True:
                payload["response_format"] = {"type": "json_object"}
            elif is_json_response is not False:
                if not (
                    isinstance(is_json_response, type)
                    and issubclass(is_json_response, BaseModel)
                ):
                    raise TypeError(
                        "is_json_response must be a bool or a Pydantic model class."
                    )
                payload["response_format"] = {
                    "type": "json_schema",
                    "json_schema": {
                        "name": is_json_response.__name__,
                        "strict": True,
                        "schema": is_json_response.model_json_schema(),
                    },
                }
            if tools:
                payload["tools"] = list(tools)
            if reasoning_effort:
                payload["reasoning_effort"] = reasoning_effort
            request_config = payload

            call_payload = dict(payload)
            call_payload.pop("model")
            call_payload.pop("reasoning_effort", None)
            if is_json_response is True:
                call_payload["response_format"] = {"type": "json_object"}
            elif is_json_response is not False:
                call_payload["response_format"] = is_json_response

            if reasoning_effort:
                call_payload["reasoning_effort"] = reasoning_effort

            call_started_at = perf_counter()
            try:
                with self._client(api_token) as client:
                    if isinstance(is_json_response, type):
                        response = client.chat.completions.parse(
                            model=self.llm_name,
                            **call_payload,
                        )
                    else:
                        response = client.chat.completions.create(
                            model=self.llm_name,
                            **call_payload,
                        )
            finally:
                time_taken = perf_counter() - call_started_at

            response_data = response.model_dump(mode="json", warnings=False)
            if not response.choices:
                raise _InvalidModelResponseError(
                    "The model response contained no choices."
                )
            returned_message = response.choices[0].message
            message = returned_message.model_dump(mode="json", warnings=False)
            answer = returned_message.content or ""
            tool_calls = [
                tool_call.model_dump(mode="json")
                for tool_call in (returned_message.tool_calls or [])
            ]
            if isinstance(is_json_response, type):
                parsed = returned_message.parsed
                if parsed is None:
                    raise _InvalidModelResponseError(
                        "The model response could not be parsed into the requested schema."
                    )
                structured_output = parsed
                answer = parsed.model_dump(mode="json")
            if response.usage is not None:
                usage = response.usage.model_dump(mode="json")

        except (
            APIError,
            TypeError,
            ValueError,
        ) as error:
            error_details = classify_llm_error(error)
            exception = f"LLM invocation failed: {error_details.category.value}"
            if error_details.http_status_code is not None:
                exception += f" (HTTP {error_details.http_status_code})"
            logger.error("%s: %s", exception, error_details.message)

        return TransformerOutput(
            answer=answer,
            tool_calls=tool_calls,
            code=code,
            message=message,
            exception=exception,
            response=response_data,
            usage=usage,
            context=context_prompt,
            config=request_config,
            rate_limits=rate_limits,
            error_type=error_details.error_type if error_details else "",
            http_status_code=(
                error_details.http_status_code if error_details else None
            ),
            error_details=error_details,
            structured_output=structured_output,
            time_taken=time_taken,
        )

    def stream(
        self,
        context_prompt: Mapping[str, Any],
        max_tokens: int,
        api_token: Optional[str] = None,
        reasoning_effort: Optional[str] = None,
        temperature: float = 0,
        top_p: float = 1,
    ) -> Iterator[str]:
        """Yield answer text deltas as the model produces them.

        Raises ``RuntimeError`` with a normalised category on failure so the
        API layer can report it without leaking provider details.
        """
        api_token = api_token or os.getenv("OPENAI_API_KEY") or os.getenv(
            "AZURE_OPENAI_API_KEY"
        )
        if not api_token:
            raise RuntimeError("LLM invocation failed: authentication (no API key configured)")
        messages = _build_messages(context_prompt["template"], context_prompt["prompt"])
        payload: Dict[str, Any] = {
            "model": self.llm_name,
            "messages": messages,
            "max_completion_tokens": max_tokens,
            "top_p": top_p,
            "stream": True,
        }
        if self.supports_temperature:
            payload["temperature"] = temperature
        if reasoning_effort:
            payload["reasoning_effort"] = reasoning_effort
        try:
            with self._client(api_token) as client:
                for chunk in client.chat.completions.create(**payload):
                    if not chunk.choices:
                        continue
                    delta = chunk.choices[0].delta
                    if delta is not None and delta.content:
                        yield delta.content
        except (APIError, TypeError, ValueError) as error:
            details = classify_llm_error(error)
            message = f"LLM invocation failed: {details.category.value}"
            if details.http_status_code is not None:
                message += f" (HTTP {details.http_status_code})"
            logger.error("%s: %s", message, details.message)
            raise RuntimeError(message) from error

class GptImagePost(Gpt):
    """Invoke the image-generation and image-editing API."""

    def generate_image(
        self,
        prompt: str,
        api_token: Optional[str] = None,
        size: str = "768x1024",
        quality: str = "low",
    ) -> "TransformerOutput":
        """Generate an image from text and optionally save it to a file."""
        response_data: Any = None
        image_bytes: Optional[bytes] = None
        usage: Dict[str, Any] = {}
        error_details: Optional[LLMErrorDetails] = None
        exception = ""
        rate_limits: Dict[str, str] = {}
        time_taken: Optional[float] = None
        request_config: Dict[str, Any] = {
            "model": self.llm_name,
            "size": size,
            "quality": quality,
        }

        try:
            api_token = (
                api_token
                or os.getenv("OPENAI_API_KEY")
                or os.getenv("AZURE_OPENAI_API_KEY")
            )
            if not api_token:
                raise ValueError(
                    "Pass api_token or set the OPENAI_API_KEY environment variable."
                )
            if not isinstance(prompt, str) or not prompt.strip():
                raise ValueError("prompt must not be empty.")
            if not self.llm_name:
                raise ValueError("An image model must be configured.")

            call_started_at = perf_counter()
            try:
                with self._client(api_token) as client:
                    response = client.images.generate(
                        model=self.llm_name,
                        prompt=prompt,
                        size=size,
                        quality=quality,
                    )
            finally:
                time_taken = perf_counter() - call_started_at

            response_data = response.model_dump(mode="json")
            if response.usage is not None:
                usage = response.usage.model_dump(mode="json")
            if not response.data or not isinstance(response.data[0].b64_json, str):
                raise _InvalidModelResponseError(
                    "The image API response did not contain base64 image data."
                )
            try:
                image_bytes = base64.b64decode(
                    response.data[0].b64_json,
                    validate=True,
                )
            except (ValueError, binascii.Error) as error:
                raise _InvalidModelResponseError(
                    "The image API returned invalid base64 image data."
                ) from error

        except (
            OSError,
            APIError,
            TypeError,
            ValueError,
        ) as error:
            error_details = classify_llm_error(error)
            exception = f"Image generation failed: {error_details.category.value}"
            if error_details.http_status_code is not None:
                exception += f" (HTTP {error_details.http_status_code})"
            logger.error("%s: %s", exception, error_details.message)

        return TransformerOutput(
            answer="",
            tool_calls=[],
            code="",
            message=None,
            exception=exception,
            response=response_data,
            usage=usage,
            context={"prompt": prompt},
            config=request_config,
            rate_limits=rate_limits,
            error_type=error_details.error_type if error_details else "",
            http_status_code=(
                error_details.http_status_code if error_details else None
            ),
            error_details=error_details,
            image_bytes=image_bytes,
            time_taken=time_taken,
        )

    def forward_images(
        self,
        images: Sequence[Union[str, os.PathLike[str], BinaryIO]],
        prompt: str,
        api_token: Optional[str] = None,
        size: str = "768x1024",
        quality: str = "low",
    ) -> "TransformerOutput":
        """Forward one or more images to the image-edit model.

        ``images`` accepts filesystem paths or already-open binary file objects.
        Files opened by this method are closed before it returns; caller-owned
        file objects remain open.
        """
        response_data: Any = None
        image_bytes: Optional[bytes] = None
        usage: Dict[str, Any] = {}
        error_details: Optional[LLMErrorDetails] = None
        exception = ""
        rate_limits: Dict[str, str] = {}
        time_taken: Optional[float] = None
        request_config: Dict[str, Any] = {
            "model": self.llm_name,
            "size": size,
            "quality": quality,
        }

        try:
            api_token = (
                api_token
                or os.getenv("OPENAI_API_KEY")
                or os.getenv("AZURE_OPENAI_API_KEY")
            )
            if not api_token:
                raise ValueError(
                    "Pass api_token or set the OPENAI_API_KEY environment variable."
                )
            if not isinstance(images, Sequence) or isinstance(images, (str, bytes)):
                raise TypeError("images must be a sequence of image paths or files.")
            if not images:
                raise ValueError("At least one image must be provided.")
            request_config["image_count"] = len(images)
            if not isinstance(prompt, str) or not prompt.strip():
                raise ValueError("prompt must not be empty.")
            if not self.llm_name:
                raise ValueError("An image model must be configured.")

            with ExitStack() as stack:
                uploads: List[Any] = []
                for image in images:
                    if isinstance(image, (str, os.PathLike)):
                        path = Path(image)
                        uploads.append(stack.enter_context(path.open("rb")))
                    else:
                        uploads.append(image)

                call_started_at = perf_counter()
                try:
                    with self._client(api_token) as client:
                        response = client.images.edit(
                            model=self.llm_name,
                            image=uploads,
                            prompt=prompt,
                            size=size,
                            quality=quality,
                        )
                finally:
                    time_taken = perf_counter() - call_started_at

            response_data = response.model_dump(mode="json")
            if response.usage is not None:
                usage = response.usage.model_dump(mode="json")
            if not response.data or not isinstance(response.data[0].b64_json, str):
                raise _InvalidModelResponseError(
                    "The image API response did not contain base64 image data."
                )
            try:
                image_bytes = base64.b64decode(
                    response.data[0].b64_json,
                    validate=True,
                )
            except (ValueError, binascii.Error) as error:
                raise _InvalidModelResponseError(
                    "The image API returned invalid base64 image data."
                ) from error

        except (
            OSError,
            APIError,
            TypeError,
            ValueError,
        ) as error:
            error_details = classify_llm_error(error)
            exception = f"Image generation failed: {error_details.category.value}"
            if error_details.http_status_code is not None:
                exception += f" (HTTP {error_details.http_status_code})"
            logger.error("%s: %s", exception, error_details.message)

        return TransformerOutput(
            answer="",
            tool_calls=[],
            code="",
            message=None,
            exception=exception,
            response=response_data,
            usage=usage,
            context={"prompt": prompt},
            config=request_config,
            rate_limits=rate_limits,
            error_type=error_details.error_type if error_details else "",
            http_status_code=(
                error_details.http_status_code if error_details else None
            ),
            error_details=error_details,
            image_bytes=image_bytes,
            time_taken=time_taken,
        )


class Gpt6Luna(GptPost):
    """Configured text-generation client, including models with vision support.

    Image inputs for analysis can be included in ``context_prompt["prompt"]``
    as OpenAI-compatible multimodal message content.
    """

    supports_temperature = False

    def __init__(self) -> None:
        super().__init__(
            llm_name=os.getenv("LLM_MODEL", "gpt-6-luna"),
            api_version=os.getenv("LLM_API_VERSION", "v1"),
            api_base=(
                os.getenv("LLM_GATEWAY_BASE_URL")
                or os.getenv("OPENAI_BASE_URL")
                or "https://api.openai.com/v1"
            ),
        )

class GptImage25Flare(GptImagePost):
    """Configured GPT Image 2.5 Flare image-generation/editing client."""

    def __init__(self) -> None:
        super().__init__(
            llm_name="gpt-image-2.5-flare",
            api_version=os.getenv("LLM_API_VERSION", "v1"),
            api_base=(
                os.getenv("LLM_GATEWAY_BASE_URL")
                or os.getenv("OPENAI_BASE_URL")
                or "https://api.openai.com/v1"
            ),
        )


def _build_messages(template: Any, prompt: Any) -> List[Dict[str, Any]]:
    messages: List[Dict[str, Any]] = []
    if template:
        if isinstance(template, str):
            messages.append({"role": "system", "content": template})
        elif isinstance(template, Mapping) or hasattr(template, "type"):
            messages.append(_convert_message(template))
        else:
            raise TypeError("context_prompt['template'] must be text or a message.")

    if isinstance(prompt, list):
        for item in prompt:
            if isinstance(item, Mapping) or hasattr(item, "type"):
                messages.append(_convert_message(item))
            else:
                raise TypeError(
                    "Items in context_prompt['prompt'] must be messages or mappings."
                )
    elif isinstance(prompt, Mapping) or hasattr(prompt, "type"):
        messages.append(_convert_message(prompt))
    elif isinstance(prompt, str):
        messages.append({"role": "user", "content": prompt})
    else:
        raise TypeError(
            "context_prompt['prompt'] must be text, a message, or a list of messages."
        )

    return messages


def _convert_message(message: Any) -> Dict[str, Any]:
    if isinstance(message, Mapping):
        return dict(message)

    role_by_type = {
        "human": "user",
        "ai": "assistant",
        "system": "system",
        "tool": "tool",
        "function": "function",
    }
    role = role_by_type.get(message.type)
    if role is None:
        raise ValueError(f"Unsupported LangChain message type: {message.type}")

    converted: Dict[str, Any] = {"role": role, "content": message.content}
    name = getattr(message, "name", None)
    if name:
        converted["name"] = name
    if message.type == "tool" and getattr(message, "tool_call_id", None):
        converted["tool_call_id"] = message.tool_call_id
    converted.update(getattr(message, "additional_kwargs", {}))
    return converted


class TransformerOutput:
    """Container for model response data and normalized request errors."""

    def __init__(
        self,
        answer: Any,
        tool_calls: Any = None,
        code: str = "",
        message: Any = None,
        exception: str = "",
        response: Any = None,
        usage: Optional[Mapping[str, Any]] = None,
        context: Any = None,
        config: Optional[Mapping[str, Any]] = None,
        rate_limits: Optional[Mapping[str, str]] = None,
        error_type: str = "",
        http_status_code: Optional[int] = None,
        error_details: Optional[LLMErrorDetails] = None,
        image_bytes: Optional[bytes] = None,
        structured_output: Optional[BaseModel] = None,
        time_taken: Optional[float] = None,
    ) -> None:
        self.answer = answer
        self.tool_calls = tool_calls if tool_calls is not None else []
        self.code = code
        self.message = message
        self.exception = exception
        self.response = response
        self.usage = dict(usage or {})
        self.context = context
        self.config = dict(config or {})
        self.rate_limits = dict(rate_limits or {})
        self.error_type = error_type
        self.http_status_code = http_status_code
        self.error_details = error_details
        self.image_bytes = image_bytes
        self.structured_output = structured_output
        self.time_taken = time_taken

    def get_answer(self) -> str:
        return str(self.answer)

    def get_tool_calls(self) -> Any:
        return self.tool_calls

    def get_rate_limits(self) -> Dict[str, str]:
        return self.rate_limits

    def get_image_bytes(self) -> Optional[bytes]:
        return self.image_bytes

    def get_structured_output(self) -> Optional[BaseModel]:
        return self.structured_output

    def get_time_taken(self) -> Optional[float]:
        """Return the model request duration in seconds, if one was attempted."""
        return self.time_taken
