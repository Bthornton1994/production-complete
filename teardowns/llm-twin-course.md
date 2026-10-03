# Teardown: LLM Twin Course

We use [decodingml/llm-twin-course](https://github.com/decodingml/llm-twin-course) because it is good. It separates feature, training, and inference pipelines, holds out a seeded 10% test split, writes an LLM-judge metric for its real job (writing style), samples live prompts back into an eval set, caps tokens per request, and ships mock mode, dummy training, and one-command endpoint teardown. Steal those habits.

This scores the code **as if a student submitted it here as their capstone** against [`RUBRIC.md`](../RUBRIC.md). It is not a review of the course as a course. As a course, it does what it says.

Scored against `main` at commit `04e12f3` (April 2026). Checked October 2026.

| Check | Result | Reason |
| --- | --- | --- |
| U1 Owner problem | Fail | The product is the authors' twin: Makefile and UI default to "Paul Iusztin", and `data/links.txt` is the authors' content. Right for a lab; not the submitter's product. |
| U2 Outside a notebook | Pass | `make` targets and a Gradio UI; no `.ipynb` files. |
| U3 Secrets | N/A | Not published for someone else's repo. If our scanner flags anything, we tell the maintainers privately. |
| U4 Limits stated | Fail | The RAG prompt declines on irrelevant context, but no "Not allowed" section exists. |
| S1 Stranger can use it | Fail | The UI runs locally (`share=True` tunnel) over eight Docker services and a SageMaker endpoint. Nothing stays deployed. |
| S2, S3 Gold set | Fail | Eval sets are generated Comet artifacts pulled at runtime, not checked in. No decline cases or registration. |
| S4 Failure visible | Fail | Opik stores scores; no failure write-up is checked in. |
| S5 Decline measured | Fail | Decline exists only on the RAG path; `evaluate-llm` runs with RAG off. Nothing measures it. |
| S6 Cost and latency | Fail | Traces log token counts. The README gives course budgets, not p50/p95 or cost per request. |
| S7, S8 Cap and auth | Fail | Token caps are real, but the Gradio app has no auth or rate limit while each call spends on SageMaker and OpenAI. |
| S9 to S11 | Fail | No tags, rollback, incident, or data-handling notes. The only workflow builds from `./course/module-1`, absent at this commit. |
| S12 Complexity earned | Fail | Mongo replica set, CDC, RabbitMQ, Bytewax, and a fine-tuned 8B model have no eval justifying them; nothing compares fine-tuned against base. |
| C1 Change test | N/A | Live; needs the submitter. |

`python3 tools/forge_check.py capstone` on this repo stops at once: no intake one-pager (U1) and no evidence map, so the review would not start. The table above is what a reviewer finds reading on anyway.

**Verdict: lab-complete, production-incomplete.**

What would flip it to a pass, in order:

1. Crawl your own writing and name the reader who uses the drafts.
2. Write 25 instructions, 10 of which it should decline. Register them by hash, run three times, publish the worst five.
3. Run base and fine-tuned models on it. Keep what the numbers justify.
4. Put the UI behind a key with a request cap, and log latency and cost.
5. Write down the first real thing that breaks, and roll back once.

That list is the curriculum.
