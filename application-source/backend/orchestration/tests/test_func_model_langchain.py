import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from agentic.func_model_langchain import Gpt6Luna, GptPost


class GptPostTests(unittest.TestCase):
    def _invoke(self, model):
        returned_message = SimpleNamespace(
            content="ok",
            tool_calls=[],
            model_dump=lambda **kwargs: {"content": "ok"},
        )
        response = SimpleNamespace(
            choices=[SimpleNamespace(message=returned_message)],
            usage=None,
            model_dump=lambda **kwargs: {},
        )
        client = MagicMock()
        client.__enter__.return_value = client
        client.chat.completions.create.return_value = response

        with patch.object(model, "_client", return_value=client):
            result = model.forward(
                context_prompt={"template": "", "prompt": "hello"},
                max_tokens=17,
                temperature=0,
                top_p=1,
                api_token="test-token",
            )

        return result, client.chat.completions.create.call_args.kwargs

    def test_gpt6_luna_uses_supported_parameters(self):
        model = Gpt6Luna()
        result, call_kwargs = self._invoke(model)

        self.assertEqual(result.answer, "ok")
        self.assertEqual(call_kwargs["max_completion_tokens"], 17)
        self.assertNotIn("max_tokens", call_kwargs)
        self.assertNotIn("temperature", call_kwargs)

    def test_temperature_is_sent_for_models_that_support_it(self):
        model = GptPost(
            llm_name="temperature-capable-model",
            api_version="v1",
            api_base="https://api.openai.com/v1",
        )
        _, call_kwargs = self._invoke(model)

        self.assertEqual(call_kwargs["temperature"], 0)


if __name__ == "__main__":
    unittest.main()
