# Teardowns

Public repos that call themselves production-grade, scored as if a student submitted them here as their capstone. Each one names what to steal first. None is a review of a course or guide as a teaching resource.

| Repo | Commit | Verdict | Closest to passing | Status |
| --- | --- | --- | --- | --- |
| [jamwithai/production-agentic-rag-course](jamwithai-production-agentic-rag-course.md) | `424a0eb` | Lab-complete | Decline instinct: guardrail fails closed | Draft |
| [decodingml/llm-twin-course](llm-twin-course.md) | `04e12f3` | Lab-complete | Token caps; seeded held-out split; product-specific judge | Draft |
| [ray-project/llm-applications](ray-llm-applications.md) | `2044d3f` | Lab-complete | Eval discipline: one change per run, every run committed | Draft |
| [NirDiamant/RAG_Techniques](rag-techniques.md) | `009adba` | Lab-complete | Runnable scripts beside the notebooks | Draft |

## Publishing rules

1. **Verified, dated, pinned.** Every claim rests on a file, line, or command at the stated commit. Re-verify and re-date before each publication.
2. **Maintainers first.** Send each teardown to its maintainers 7 days before publishing, and invite corrections of fact. Fix every factual error they find. A disagreement with the standard is not a factual error, but it is worth a line in the teardown.
3. **No secret-scan results about anyone else's repo, ever.** U3 is N/A in public. If the scanner flags something, tell the maintainers privately.
4. **Credit first, and mean it.** The opening paragraph names habits worth stealing.
5. **Our sandbox is not their outage.** Never report a network result (a URL that did not answer) unless it was confirmed from an ordinary connection.
6. **No dunking.** The point is the gap between lab-complete and production-complete, not the authors.

## What T1 found (October 2026)

**The standard discriminates.** All four fail, as learning resources should. They fail differently, and each comes closest on a different row. The write-ups say specific things a reader can act on.

**The standard had gaps, now closed.** These teardowns showed four things our rubric did not ask for. Each is now in `RUBRIC.md` and `EVIDENCE-FORMAT.md`:

- **Which stage failed.** Failure write-ups name retrieval, prompt, model, tool, or data (S4). The checker enforces it.
- **Judge validation for every product shape,** not only `generate` (S2).
- **Idle infrastructure cost.** A GPU endpoint that bills while nobody uses it counts against S7.
- **Training contamination.** If you fine-tune, gold-set cases stay out of training data (S3).

Two habits these repos model are still unrewarded, on purpose for now: one-variable experiments with every run committed, and turning live traffic into new eval cases. They belong in module briefs as practice, not in the pass bar.

**Nothing public passes, so achievability is unproven.** No public repo yet shows the standard can be met by one person in the stated time. That makes T5, the operator's own product passing first, the test that matters most before launch.
