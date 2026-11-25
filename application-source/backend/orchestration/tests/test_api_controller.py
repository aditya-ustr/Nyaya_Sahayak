import unittest
from types import SimpleNamespace
from unittest.mock import Mock, PropertyMock, patch

from fastapi.testclient import TestClient

import app
from orchestration.controller.flow_controller import FlowController


class ApiControllerTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app.app)

    def test_legal_chat_endpoint_splits_history_and_latest_query(self):
        flow = SimpleNamespace(
            graph=SimpleNamespace(
                invoke=Mock(
                    return_value={
                        "answer": "Legal response",
                        "usage": {"total_tokens": 7},
                        "time_taken": 0.2,
                    }
                )
            )
        )
        messages = [
            {"role": "user", "content": "What is BNS?"},
            {"role": "assistant", "content": "It replaced the IPC."},
            {"role": "user", "content": "When did it start?"},
        ]

        with patch.object(
            FlowController,
            "legal_chat_flow",
            new_callable=PropertyMock,
            return_value=flow,
        ):
            response = self.client.post("/flows/chat", json={"messages": messages})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["answer"], "Legal response")
        flow.graph.invoke.assert_called_once_with(
            {"query": "When did it start?", "history": messages[:-1]}
        )

    def test_legal_chat_endpoint_rejects_trailing_assistant_message(self):
        response = self.client.post(
            "/flows/chat",
            json={"messages": [{"role": "assistant", "content": "Hello"}]},
        )

        self.assertEqual(response.status_code, 400)
