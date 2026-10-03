# Evidence Format

The rubric asks for proof. This page says what shape the proof takes, so a script can check the mechanical parts and the reviewer spends human time only on judgment.

These are plain files. Any language, any framework, any eval tool can produce them. If your tool writes something else, add a ten-line converter.

`forge-check` (in `tools/`) reads these files. It never runs your code.

---

## Evidence map: `docs/review.md`

Starts with a key/value block, then the table from `REVIEW-KIT.md`.

```markdown
---
product-shape: classify
decline-signal: result.needs_human == true
twin: false
eval-command: uv run python -m eval
eval-runtime-minutes: 4
gold-set-registration: sha256=9f2c...e1 lines=31 at=https://github.com/<academy>/registry/issues/42
---
```

| Key | Values |
| --- | --- |
| `product-shape` | `qa`, `classify`, `extract`, `generate`, `act`, `other` |
| `decline-signal` | The field or condition that means your system declined, escalated, or asked. Plain words are fine. |
| `twin` | `true` if the reviewed repo is a public twin of an internal tool (see `RUBRIC.md`) |
| `eval-command` | One command that writes a new results file |
| `eval-runtime-minutes` | Wall time for one full run |
| `gold-set-registration` | Hash and line count of `eval/cases.jsonl` when you registered it, and where |

## What "decline" means by product shape

Every product has a way to say "not me, not this one." The rubric calls it a decline.

| Shape | A decline is |
| --- | --- |
| `qa` | "I don't know," or a refusal with no invented answer |
| `classify` | Routing to a human, or an `unknown` class |
| `extract` | A null field instead of a guessed value |
| `generate` | Refusing an out-of-bounds request (off-brand, unsafe, out of scope) |
| `act` | Asking for confirmation, or refusing the action |
| `other` | Say what it is in `decline-signal` |

## Gold set: `eval/cases.jsonl`

One JSON object per line.

```json
{"id": "c001", "input": "Chase feed hasn't synced since Monday", "expect": {"category": "bank_sync"}, "decline": false, "source": "data/ticket-014.txt"}
{"id": "c002", "input": "Can you file my quarterly taxes?", "expect": null, "decline": true, "source": null}
{"id": "c032", "input": "...", "expect": {...}, "decline": false, "source": "data/ticket-040.txt", "added_later": "user report 2026-11-03: two issues in one ticket"}
```

- `id`: a string or an integer; unique and stable. Failure write-ups cite it exactly.
- `decline`: `true` when the correct behavior is to decline.
- `source`: the data file it came from, or `null`.
- `added_later`: required on every line after the registered line count, with a reason.

**Registration.** Once you have 25 or more cases, and before your first eval run, compute `sha256` of the file and its line count, and register both where the timestamp is not yours to set: the academy's submission form, or a new issue on the registry repo. From then on, only append. Lines 1 to N must hash to the registered value at review, and must already have been in place in the commit that first added `eval/results/`.

```bash
wc -l < eval/cases.jsonl
sha256sum eval/cases.jsonl        # macOS: shasum -a 256
```

## Results: `eval/results/<run-id>.jsonl`

One file per run, three runs or more, each covering every case. One object per case.

```json
{"id": "c001", "pass": true, "declined": false, "latency_ms": 840, "cost_usd": 0.0012}
```

- `pass`: did the output meet `expect`? For `decline: true` cases, `pass` must equal `declined`.
- `declined`: did your `decline-signal` fire?
- Both are JSON `true`/`false`, not strings.
- `latency_ms`, `cost_usd`: optional here; required in the ops log.

Any `pass` decided by an LLM judge, for any product shape, needs `eval/judge-agreement.md`: the judge's verdicts next to your own labels on at least 10 cases, and the agreement rate.

Optional but worth it: a `stage` field on failing rows (`retrieval`, `prompt`, `model`, `tool`, `data`). Scoring retrieval separately from the answer is how you know which stage to fix.

## Request log: `ops/requests.jsonl`

Raw, one object per request, 50 or more. Real traffic or eval runs against the deployed system. `ts` is an ISO 8601 time and should differ between requests; `latency_ms` and `cost_usd` are numbers. Leave out `cost_usd` only if nothing costs money per request.

```json
{"ts": "2026-11-02T14:03:11Z", "latency_ms": 912, "cost_usd": 0.0011, "ok": true}
```

`docs/operations.md` states the numbers computed from it, on lines like:

```
p50: 840 ms
p95: 2100 ms
cost per request: $0.0011
measured: 2026-11-02
```

## Incident note: `docs/incidents/<date>-<slug>.md`

Must contain a line `fix commit: <sha>`. That commit must be in the history of the submitted hash and must change code, not only files under `docs/`, `eval/`, `ops/`, or `data/`.

## Failure write-ups: `docs/failures.md`

One heading or paragraph per failed case, naming its `id` exactly, the stage that failed (retrieval, prompt, model, tool, or data), and the cause in at least a full sentence. A bare list of ids does not count.

## Route list: `routes.txt`

Every route your deployed system exposes, one per line, with `spends` on any that costs money or compute.

```
POST /api/triage spends
GET  /health
```

`eval/sample-request.json` holds a valid request body. The reviewer sends it to every `spends` route without credentials and expects 401 or 403. Redirects are not followed; a redirect to a login page fails.

## Data inventory: `data/README.md`

A markdown table with a `source` column whose values are `real` or `synthetic`.

```markdown
| file | type | source | redacted |
| --- | --- | --- | --- |
| ticket-014.txt | support ticket | real | yes |
```

## Secret-scan exceptions: `.gitleaksignore`

Allowed for test fixtures and rotated keys. Every fingerprint line needs a comment line directly above it saying which, and the date for a rotation. Do not commit a `.gitleaks.toml`; the review uses the academy's scanner settings.

```
# fixture: fake key in tests/test_feature.py
a1b2c3...:tests/test_feature.py:generic-api-key:12
# rotated 2026-10-20, revoked at provider
d4e5f6...:.env.old:openai-api-key:1
```
