# Teardown: RAG Techniques

We use [NirDiamant/RAG_Techniques](https://github.com/NirDiamant/RAG_Techniques) because it is good. It keeps one technique per notebook under a written "explain before you implement" rule, ships command-line versions of 21 techniques, checks in hand-written Q&A sets, retries rate-limited calls with backoff in one shared helper, smoke-tests every notebook's imports, and compares MemoRAG against plain RAG on the same questions. Steal those habits.

This is a technique catalog, not a single product. Students do submit catalogs, so we score it **as if a student submitted it here as their capstone** against [`RUBRIC.md`](../RUBRIC.md). It is not a review of the catalog as a learning resource. As a learning resource, it does what it says.

Scored against `main` at commit `009adba` (September 2026). Checked October 2026.

| Check | Result | Reason |
| --- | --- | --- |
| U1 Owner problem | Fail | 42 public tutorials with no named user. Right shape for teaching; not the submitter's product. |
| U2 Outside a notebook | Pass | 21 techniques have `argparse` scripts with a `__main__` entry point. The rest are notebook-only. |
| U3 Secrets | N/A | Not published for someone else's repo. If our scanner flags anything, we tell the maintainers privately. |
| U4 Limits stated | Fail | No "Not allowed" section in the README. A few prompts say "say that you don't know"; that instructs the model, not the user. |
| S1 Stranger can use it | Fail | Colab badges put most notebooks one click away, but a stranger still brings a key and runs a notebook. Nothing is deployed or released. |
| S2, S3 Gold set | Fail | The Q&A sets are a real start, but hold no decline cases, are not registered, and have no results files. `evaluation/evalute_rag.py` generates its questions at run time and its scoring function is `pass`. |
| S4 Failure visible | Fail | The end-to-end evaluation notebook teaches error categories. No write-up of this repo's own failed cases. |
| S5 Decline measured | Fail | CRAG falls back to web search below a 0.3 score; Reliable RAG grades documents and hallucinations. Good instincts, unmeasured against labeled decline cases. |
| S6 Cost and latency | Fail | Graph RAG prints per-query cost. No request log, no dated p50/p95. |
| S7, S8 Cap and auth | Fail | No service and no `routes.txt`. Backoff handles provider limits; it does not cap spend. |
| S9 to S11 | Fail | Two tags exist, but no rollback steps, incident notes, or data-handling doc. Outside a catalog's scope. |
| S12 Complexity earned | Fail | The MemoRAG comparison passes an argument the evaluator at this commit does not accept, and its outputs are cleared. Most other techniques have no same-task comparison. |
| C1 Change test | N/A | Live; needs the submitter. |

`python3 tools/forge_check.py capstone` stops in seconds: no intake one-pager (U1) and no evidence map, so the review would not start. The table above is what a reviewer finds reading on anyway.

**Verdict: lab-complete, production-incomplete.**

What would flip it to a pass, in order:

1. Pick one technique, point it at your own documents, and name the user.
2. Extend `q_a.json` to 25+ cases, 10 the corpus cannot answer. Register by hash, run, publish the worst five.
3. Make `evaluate_rag` score a fixed file. Run plain RAG and your technique on it; keep what the numbers justify.
4. Put it at a URL behind a key, with a spend cap and a per-request log.
5. Write down the first real thing that breaks, and roll back once.

That list is the curriculum.
