# Admission Take-Home

About 90 minutes. Your product, your data, one AI feature. No interview, no puzzle round, no essay about passion.

This tells us two things: can you already ship a small piece of software, and do you have something real to put AI into? If yes, the track will be useful. If not, we will say so and point you to what to do first.

## Before you start

You need:

- Python or TypeScript you can write without looking up syntax.
- git, used for real (commits, not a zip upload).
- A model provider key you already have, or a local model. Expected spend is under a dollar.
- A product you want AI in. Yours: side project, startup, or internal tool.
- **5 to 20 real inputs from that product**: support tickets, SOPs, design notes, form submissions, contracts, log lines.
- **One thing you have shipped** that runs somewhere other than your laptop: a URL, a published package, or a deployed service. If it is private work, describe it in two sentences. That is self-attested; Module 6 is where it gets tested.

About your inputs:

- Redact anything private. Include nothing you would not show a stranger.
- If they come from your employer or a client, get permission first or write realistic ones yourself. Say which in the README.
- You are sending them to your model provider. That is your call to make, and part of the job.
- Do not use arXiv, Wikipedia, or a Kaggle dataset unless that is genuinely what your product runs on.

The reviewer reads your repo where it lives and does not copy your inputs anywhere else. After review you can delete them or make the repo private.

Use any AI coding tools you like. Admission becomes final after a 15-minute call where you change your schema live, in your own repo, and rerun your tests (A9). Any tools are allowed on the call too. Make sure you can drive what you submit.

## The task

Add one AI feature to the stub repo: **take one input from your product and return a structured result your product would actually use.**

Examples (pick your own):

- Support ticket → `{category, urgency, needs_human, reason}`
- Contract clause → `{clause_type, obligation_owner, deadline, risk_flag}`
- Game design note → `{mechanic, affected_systems, open_questions[]}`
- Bug report → `{component, reproducible, missing_info[]}`

### Requirements

1. **Structured output, validated.** Parse the model's response against your schema. If it does not validate, retry once, then return a typed error. Never pass unvalidated text downstream.
2. **Tests that need no network.** Mock the model. Cover at least: invalid then valid output returns a result; invalid twice returns the typed error.
3. **Runs from a clean clone with the stub's run command** after copying `.env.example` to `.env`. Commit your lockfile. Commit `run.log`: the output of one real call on one of your samples, with the token counts your provider returned. Never log your key.
4. **README**, every section filled in:
   - What it does: two sentences, about your product
   - How to run
   - Failure modes: at least three, **specific to your data**
   - Not allowed: what this feature must never do
   - Cost per call: a number, and how you got it (token counts times price is fine)
   - Shipped before: the link or two-sentence description from above
   - Inputs: real with permission, or written by you; what you redacted
   - Time spent: honest

If you pass two hours, stop. Submit what you have with an honest README. A clear partial beats a padded whole.

Do not add retrieval, agents, a UI, or deployment. Those come later. Extra scope does not help your review.

## Stub repo

Pick one template. Each is a flat repo with a lockfile, tested from a clean clone.

```
admission-stub-python/                 admission-stub-typescript/
  README.md       # headings only        README.md
  .env.example    # MODEL_API_KEY=,      .env.example
                  # MODEL_NAME=
  .gitignore      # ignores .env         .gitignore
  samples/        # your 5–20 inputs     samples/
  pyproject.toml  # pytest only          package.json      # tsx, typescript only
  uv.lock                                package-lock.json
  schema.py       # Result (TODO)        src/schema.ts     # Result (TODO)
  feature.py      # run() (TODO),        src/feature.ts    # run() (TODO),
                  # FeatureError                           # FeatureError
  tests/test_feature.py  # fails         test/feature.test.ts   # fails
```

| | Python | TypeScript |
| --- | --- | --- |
| Install | `uv sync` | `npm install` |
| Run | `uv run python -m feature samples/<file>` | `npm start -- samples/<file>` |
| Test | `uv run pytest` | `npm test` |

The placeholder test fails until you replace it. Add any model SDK and any validation library. Change the signature of `run()` if that makes testing easier. Another package manager is fine; put its commands in the README. No framework is required or preferred. There is no mocking helper on purpose.

## How to submit

- Run `python3 tools/forge_check.py admission .` first (download `tools/forge_check.py` from the academy repo). Fix every FAIL it prints. It never runs your code.
- Send the repo link (public, or invite the reviewer) and the commit hash to review.
- That is all. No video, no cover letter, no resume.

## How we review

| # | Check | Pass looks like |
| --- | --- | --- |
| A1 | Real git history | Commits that show the work in steps, not one "initial upload." |
| A2 | Runs from clean clone | Reviewer installs from a clean clone and runs your offline tests. `run.log` shows one real structured result. The reviewer may run one sample with a capped key you provide; never with theirs. |
| A3 | Validation and retry | Invalid model output becomes a typed error, never a crash or raw text. |
| A4 | Offline tests | Pass with no key and no network. Cover both invalid-output paths. |
| A5 | Your product | Samples and schema clearly come from the product you named. |
| A6 | Specific failure modes | Each names something about your data: "scanned PDFs arrive as empty text", "tickets that mix two issues get one category." |
| A7 | No secrets | No key in any commit. A fake key in a test fixture may go in `.gitleaksignore` with a note (`EVIDENCE-FORMAT.md`). |
| A8 | Has shipped before | The link or description shows something running outside a laptop. |
| A9 | Change test | 15 minutes, live: you change the schema, update the tests, rerun them. |

### Reject

Any of these ends the review. Reapply when fixed.

- No git history, or work submitted as a zip.
- Cannot run from a clean clone after one obvious fix by the reviewer.
- No product in mind: a canned dataset, "I'll decide later," or a list of ideas with no pick.
- A real key in history that is not both rotated and noted in `.gitleaksignore`.
- Tests call a real model or fail without a key.
- Failure modes are generic only ("may hallucinate", "could be wrong").
- Nothing shipped before, anywhere.

### Not a reject

- Ugly code that is clear.
- Any provider, including a local model.
- Over time, if the README says so.
- Any other single failed check: we name it, you resubmit once.

### When we say no

A short note: which checks failed and what to practice first. Usually one of:

1. Build and deploy a small web service or CLI to a host you control.
2. Write tests that mock an external API.
3. Use git daily on something you care about for a month.

Then apply again. No waiting period.
