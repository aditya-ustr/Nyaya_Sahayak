import unittest

from knowledge.citations import convert_citations, extract_citations, extract_entities
from knowledge.corpus import LawCorpus
from knowledge.retriever import Retriever
from orchestration.security.privacy import redact


class CorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus = LawCorpus.get()

    def test_corpus_loads_all_acts_cases_and_mappings(self):
        stats = self.corpus.stats()
        self.assertGreaterEqual(stats["acts"], 33)
        self.assertGreater(stats["sections"], 5000)
        self.assertGreater(stats["cases"], 60)
        self.assertGreater(stats["mappings"], 1200)

    def test_every_case_and_rule_reference_resolves(self):
        for doc in self.corpus.by_act["cases"]:
            for provision in doc.extra["provisions"]:
                self.assertIn(provision, self.corpus.docs, f"{doc.id} -> {provision}")
            for rel in doc.extra["relations"]:
                if rel.get("case"):
                    self.assertIn(f"case:{rel['case']}", self.corpus.docs)
        for case_type in self.corpus.readiness_rules["case_types"]:
            for ref in case_type["law"]:
                self.assertIn(ref, self.corpus.docs)

    def test_old_to_new_and_reverse_conversion(self):
        self.assertEqual(self.corpus.convert("IPC", "420")["results"][0]["new"], "BNS 318")
        self.assertEqual(self.corpus.convert("IPC", "302")["results"][0]["new"], "BNS 103")
        self.assertEqual(self.corpus.convert("CrPC", "438")["results"][0]["new"], "BNSS 482")
        reverse = self.corpus.convert("BNS", "103")
        self.assertEqual(reverse["direction"], "new_to_old")
        self.assertIn("IPC 302", [r["old"] for r in reverse["results"]])

    def test_corrected_mappings(self):
        sedition = self.corpus.convert("IPC", "124A")["results"]
        self.assertEqual(sedition[0]["new"], "BNS 152")
        self.assertTrue(sedition[0]["corrected"])
        self.assertIsNone(self.corpus.convert("IPC", "377")["results"][0]["new"])
        self.assertEqual(self.corpus.convert("CrPC", "439")["results"][0]["new"], "BNSS 483")

    def test_case_relations_include_reverse_edges(self):
        detail = self.corpus.case_detail("adm-jabalpur-1976")
        self.assertIn(("overruled_by", "puttaswamy-2017"), {(r["type"], r.get("case")) for r in detail["relations"]})
        puttaswamy = self.corpus.case_detail("puttaswamy-2017")
        self.assertTrue(any(r["type"] == "overrules" for r in puttaswamy["relations"]))


class CitationTests(unittest.TestCase):
    def test_section_lists_and_act_aliases(self):
        found = extract_citations("booked under Sections 323, 504 and 506 of the IPC and Section 66D IT Act")
        self.assertEqual([(c["act_short"], c["section"]) for c in found],
                         [("IPC", "323"), ("IPC", "504"), ("IPC", "506"), ("IT Act", "66D")])

    def test_slash_notation_articles_and_act_first(self):
        found = {(c["act_short"], c["section"]) for c in extract_citations("u/s 302/34 IPC; Article 21; BNS 103; s. 138 NI Act")}
        self.assertTrue({("IPC", "302"), ("IPC", "34"), ("Constitution", "21"), ("BNS", "103"), ("NI Act", "138")} <= found)

    def test_years_are_not_sections(self):
        self.assertEqual(extract_citations("In 2023 the IPC was replaced"), [])

    def test_entities(self):
        entities = extract_entities("FIR No. 245/2023 at P.S. Karol Bagh on 12/03/2023 for Rs. 2,50,000 and ₹5 lakh")
        self.assertEqual(entities["fir_numbers"], ["245/2023"])
        self.assertEqual(entities["dates"][0]["date"], "2023-03-12")
        self.assertEqual([a["value"] for a in entities["amounts"]], [250000.0, 500000.0])

    def test_convert_citations_attaches_new_equivalents(self):
        converted = convert_citations("charged u/s 420 IPC")
        self.assertEqual(converted[0]["equivalents"][0]["label"], "BNS 318")


class PrivacyTests(unittest.TestCase):
    def test_redacts_sensitive_ids(self):
        result = redact("Aadhaar 2345 6789 0123, PAN ABCPE1234F, card 4111 1111 1111 1111, SSN 123-45-6789, passport no: K1234567")
        self.assertNotIn("2345 6789 0123", result.text)
        self.assertNotIn("ABCPE1234F", result.text)
        self.assertNotIn("4111", result.text)
        self.assertNotIn("K1234567", result.text)
        self.assertEqual(set(result.found), {"Aadhaar number", "PAN", "card number", "SSN", "passport number"})

    def test_keeps_legal_numbers(self):
        text = "FIR No. 245/2023 u/s 420 IPC, Rs. 2,50,000 on 12/03/2023, CC No. 4512/2024"
        result = redact(text)
        self.assertEqual(result.text, text)
        self.assertFalse(result.redacted)


class RetrieverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.retriever = Retriever.get()

    def ids(self, query, **kwargs):
        return [h.doc.id for h in self.retriever.search(query, limit=6, semantic=False, **kwargs)]

    def test_exact_citation_is_pinned_with_equivalent(self):
        ids = self.ids("Section 420 IPC")
        self.assertEqual(ids[:2], ["ipc_1860:420", "bns_2023:318"])

    def test_plain_language_queries(self):
        self.assertIn("bns_2023:303", self.ids("What is the punishment for theft?"))
        self.assertIn("bns_2023:101", self.ids("what is murder"))
        self.assertIn("hma_1955:13B", self.ids("divorce by mutual consent"))

    def test_hindi_and_hinglish(self):
        self.assertIn("bns_2023:303", self.ids("मेरा मोबाइल चोरी हो गया"))
        self.assertTrue(any("dowry" in i or i.startswith("dpa_1961") for i in self.ids("mujhe dahej ke liye pareshan kiya")))

    def test_repealed_excluded_by_default(self):
        self.assertFalse(any(i.startswith("ipc_1860") for i in self.ids("punishment for cheating")))


if __name__ == "__main__":
    unittest.main()
