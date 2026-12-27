# Data Integrity — Five Gates

**A pass/fail LLM/output evaluation framework: Authenticity, Relevance,
Context, Timeliness, Verification — with SHA-256 provenance and human+AI
dual sign-off.**

By David Charles Bourassa, Quantum Concepts LLC (Santa Fe, New Mexico).
Original ideas by David Charles Bourassa; AI used as a production tool under
his direction.

## Why

AI output ships faster than anyone can check it. The Five Gates turn
"looks fine" into five explicit, auditable decisions. Each gate returns
**PASS or FAIL with reasons** — never a blended score that hides which
check failed. A document certifies only when all five gates pass *and* an
AI reviewer and a human have both signed. The producer never certifies its
own work.

## The gates

| Gate | Question it answers |
|---|---|
| Authenticity | Is the author named, the origin declared, AI involvement disclosed? |
| Relevance | Does the body actually address its stated purpose? |
| Context | Are audience and scope stated, with enough body to judge? |
| Timeliness | Is it dated, and fresh enough for its purpose? |
| Verification | Are claims backed by cited sources? |

## Architecture

- `five_gates/evaluator.py` — the evaluator, `Certification` dual sign-off
  record, and CLI. Python standard library only.
- Every evaluation is bound to the **SHA-256 fingerprint** of the exact
  text evaluated; change one character and the fingerprint — and any
  certification — no longer matches.
- `examples/` — a passing document and a flawed one, so both paths are
  visible without writing code.

## Quickstart

```bash
python3 -m unittest discover -s tests                       # 5 tests
python3 -m five_gates.evaluator examples/good-document.json    # exit 0
python3 -m five_gates.evaluator examples/flawed-document.json  # exit 1
```

## Demo output (real run)

```json
{
  "title": "Agentic AI adoption brief",
  "sha256": "8edf75661b14679e3a9b00f36a9b683c6ebf8d2f5b4daa43329bb76042093207",
  "all_gates_pass": true,
  "gates": [
    {"gate": "authenticity", "result": "PASS",
     "reasons": ["author named; origin declared as ai-assisted"]},
    {"gate": "relevance", "result": "PASS",
     "reasons": ["3/3 purpose keywords present (agentic, evaluation, mcp)"]},
    {"gate": "context", "result": "PASS",
     "reasons": ["audience and scope stated; body carries context"]},
    {"gate": "timeliness", "result": "PASS",
     "reasons": ["dated 2026-12-20, 7 days old (limit 365)"]},
    {"gate": "verification", "result": "PASS",
     "reasons": ["2 source reference(s) present"]}
  ]
}
```

The flawed example fails all five gates, each with its reason — unnamed
author, undisclosed AI origin, off-purpose body, no date, numeric claims
with no sources.

## Evals

The test suite is the eval harness: golden passing/flawed documents,
staleness boundary, fingerprint sensitivity, and the dual sign-off rules
(producer barred, both signatures required). `Ran 5 tests … OK`. Gate
thresholds (keyword coverage ≥ 50%, minimum body length, max age) are
explicit constants in one file, meant to be tuned per deployment and
regression-tested against the golden set.

## Honest stage

Working prototype of the framework, pre-revenue. Checks are deterministic
and declaration/evidence-based — no forensic or C2PA analysis, no model
calls. That is deliberate: gates must be cheap, repeatable, and auditable
before they are clever. A companion core (Veritas Core v0.1) implements
the intake/certification record flow with an append-only audit trail.

## Roadmap

Model-assisted gate reviewers behind the same pass/fail contract, media
gate profiles (video first), and a certification registry where only
certified works enter the archive.

## Licence

© 2026 David Charles Bourassa and Quantum Concepts LLC. All rights reserved.
Published for portfolio review; no licence to use, copy, or distribute is
granted.
