# Review Kit

How one reviewer runs every review inside the time-box in `RUBRIC.md`. Public: students may read it, and should.

## Setup once

- `git`, `python3` 3.10+, `uv`, `node` 20+, [gitleaks](https://github.com/gitleaks/gitleaks) 8.x, and Docker (or Linux with `unshare`).
- The academy repo checked out, for `tools/forge_check.py`.
- Never use your own model key on student code. Use their capped key, or their `run.log`.
- Before the first real review: score `teardowns/` yourself and time one practice admission. If either blows the box, fix the rubric, not the box.

## Rules at the bench

- Start a timer. When it ends, anything unchecked fails as "could not verify."
- Run `forge_check.py` first. Its FAILs are the review's FAILs; spend your minutes on its HUMAN lines.
- Review at the submitted commit hash, not `main`.
- **Student code runs only in a container** (or a no-network namespace). Never `npm install` or `pytest` a stranger's repo on your own machine; install scripts run arbitrary code.
- One evidence line per failed check. No advice in the note; advice belongs in office hours.

## Commands

```bash
git clone <repo> r && cd r && git checkout <hash>
python3 <academy>/tools/forge_check.py admission .        # or intake / capstone [--url https://their.app]
```

**Install with network, test without it.** A test that secretly calls a real model fails here even when a key is set.

```bash
# Python
docker run --rm -v "$PWD":/w -w /w ghcr.io/astral-sh/uv:python3.12-bookworm-slim uv sync --locked
docker run --rm --network none -v "$PWD":/w -w /w ghcr.io/astral-sh/uv:python3.12-bookworm-slim uv run --offline pytest -q

# TypeScript
docker run --rm -v "$PWD":/w -w /w node:22-slim npm ci
docker run --rm --network none -v "$PWD":/w -w /w node:22-slim npm test

# Linux without Docker (tested): same idea, no network namespace
unshare -n env -u MODEL_API_KEY uv run --offline pytest -q
```

**Slow evals (capstone S2).** Use the review date as the seed; the same repo and seed give the same 10 cases on any machine.

```bash
python3 <academy>/tools/forge_check.py subset . --seed 2026-11-14
```

## Admission: 20 minutes, plus a 15-minute call

| Step | Time |
| --- | --- |
| `forge_check.py admission .` and read its output | 3 min |
| Install and run tests in a container (A4) | 5 min |
| Read `run()` and the error type (A3) | 4 min |
| Samples and schema against the named product (A5); failure modes about this data (A6) | 5 min |
| "Shipped before" (A8) | 1 min |
| Write the note | 2 min |

Decision: **admit pending A9**, **resubmit once** (one non-reject check failed), or **decline** (any reject item in `ADMISSION.md`).

**A9 change test, 15 minutes.** On a call, in their repo, any tools allowed. Pick one:

- Add a field to the schema that the product would plausibly need; update validation and tests.
- Make one value of an existing field force a typed error; prove it with a test.
- Cut the prompt's token count by a third without breaking the tests.

Pass: the change works and the tests prove it. You are watching whether they can drive their own code, not whether they type it.

## Module 0: 20 minutes

Run `forge_check.py intake .` first. Then read `docs/00-intake.md` once, start to finish, and judge its HUMAN lines:

| # | Fail if |
| --- | --- |
| U1 | The repo does not serve the job named. |
| M0.1 | More than one user type or job. |
| M0.2 | No concrete non-AI alternative, or no case where it is good enough. |
| M0.8 | First feature lacks one input, one schema, or a place in the product. |
| U4 | "Not allowed" items are specific in form but empty in substance. |

The script already failed: missing sections, template text left in place, no number in the metric or kill condition, fewer than three non-goals or decline cases, missing permission, more than half synthetic data.

## Capstone: 90 minutes

No `docs/review.md`, no review. Run in this order:

| Order | What | Time |
| --- | --- | --- |
| 1 | `forge_check.py capstone . --url <their url>`. Covers U3, U5, S2 counts, S3 hash, S4, S5, S6, S8, S10. | 5 min |
| 2 | S1: use the product as a stranger, from the README alone. Note any spending route missing from `routes.txt` (S8). | 15 min |
| 3 | S3: check the registration timestamp predates the first results commit. Then 3 of their cases rewritten in your words, plus 3 decline cases of your own. 4 of 6 right. | 15 min |
| 4 | S2: rerun the eval in a container with their capped key (or the seeded subset). Compare to their mean. | 15 min |
| 5 | U1, U4, S7, S9, S11, S12: read, spot-check one claim each. | 15 min |
| 6 | C1 change test, live. | 20 min |
| 7 | Write the note. | 5 min |

**C1 change test.** Name one change that touches the eval. Examples by product shape:

| Shape | Change |
| --- | --- |
| qa | A new document contradicts an old one; the answer must follow the newer one. |
| classify | Split one category into two. |
| extract | A field becomes optional; nulls must not be guessed. |
| generate | A new banned phrase or tone rule. |
| act | One action now needs confirmation above a threshold. |

Pass: the change ships, the gold set gets a case for it, the eval reruns, and they can say what moved and why.

## Evidence map (students copy into `docs/review.md`)

The front-matter keys are defined in `EVIDENCE-FORMAT.md`.

```markdown
---
product-shape:
decline-signal:
twin: false
eval-command:
eval-runtime-minutes:
gold-set-registration: sha256= lines= at=
---

# Review evidence: <product> at <commit hash>

| Check | Where | How to see it |
| --- | --- | --- |
| S1 | <url or artifact> | Review access: <how> |
| S2 | eval/ | `<eval-command>`; capped review key: <how you send it> |
| S7 | <file:line> | Limit: <value> |
| S9 | <deploy history or tags> | Done on <date> |
| S11 | docs/data-handling.md | Abuse case tested: <one line> |
| S12 | docs/architecture.md | |
```

## Note templates

Short. Evidence, not encouragement.

**Pass**
> Passed `<module>` at `<hash>`. Next: `<module>`. One thing worth raising at office hours: `<observation>`.

**Fail**
> Did not pass `<module>` at `<hash>`.
> - `<check>`: `<evidence>`
> Resubmit when fixed. Earliest review: `<date>`.

**Admission decline**
> Not admitted this time.
> - `<check>`: `<evidence>`
> Practice first: `<one of the three prerequisites in ADMISSION.md>`. Apply again whenever you are ready.
