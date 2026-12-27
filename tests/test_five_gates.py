import json
import unittest
from datetime import date
from pathlib import Path

from five_gates import Certification, evaluate, fingerprint

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
TODAY = date(2026, 12, 27)


def load(name):
    return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))


class FiveGatesTest(unittest.TestCase):
    def test_good_document_passes_all_gates(self):
        ev = evaluate(load("good-document.json"), today=TODAY)
        self.assertTrue(ev.all_gates_pass, ev.to_dict())

    def test_flawed_document_fails_with_reasons(self):
        ev = evaluate(load("flawed-document.json"), today=TODAY)
        self.assertFalse(ev.all_gates_pass)
        failed = {r.gate for r in ev.results if not r.passed}
        self.assertEqual(failed, {"authenticity", "relevance", "context",
                                  "timeliness", "verification"})
        for r in ev.results:
            self.assertTrue(r.reasons)

    def test_fingerprint_is_sha256_of_text(self):
        self.assertEqual(len(fingerprint("abc")), 64)
        self.assertNotEqual(fingerprint("abc"), fingerprint("abd"))

    def test_stale_document_fails_timeliness(self):
        doc = load("good-document.json")
        doc["date"] = "2020-01-01"
        ev = evaluate(doc, today=TODAY)
        gate = next(r for r in ev.results if r.gate == "timeliness")
        self.assertFalse(gate.passed)

    def test_dual_signoff_required_and_producer_barred(self):
        ev = evaluate(load("good-document.json"), today=TODAY)
        cert = Certification(ev, producer="producer-ai")
        self.assertFalse(cert.certified)
        with self.assertRaises(ValueError):
            cert.sign_ai("producer-ai")
        cert.sign_ai("reviewer-ai")
        self.assertFalse(cert.certified)  # human signature still missing
        cert.sign_human("david-charles-bourassa")
        self.assertTrue(cert.certified)


if __name__ == "__main__":
    unittest.main()
