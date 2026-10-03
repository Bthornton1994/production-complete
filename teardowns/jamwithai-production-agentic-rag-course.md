# Worked Example: Scoring a Strong Lab as a Capstone

We use [jamwithai/production-agentic-rag-course](https://github.com/jamwithai/production-agentic-rag-course) because it is good. It teaches keyword search before vectors, reports retrieval and latency numbers, ships tagged weekly releases, keeps tests, linting, and type checks in place, runs on a local model (Ollama), and includes a user-feedback endpoint. Steal those habits.

This scores the code **as if a student submitted it here as their capstone** against [`RUBRIC.md`](../RUBRIC.md). It is not a review of the course as a course. As a course, it does what it says.

Scored against `main` at commit `424a0eb` (April 2026), which includes the week-7 code. Checked October 2026.

| Check | Result | Reason |
| --- | --- | --- |
| U1 Owner problem | Fail | The product is the authors' arXiv paper curator. Right choice for a shared lab; not the submitter's product. |
| U2 Outside a notebook | Pass | FastAPI service with real routes. |
| U3 Secrets | N/A | Not published for someone else's repo. If our scanner flags anything, we tell the maintainers privately. |
| U4 Limits stated | Fail | The agentic route enforces a topic boundary in code, but no "Not allowed" section tells a user or reviewer what the assistant will refuse. |
| S1 Stranger can use it | Fail | Telegram gives remote access while the full stack runs on the builder's machine. The week-7 notes describe webhook mode on your own server, but nothing is deployed for a stranger to use. |
| S2, S3 Gold set | Fail | The week-4 notes report Recall@10 and Precision@10 on 3 papers, but no labeled query set or script that reproduces them is checked in. No answer-quality set. |
| S4 Failure visible | Fail | Traces and a feedback endpoint capture what happened on live requests. Neither produces a failure write-up on held-out questions. |
| S5 Decline measured | Fail | On the agentic route, an LLM-scored guardrail declines out-of-scope questions and fails closed on error, and retrieval gives up after two attempts. Good instincts. Neither is measured against labeled decline cases, and the `/ask` and Telegram paths skip the guardrail. |
| S6 Cost and latency | Fail | Response-time benchmarks are published, and Langfuse can chart cost and latency. They are benchmark ranges, not p50/p95 from a dated run. |
| S7, S8 Cap and auth | Fail | The question-answering routes are open, and calls to the external embedding API are not capped or rate-limited in the app. The week-7 notes recommend a Telegram user allowlist; it is not enforced in the code at this commit. |
| S9 to S11 | Fail | Rollback, incident notes, and data handling are outside the course's scope. |
| S12 Complexity earned | Fail | The repo already has a single-call `/ask` route beside the agent graph. No eval compares them on the same tasks. |
| C1 Change test | N/A | Live; needs the submitter. |

`python3 tools/forge_check.py capstone` on this repo stops in seconds: no intake one-pager (U1) and no evidence map, so the review would not start. The table above is what a reviewer finds reading on anyway.

**Verdict: lab-complete, production-incomplete.**

What would flip it to a pass, in order:

1. Point it at your own documents and name the user.
2. Write 25 questions with known answers, including 10 the corpus cannot answer. Register them by hash. Then run them and publish the worst five.
3. Run `/ask` and `/ask-agentic` on the same set. Keep what the numbers justify. Delete the rest.
4. Put it at a URL behind a key, with a spend cap.
5. Write down the first real thing that breaks, and roll back once.

That list is the curriculum.
