# Changelog: the Production-Complete standard

Each version of `RUBRIC.md` and `EVIDENCE-FORMAT.md`. Review records name the version they were checked against. Check IDs never change meaning; a check that changes gets a new version here.

## 1.0 (October 2026)

First public version.

- Universal checks U1 to U5; capstone checks S1 to S12; change test C1; admission checks A1 to A9; Module 0 checks M0.1 to M0.9.
- "Decline" defined per product shape: `qa`, `classify`, `extract`, `generate`, `act`, `other`.
- Gold set: 25+ cases, 10+ decline, 3+ runs, registered by hash before the first run, append-only after.
- Every stated number (pass rate, latency, cost) recomputed from raw files.
- Failure write-ups name the stage that failed.
- Any LLM judge validated against the submitter's own labels.
- Spend caps cover idle infrastructure; training data kept apart from the gold set.
- Internal tools reviewed as public twins.
- `tools/forge_check.py` checks the mechanical half and never executes the repo's code. Every result is a single line, so text from a checked repo cannot inject CI commands.
