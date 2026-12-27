"""Five Gates evaluator: pass/fail scoring of documents and AI output.

Gates: Authenticity, Relevance, Context, Timeliness, Verification.
Every gate returns PASS or FAIL with reasons. A document certifies only
when all five gates pass AND a human and an AI reviewer have both signed
(dual sign-off; the producer never certifies its own work).
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import date, datetime

GATES = ("authenticity", "relevance", "context", "timeliness", "verification")
_URL = re.compile(r"https?://[^\s)\]]+")
_CITATION = re.compile(r"\[\d+\]|\(source:[^)]+\)", re.I)


def fingerprint(text: str) -> str:
    """SHA-256 provenance fingerprint of the exact evaluated text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass
class GateResult:
    gate: str
    passed: bool
    reasons: list[str] = field(default_factory=list)


@dataclass
class Evaluation:
    title: str
    fingerprint: str
    results: list[GateResult]
    evaluated_on: str

    @property
    def all_gates_pass(self) -> bool:
        return all(r.passed for r in self.results)

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "sha256": self.fingerprint,
            "evaluated_on": self.evaluated_on,
            "all_gates_pass": self.all_gates_pass,
            "gates": [
                {"gate": r.gate, "result": "PASS" if r.passed else "FAIL",
                 "reasons": r.reasons}
                for r in self.results
            ],
        }


def _authenticity(doc: dict) -> GateResult:
    reasons, ok = [], True
    if not doc.get("author"):
        ok = False; reasons.append("no named author")
    origin = doc.get("origin", "")
    if origin not in ("human", "ai-assisted", "ai-generated"):
        ok = False; reasons.append(f"origin not declared (got {origin!r})")
    if origin != "human" and not doc.get("ai_disclosure"):
        ok = False; reasons.append("AI involvement not disclosed")
    if ok:
        reasons.append(f"author named; origin declared as {origin}")
    return GateResult("authenticity", ok, reasons)


def _relevance(doc: dict) -> GateResult:
    purpose = (doc.get("purpose") or "").strip()
    keywords = [k.lower() for k in doc.get("keywords", [])]
    text = doc.get("text", "").lower()
    if not purpose:
        return GateResult("relevance", False, ["no stated purpose"])
    if not keywords:
        return GateResult("relevance", False, ["no purpose keywords to check against"])
    hits = [k for k in keywords if k in text]
    ratio = len(hits) / len(keywords)
    ok = ratio >= 0.5
    return GateResult("relevance", ok,
                      [f"{len(hits)}/{len(keywords)} purpose keywords present "
                       f"({', '.join(hits) or 'none'})"])


def _context(doc: dict) -> GateResult:
    reasons, ok = [], True
    if len(doc.get("text", "").split()) < 40:
        ok = False; reasons.append("body under 40 words: insufficient context")
    for field_name in ("audience", "scope"):
        if not doc.get(field_name):
            ok = False; reasons.append(f"missing {field_name}")
    if ok:
        reasons.append("audience and scope stated; body carries context")
    return GateResult("context", ok, reasons)


def _timeliness(doc: dict, today: date) -> GateResult:
    raw = doc.get("date")
    if not raw:
        return GateResult("timeliness", False, ["no document date"])
    try:
        doc_date = datetime.strptime(raw, "%Y-%m-%d").date()
    except ValueError:
        return GateResult("timeliness", False, [f"unparseable date {raw!r}"])
    max_age = int(doc.get("max_age_days", 365))
    age = (today - doc_date).days
    if age < 0:
        return GateResult("timeliness", False, ["document dated in the future"])
    ok = age <= max_age
    return GateResult("timeliness", ok,
                      [f"dated {raw}, {age} days old (limit {max_age})"])


def _verification(doc: dict) -> GateResult:
    text = doc.get("text", "")
    sources = _URL.findall(text) + _CITATION.findall(text)
    claims = len(re.findall(r"\b\d+(?:\.\d+)?\s?%", text))
    if claims and not sources:
        return GateResult("verification", False,
                          [f"{claims} numeric claim(s), no sources cited"])
    if not sources:
        return GateResult("verification", False, ["no sources cited"])
    return GateResult("verification", True,
                      [f"{len(sources)} source reference(s) present"])


def evaluate(doc: dict, today: date | None = None) -> Evaluation:
    today = today or date.today()
    results = [
        _authenticity(doc), _relevance(doc), _context(doc),
        _timeliness(doc, today), _verification(doc),
    ]
    return Evaluation(
        title=doc.get("title", "untitled"),
        fingerprint=fingerprint(doc.get("text", "")),
        results=results,
        evaluated_on=today.isoformat(),
    )


@dataclass
class Certification:
    """Dual sign-off record bound to the evaluated fingerprint."""
    evaluation: Evaluation
    producer: str
    ai_signer: str | None = None
    human_signer: str | None = None

    def sign_ai(self, signer: str) -> None:
        if signer == self.producer:
            raise ValueError("producer never certifies its own work")
        self.ai_signer = signer

    def sign_human(self, signer: str) -> None:
        if signer == self.producer:
            raise ValueError("producer never certifies its own work")
        self.human_signer = signer

    @property
    def certified(self) -> bool:
        return bool(self.evaluation.all_gates_pass
                    and self.ai_signer and self.human_signer)

    def to_dict(self) -> dict:
        d = self.evaluation.to_dict()
        d.update({"producer": self.producer, "ai_signer": self.ai_signer,
                  "human_signer": self.human_signer,
                  "certified": self.certified})
        return d


def main(argv: list[str] | None = None) -> int:
    import argparse, sys
    p = argparse.ArgumentParser(prog="five-gates",
                                description="Evaluate a document JSON against the Five Gates.")
    p.add_argument("path", help="JSON file with title/author/origin/date/purpose/keywords/audience/scope/text")
    args = p.parse_args(argv)
    with open(args.path, encoding="utf-8") as fh:
        doc = json.load(fh)
    ev = evaluate(doc)
    print(json.dumps(ev.to_dict(), indent=2))
    return 0 if ev.all_gates_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
