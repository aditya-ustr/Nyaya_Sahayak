import json
import os
import tempfile
import unittest
from datetime import date, timedelta
from unittest.mock import patch

# Use a throwaway database for these tests.
_TMP = tempfile.mkdtemp()
os.environ["NYAY_DB_PATH"] = os.path.join(_TMP, "test.db")

from fastapi.testclient import TestClient  # noqa: E402

import app  # noqa: E402
from orchestration.service import court_service, readiness_service  # noqa: E402
from orchestration.storage import database  # noqa: E402

database.DB_PATH = database.Path(os.environ["NYAY_DB_PATH"])


def _sse_events(text):
    events = []
    for block in text.split("\n\n"):
        if not block.strip():
            continue
        name = block.split("\n", 1)[0].removeprefix("event: ")
        data = json.loads(block.split("data: ", 1)[1])
        events.append((name, data))
    return events


class ReadinessTests(unittest.TestCase):
    def test_complete_file_scores_ready_with_low_risk(self):
        rule = next(c for c in readiness_service.case_types() if c["id"] == "cheque_bounce")
        docs = [d["id"] for d in rule["documents"] if not d.get("conditional")]
        checks = [c["id"] for c in readiness_service.procedural_checks()]
        result = readiness_service.assess("cheque_bounce", docs, procedural_done=checks)
        self.assertEqual(result["grade"], "Ready")
        self.assertEqual(result["adjournment_risk"]["level"], "low")

    def test_missing_critical_documents_and_late_notice(self):
        result = readiness_service.assess(
            "cheque_bounce", ["original_cheque"],
            dates={"memo_date": "2026-01-01", "notice_date": "2026-03-01"}, prior_adjournments=3,
        )
        self.assertLess(result["score"], 40)
        self.assertEqual(result["adjournment_risk"]["level"], "high")
        self.assertIn("return_memo", [d["id"] for d in result["missing_critical"]])
        notice = next(c for c in result["date_checks"] if c["id"] == "notice_within_30")
        self.assertEqual(notice["status"], "fail")
        self.assertTrue(result["adjournment_risk"]["factors"])

    def test_unknown_case_type(self):
        with self.assertRaises(ValueError):
            readiness_service.assess("nope", [])


class CourtServiceTests(unittest.TestCase):
    def test_create_update_dashboard_and_delete(self):
        soon = (date.today() + timedelta(days=3)).isoformat()
        case = court_service.create_case({"title": "Test v. Case", "case_type": "consumer_complaint", "next_hearing": soon})
        self.assertIsNotNone(case["readiness_score"])
        updated = court_service.update_case(case["id"], {"documents_present": ["complaint", "affidavit"], "stage": "Evidence"})
        self.assertGreater(updated["readiness_score"], case["readiness_score"])
        dash = court_service.dashboard()
        self.assertGreaterEqual(dash["totals"]["hearings_next_30"], 1)
        self.assertTrue(court_service.delete_case(case["id"]))

    def test_sample_seed_is_labelled_and_removable(self):
        inserted = court_service.seed_samples(count=5)
        self.assertEqual(inserted, 5)
        self.assertTrue(all(c["is_sample"] for c in court_service.list_cases() if c["title"].startswith("Sample")))
        self.assertEqual(court_service.clear_samples(), 5)


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app.app)

    def test_library_endpoints(self):
        acts = self.client.get("/api/library/acts").json()
        self.assertIn("bns_2023", [a["act_id"] for a in acts])
        section = self.client.get("/library/sections/ipc_1860:420").json()
        self.assertEqual(section["equivalents"]["replaced_by"][0]["target"]["id"], "bns_2023:318")
        self.assertEqual(self.client.get("/library/sections/nope:1").status_code, 404)
        search = self.client.get("/library/search", params={"q": "Article 21"}).json()
        self.assertEqual(search["results"][0]["id"], "constitution_1950:21")

    def test_converter_and_redaction(self):
        body = self.client.post("/mappings/extract", json={"text": "u/s 302 IPC, Aadhaar 2345 6789 0123"}).json()
        self.assertEqual(body["citations"][0]["equivalents"][0]["label"], "BNS 103")
        self.assertIn("privacy_notice", body)
        self.assertEqual(self.client.get("/mappings/convert", params={"act": "XYZ", "section": "1"}).status_code, 400)

    def test_document_upload_text(self):
        response = self.client.post(
            "/documents/extract",
            files={"file": ("note.txt", "Complaint u/s 138 NI Act dated 05/08/2026. PAN ABCPE1234F".encode(), "text/plain")},
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertNotIn("ABCPE1234F", body["text"])
        self.assertEqual(body["entities"]["citations"][0]["doc_id"], "ni_act_1881:138")

    @patch("agentic.framework_func.DialogFunc.get_key", return_value="token")
    @patch("agentic.func_model_langchain.Gpt6Luna.stream")
    def test_chat_stream_emits_sources_then_deltas(self, mock_stream, _key):
        mock_stream.return_value = iter(["Theft is punished under ", "BNS 303 [1]."])
        response = self.client.post("/flows/chat/stream", json={"messages": [{"role": "user", "content": "punishment for theft?"}]})
        events = _sse_events(response.text)
        self.assertEqual(events[0][0], "sources")
        self.assertTrue(events[0][1])
        self.assertEqual("".join(d["text"] for e, d in events if e == "delta"), "Theft is punished under BNS 303 [1].")
        self.assertEqual(events[-1][0], "done")
        prompt = mock_stream.call_args.kwargs["context_prompt"]
        self.assertIn("SOURCES:", prompt["template"])

    @patch("agentic.framework_func.DialogFunc.get_key", return_value="token")
    @patch("agentic.func_model_langchain.Gpt6Luna.forward")
    def test_llm_failure_returns_503(self, mock_forward, _key):
        from types import SimpleNamespace

        mock_forward.return_value = SimpleNamespace(exception="LLM invocation failed: rate_limit (HTTP 429)", answer="", usage={}, time_taken=0)
        response = self.client.post("/assistant/analyze", json={"description": "My landlord will not return my deposit."})
        self.assertEqual(response.status_code, 503)
        self.assertIn("busy", response.json()["detail"])

    @patch("agentic.framework_func.DialogFunc.get_key", return_value="token")
    @patch("agentic.func_model_langchain.Gpt6Luna.forward")
    def test_analysis_drops_ungrounded_references(self, mock_forward, _key):
        from types import SimpleNamespace

        analysis = {
            "case_type": "Cheque bounce", "area_of_law": "Banking", "summary": "s", "urgency": "high", "urgency_reason": "r",
            "applicable_laws": [{"source_id": 1, "point": "grounded"}, {"source_id": 99, "point": "invented"}],
            "constitutional_provisions": [], "rights": [], "steps": [], "documents_required": [], "where_to_file": "",
            "time_limits": [], "helplines": [], "questions_for_lawyer": [], "readiness_case_type": "made_up",
            "confidence": 140, "caveats": [],
        }
        mock_forward.return_value = SimpleNamespace(exception="", answer=analysis, usage={}, time_taken=0.1)
        body = self.client.post("/assistant/analyze", json={"description": "My cheque bounced for insufficient funds."}).json()
        laws = body["analysis"]["applicable_laws"]
        self.assertEqual([l["point"] for l in laws], ["grounded"])
        self.assertIn("source", laws[0])
        self.assertEqual(body["analysis"]["readiness_case_type"], "none")
        self.assertEqual(body["analysis"]["confidence"], 100)


if __name__ == "__main__":
    unittest.main()
