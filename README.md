# Production-Complete

An open standard for AI systems you own, and a checker that tells you where yours stands.

Coding agents made building cheap. Proving the thing works is the job now. This repo says what "proven" means, in checks a stranger can verify, and ships a script that runs the mechanical half on any repo.

## Lab-complete or production-complete?

**Lab-complete**: it runs, it teaches, it works on the builder's machine.
**Production-complete**: a stranger can use it, you can prove when it is wrong, and you can afford it when it breaks.

Most good learning projects are lab-complete. That is fine. This standard is for the step after.

## Check your repo

```bash
git clone https://github.com/Bthornton1994/production-complete
python3 production-complete/tools/forge_check.py capstone path/to/your/repo
```

Python 3.10 or newer, standard library only. Install [gitleaks](https://github.com/gitleaks/gitleaks) for the secret scan. The script reads files and git history; it never runs your code.

Every line comes back PASS, FAIL, or HUMAN (a person has to judge it), and the last line tells you what to fix next. Other modes: `admission` for a first AI feature, `intake` for the one-page plan.

To run it on every push, copy [`examples/forge-check.yml`](examples/forge-check.yml) into `.github/workflows/`.

## What it takes to pass

The full list is in [`RUBRIC.md`](RUBRIC.md); the file formats are in [`EVIDENCE-FORMAT.md`](EVIDENCE-FORMAT.md). In short:

- **Your product.** Not a course repo. Internal tools pass as a public twin on synthetic data.
- **A gold set you could not have tuned to.** 25 or more cases, 10 of them cases where the right move is to decline. Registered by hash before the first run.
- **Failures in writing.** Five real failed cases, each with the stage that failed and what you changed.
- **Numbers from raw logs.** p50, p95, and cost per request, recomputed by the script from your request log.
- **A stranger can use it.** A URL or a released artifact, behind a key, with spending capped, including idle infrastructure.
- **One real incident and one rollback.** The fix commit has to be in your history and change code.
- **A live change test.** A reviewer names a change; you ship it and rerun the eval. Use any tools you like. We test whether you can operate the system, not who typed it.

## Worked examples

Four well-known public repos, scored as if submitted as capstones, each with what to steal first: [`teardowns/`](teardowns/). All four are strong labs. None is production-complete yet, and each misses it in a different place.

## Getting reviewed

The script covers the mechanical half. The other half is judgment: using it as a stranger, asking questions your data cannot answer, and the change test.

- **Review only:** bring a system you already built, anywhere, with any course or none. See [`REVIEW-ONLY.md`](REVIEW-ONLY.md).
- **The track:** self-paced modules that are the shortest path to passing, with weekly office hours. Start with [`ADMISSION.md`](ADMISSION.md).

Contact: https://github.com/Bthornton1994/production-complete/issues

## What this is not

- Not a job program. No placement rates, no hiring partners, no salary claims.
- Not a certificate of skill. A passed review records which commit was reviewed, when, and against which checks. It is not a license, and not a safety, legal, or compliance sign-off.
- Not tied to a framework, model vendor, or cloud. The checks care about evidence, not tools.

## License

MIT. Use the standard, fork the checker, run it on your team's repos.
