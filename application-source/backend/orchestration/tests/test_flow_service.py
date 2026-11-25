import base64
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from agentic.agent_persona_langchain import LegalChatAgent
from agentic.framework_orchestrate import AgentOrchestrator
from agentic.func_model_langchain import GptImage25Flare
from orchestration.service.flow_service import LegalChatGraphFlow


class FlowServiceTests(unittest.TestCase):
    def test_agent_orchestrator_composes_legal_prompt_with_history(self):
        model_function = Mock(
            return_value=SimpleNamespace(
                exception="",
                answer="The BNS replaced the IPC.",
                usage={"prompt_tokens": 11, "completion_tokens": 7, "total_tokens": 18},
                time_taken=0.42,
            )
        )
        orchestrator = AgentOrchestrator(
            dailog_func=LegalChatAgent().prompt_func,
            format_func=lambda: False,
            dialog_max_tokens=128,
            gpt_func=model_function,
        )
        history = [
            {"role": "user", "content": "What is BNS?"},
            {"role": "assistant", "content": "A criminal code."},
        ]

        result = orchestrator.run_inference(
            user_query="What did it replace?",
            gpt_token="test-token",
            extra_inputs={"history": history},
        )

        self.assertEqual(result["answer"], "The BNS replaced the IPC.")
        self.assertEqual(result["usage"]["total_tokens"], 18)
        call = model_function.call_args.kwargs
        self.assertEqual(
            call["context_prompt"]["prompt"],
            history + [{"role": "user", "content": "What did it replace?"}],
        )
        self.assertIn("Nyay Sahayak", call["context_prompt"]["template"])
        self.assertEqual(call["max_tokens"], 128)
        self.assertEqual(call["api_token"], "test-token")

    @patch("agentic.framework_func.Gpt6Luna.forward")
    @patch("agentic.framework_func.DialogFunc.get_key", return_value="configured-token")
    def test_legal_chat_graph_returns_answer_and_metrics(self, _get_key, mock_forward):
        mock_forward.return_value = SimpleNamespace(
            exception="",
            answer="Section 103 BNS covers murder.",
            usage={"total_tokens": 9},
            time_taken=0.3,
        )

        result = LegalChatGraphFlow().graph.invoke(
            {"query": "Which section covers murder?", "history": []}
        )

        self.assertEqual(result["answer"], "Section 103 BNS covers murder.")
        self.assertEqual(result["usage"], {"total_tokens": 9})
        self.assertEqual(
            mock_forward.call_args.kwargs["api_token"], "configured-token"
        )

    def test_agent_orchestrator_routes_image_generation_separately(self):
        image_function = Mock(return_value="generated")
        orchestrator = AgentOrchestrator(image_func=image_function)

        result = orchestrator.run_image_generation(
            prompt="A blue circle",
            gpt_token="test-token",
        )

        self.assertEqual(result, "generated")
        image_function.assert_called_once_with(
            prompt="A blue circle",
            api_token="test-token",
            size="768x1024",
            quality="low",
        )

    def test_agent_orchestrator_routes_source_images_for_editing(self):
        image_function = Mock(return_value="edited")
        orchestrator = AgentOrchestrator(image_func=image_function)

        result = orchestrator.run_image_generation(
            prompt="Show this car racing.",
            gpt_token="test-token",
            images=["data/car.png"],
        )

        self.assertEqual(result, "edited")
        image_function.assert_called_once_with(
            prompt="Show this car racing.",
            api_token="test-token",
            size="768x1024",
            quality="low",
            images=["data/car.png"],
        )

    def test_image_generation_wrapper_uses_generate_endpoint(self):
        image_bytes = b"generated image bytes"
        response = SimpleNamespace(
            model_dump=Mock(return_value={"created": True}),
            usage=None,
            data=[
                SimpleNamespace(
                    b64_json=base64.b64encode(image_bytes).decode("ascii")
                )
            ],
        )
        client = Mock()
        client.__enter__ = Mock(return_value=client)
        client.__exit__ = Mock(return_value=False)
        client.images.generate.return_value = response

        with patch.object(GptImage25Flare, "_client", return_value=client):
            result = GptImage25Flare().generate_image(
                prompt="A simple blue circle",
                api_token="test-token",
            )

        self.assertEqual(result.get_image_bytes(), image_bytes)
        client.images.generate.assert_called_once_with(
            model="gpt-image-2.5-flare",
            prompt="A simple blue circle",
            size="768x1024",
            quality="low",
        )

    def test_image_edit_returns_image_bytes_without_writing_a_file(self):
        image_bytes = b"edited image bytes"
        response = SimpleNamespace(
            model_dump=Mock(return_value={"created": True}),
            usage=None,
            data=[
                SimpleNamespace(
                    b64_json=base64.b64encode(image_bytes).decode("ascii")
                )
            ],
        )
        client = Mock()
        client.__enter__ = Mock(return_value=client)
        client.__exit__ = Mock(return_value=False)
        client.images.edit.return_value = response

        with tempfile.TemporaryDirectory() as temporary_directory:
            output_path = Path(temporary_directory) / "output" / "nested" / "car.png"
            with patch.object(GptImage25Flare, "_client", return_value=client):
                result = GptImage25Flare().forward_images(
                    images=[BytesIO(b"source image")],
                    prompt="Put the car on a track",
                    api_token="test-token",
                )

            self.assertEqual(result.get_image_bytes(), image_bytes)
            self.assertFalse(output_path.exists())
        self.assertEqual(result.exception, "")
