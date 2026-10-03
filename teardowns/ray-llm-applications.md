# Teardown: Ray LLM Applications

We use [ray-project/llm-applications](https://github.com/ray-project/llm-applications) because its evaluation habits are worth copying. It ties 177 hand-written questions to the doc section that answers each, scores retrieval separately from answer quality, and commits every run's responses and judge scores so a reader can check a claim without paying for it again. It changes one setting per named experiment, picks its judge by comparing judges, plots quality against cost, and tests its router on a held-out split. Steal those habits.

This scores the code **as if a student submitted it here as their capstone** against [`RUBRIC.md`](../RUBRIC.md). It is not a review of the guide as a guide. As a guide, it does what it says.

Scored against `main` at commit `2044d3f` (August 2024). Checked October 2026.

| Check | Result | Reason |
| --- | --- | --- |
| U1 Owner problem | Fail | The product is the authors' Ray docs assistant. Right for a shared guide; not the submitter's product. |
| U2 Outside a notebook | Pass | Ray Serve and FastAPI app with `/query`, `/stream`, `/chat`, plus a service config. The eval loop lives only in the notebook. |
| U3 Secrets | N/A | Not published for someone else's repo. If our scanner flags anything, we tell the maintainers privately. |
| U4 Limits stated | Fail | No "Not allowed" section, and the system prompt states no boundary. |
| S1 Stranger can use it | Fail | Setup assumes an Anyscale workspace and a notebook. Nothing is deployed or released for a stranger to use. |
| S2, S3 Gold set | Fail | Settings were chosen by scoring them on the same 177 questions, so the set doubles as a tuning set; S3 asks for one that was not. One run per configuration, no registration, and quality is a 1 to 5 judge score. |
| S4 Failure visible | Fail | Every case has a score and judge reasoning on file. Nothing turns the worst into a write-up of cause and change. |
| S5 Decline measured | Fail | All 177 cases have a source, so none is unanswerable, and nothing in the code declines. The router picks a model; it does not decline. |
| S6 Cost and latency | Fail | Cost is estimated from token counts, on runs made before lexical search and reranking. Request logs carry no latency or cost. |
| S7, S8 Cap and auth | Fail | Routes take no credentials, CORS allows all origins, `use_bearer_token: False`, no spend cap. |
| S9 to S11 | Fail | Tags `v0.0.1` to `v0.0.9` exist, but no rollback steps, incident note, or data-handling doc. |
| S12 Complexity earned | Fail | The closest row: BM25, reranker, and router each trace to an experiment. But the deployed configuration passes `gpt-4` to both agents, so the router chooses between identical models. |
| C1 Change test | N/A | Live; needs the submitter. |

`python3 tools/forge_check.py capstone` on this repo stops at once: no intake one-pager (U1) and no evidence map, so the review would not start. The table above is what a reviewer finds reading on anyway.

**Verdict: lab-complete, production-incomplete.**

What would flip it to a pass, in order:

1. Point it at your own documents and name the user.
2. Keep the tuning set. Write a separate 25, 10 of them unanswerable, register by hash, run three times.
3. Let it say "I don't know," and measure decline recall and over-decline.
4. Put it at a URL behind a key, with a spend cap, logging latency and cost per request.
5. Write down the first real thing that breaks, and roll back once.

That list is the curriculum.
