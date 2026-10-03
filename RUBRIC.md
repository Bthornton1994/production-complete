# Review Rubric

Version 1.0, October 2026. Public. Same for everyone. Reviews name the version they were checked against; changes get a new version, never a silent edit.

Every check is pass or fail. No partial credit, no curve. A failed check gets one line of evidence: the file, the command, the URL, or the missing thing.

**Lab-complete**: it runs, it teaches, it works on the builder's machine.
**Production-complete**: a stranger can use it, you can prove when it is wrong, and you can afford it when it breaks.

Most good learning projects are lab-complete. Only production-complete passes the capstone. [`teardowns/`](teardowns/) scores a strong public lab against this page.

## How review runs

- **Half of this is a script.** `tools/forge_check.py` checks everything mechanical, from files and git history, without running your code. Run it before you submit. A clean run is not a pass; it means the reviewer's time goes to judgment.
- **Proof has a shape.** File formats are in [`EVIDENCE-FORMAT.md`](EVIDENCE-FORMAT.md). Any language or tool can write them.
- **Use any tools, including coding agents.** We do not police who typed it. We test whether you can operate it: every admission and capstone ends with a short live change test (A9, C1).
- **Time-box:** 30 minutes per module, 90 for the capstone. Anything not verifiable inside the box fails as "could not verify." [`REVIEW-KIT.md`](REVIEW-KIT.md) lists every step.
- **Cadence:** one open submission at a time; one resubmit per module per week; first in, first out.
- **Your code runs only in a disposable container** on the reviewer's side, with no network for tests.
- **Ownership:** your code and data stay yours, or your employer's. We publish a review only with written consent, anonymized, and never reuse your code or data.
- **Not a sign-off.** Passing records that we reviewed a working system against this page. It is not a safety, legal, or compliance sign-off, and not a license to practice. You ship it; you stay accountable.

## Internal tools: the twin path

If your real system is an internal tool you cannot show us, build a **public twin**: same architecture and code paths, your own accounts, synthetic or public data shaped like the real thing. Set `twin: true` in `docs/review.md` and describe the internal deployment in two sentences. Every check runs on the twin. Do not send us employer code or data.

## Universal checks (every submission)

| # | Check | Verified by |
| --- | --- | --- |
| U1 | **Owner problem.** The repo is the product named in `docs/00-intake.md`. A course repo, tutorial, or our reference app fails. | Reviewer |
| U2 | **Runs outside a notebook.** The feature is reached through the product's real entry point. | Reviewer |
| U3 | **Secrets not in git**, anywhere in history. Fixtures and rotated keys may go in `.gitleaksignore`, each with a note. | Script |
| U4 | **Limits stated.** README "Not allowed" lists specific items. "Should not hallucinate" alone fails. | Script + reviewer |
| U5 | **Build log.** `docs/build-log.md`, one entry per module: decided, tried, dropped. | Script |

## Capstone checks (modules 0 to 7 on one product)

| # | Check | Verified by |
| --- | --- | --- |
| S1 | **A stranger can use it.** Reviewer reaches a URL (public, or private with access granted), or installs one released artifact (package, binary, app build) without cloning source or starting more than one service, and completes the core job from the README alone. | Reviewer |
| S2 | **Gold set reproduces.** 25+ cases on your data, 10+ of them decline cases, 3+ complete result runs. The reviewer reruns it with a capped key you provide; the pass rate lands within 2 cases or 10 points of your mean. Eval over 10 minutes: a seeded 10-case subset. Any pass decided by an LLM judge needs the judge checked against your own labels on 10+ cases. | Script + reviewer |
| S3 | **Gold set was not tuned to the system.** Registered by hash before the first run, where the timestamp is not yours to set; only appended since, each addition with a reason. The reviewer also rewrites 3 of your cases in their own words and asks 3 decline cases of their own: at least 4 of the 6 must come out right. If you train or fine-tune anything, no gold-set case or its source appears in training data, and you say how you split. | Script + reviewer |
| S4 | **Failure is visible.** `docs/failures.md` covers 5+ cases that actually failed in your runs, each with a cause, the stage that failed (retrieval, prompt, model, tool, or data), and what you changed or chose not to. Fewer than 5 failures means the set is too easy. | Script |
| S5 | **Decline is measured.** Decline recall and over-decline rate, from your runs. "Decline" means what it means for your product shape. | Script |
| S6 | **Cost and latency from raw data.** `ops/requests.jsonl` with 50+ requests; the p50, p95, and cost per request you state match what the log computes, and are dated. | Script |
| S7 | **Spend is capped** by limits the app enforces. Includes idle infrastructure: anything that bills while nobody uses it is stopped, scaled to zero, or capped. A billing alert alone fails. No per-request cost at all? Show a rate or concurrency limit. | Reviewer |
| S8 | **Auth on spending routes.** Every route marked `spends` in `routes.txt` refuses a valid request without credentials. A spending route missing from the list fails. | Script + reviewer |
| S9 | **Rollback done once.** Steps in the README; a deploy-history link or two release tags; the date in the build log. | Reviewer |
| S10 | **One real incident.** What broke, how you noticed, what changed, and the fix commit, which must be in your history and change code. Imagined or staged incidents do not count. | Script + reviewer |
| S11 | **Data and harm.** `docs/data-handling.md`: what data goes to which provider, how long you keep it, one abuse case you tested. | Reviewer |
| S12 | **Complexity is earned.** Every component beyond one API, one store, one model, and one host has a one-line reason tied to an eval result or a user need. | Reviewer |
| C1 | **Change test.** 20 minutes, live, in your repo, any tools you like. The reviewer names a change; you make it, rerun the eval, and explain the difference. | Reviewer |

## Automatic fails (any submission, any module)

- A clone or light fork of a course repo, including ours.
- A notebook is the only way to run it.
- An agent loop without an eval comparing it to a single call on the same tasks, whatever order you take the modules in.
- README says "production" while any capstone check fails.

## Not reviewed

Framework. Language. UI polish. Number of services. Stars. Who or what typed the code. Whether we would have built it the same way.
