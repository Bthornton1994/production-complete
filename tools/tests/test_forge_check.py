"""Tests for forge-check. Run from the repo root:  python3 -m pytest tools/tests -q"""

from __future__ import annotations

import hashlib
import http.server
import json
import re
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import forge_check as fc  # noqa: E402


# ---------- fixture builders ----------

def git(repo: Path, *args: str, date: str | None = None) -> str:
    env = {**os.environ, "GIT_AUTHOR_NAME": "s", "GIT_AUTHOR_EMAIL": "s@s",
           "GIT_COMMITTER_NAME": "s", "GIT_COMMITTER_EMAIL": "s@s"}
    if date:
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = date
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True, env=env).stdout.strip()


def write(repo: Path, rel: str, text: str) -> None:
    p = repo / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def commit(repo: Path, msg: str) -> str:
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", msg)
    return git(repo, "rev-parse", "HEAD")


def statuses(report: fc.Report) -> dict[str, str]:
    return {i.check: i.status for i in report.items}


def fails(report: fc.Report) -> list[str]:
    return [f"{i.check}: {i.detail}" for i in report.items if i.status == "FAIL"]


@pytest.fixture(autouse=True)
def no_gitleaks(monkeypatch):
    """Most tests do not depend on gitleaks being installed."""
    monkeypatch.setattr(fc.shutil, "which", lambda name: None)


ADMISSION_README = """# Ledgerly: ticket triage

## What it does
Ledgerly is bookkeeping for small businesses. This sorts inbound support tickets so bank-sync outages reach an engineer first.

## How to run
uv sync, then uv run python -m feature samples/ticket-001.txt

## Failure modes
1. Tickets that mix two issues get one category.
2. Forwarded email threads put the real question at the bottom, past the context limit we send.
3. Bank names in other languages are not recognized as bank_sync.

## Not allowed
- Never promises a refund or a fix date.

## Cost per call
About $0.0011: 600 input and 80 output tokens at list price.

## Shipped before
https://example.dev, a Flask app on Fly.io.

## Inputs
Real tickets, permission from my cofounder, names redacted.

## Time spent
1 h 40 min.
"""


def make_admission(tmp: Path) -> Path:
    repo = tmp / "adm"
    repo.mkdir()
    git(repo, "init", "-q")
    write(repo, "README.md", "# stub\n")
    commit(repo, "stub")
    write(repo, "README.md", ADMISSION_README)
    write(repo, "uv.lock", "version = 1\n")
    write(repo, "run.log", '{"usage": {"prompt_tokens": 612, "completion_tokens": 81}}\n{"category": "bank_sync", "urgency": "high"}\n')
    for i in range(6):
        write(repo, f"samples/ticket-{i:03}.txt", f"ticket {i}\n")
    commit(repo, "feature")
    return repo


INTAKE = """# Intake: Ledgerly ticket triage

Product shape: classify

## User
The one support engineer at Ledgerly.

## Job to be done
When tickets arrive overnight, they want bank-sync outages first, so payroll customers are not hurt.

## How they do it today
Reads all 40 tickets in arrival order, about 50 minutes each morning.

## Why AI
Tickets describe bank failures in a hundred ways; keyword rules missed 30% last month.

## Why not AI
A required category dropdown on the support form would get most of the way, and is good enough if customers pick honestly.

## Cost of a wrong answer
Medium: a missed outage costs a customer a payroll run.

## Success metric
Median time to first response on bank-sync tickets under 30 minutes, from the helpdesk export.

## Non-goals
- Replying to customers.
- Refund decisions.
- Tickets not in English.

## Data
- What: support tickets
- Permission to use it: yes, from my cofounder

## Decline cases
- Tax advice requests.
- Tickets about another product.
- Account deletion.

## First feature
Ticket text in, {category, urgency, needs_human, reason} out, shown as a badge in the queue.

## Kill condition
If triage accuracy on bank_sync is below 85% after Module 2, remove it.
"""


def make_intake(tmp: Path) -> Path:
    repo = tmp / "intake"
    repo.mkdir()
    git(repo, "init", "-q")
    write(repo, "README.md", ADMISSION_README)
    write(repo, "docs/00-intake.md", INTAKE)
    write(repo, "docs/build-log.md", "## Module 0\nDropped a chat bot idea.\n")
    write(repo, "data/README.md", "| file | type | source | redacted |\n| --- | --- | --- | --- |\n"
          + "".join(f"| t{i}.txt | ticket | {'real' if i < 4 else 'synthetic'} | yes |\n" for i in range(6)))
    commit(repo, "intake")
    return repo


def make_capstone(tmp: Path, *, n_cases=30, n_decline=12, registered=28) -> Path:
    repo = make_intake(tmp)
    write(repo, "docs/build-log.md", "".join(f"## Module {i}\nDecided, tried, and dropped something real here.\n" for i in range(8)))
    write(repo, "app.py", "MAX_CONTEXT = None\n")
    commit(repo, "app")
    cases = [{"id": f"c{i:03}", "input": f"q{i}", "expect": None if i < n_decline else {"category": "x"},
              "decline": i < n_decline, "source": None} for i in range(n_cases)]
    for c in cases[registered:]:
        c["added_later"] = "user report"
    lines = [json.dumps(c) + "\n" for c in cases]
    write(repo, "eval/cases.jsonl", "".join(lines))
    sha = hashlib.sha256("".join(lines[:registered]).encode()).hexdigest()
    failing = ["c013", "c014", "c015", "c016", "c017"]
    for run in range(3):
        rows = [{"id": c["id"], "pass": c["id"] not in failing, "declined": c["decline"]} for c in cases]
        write(repo, f"eval/results/run-{run}.jsonl", "".join(json.dumps(r) + "\n" for r in rows))
    write(repo, "docs/failures.md", "".join(
        f"## {i}\nCause: the ticket mixed two issues and the model picked the first one it read.\n\n" for i in failing))
    reqs = [{"ts": f"2026-11-02T10:{i:02}:00Z", "latency_ms": 100 + 10 * i, "cost_usd": 0.001, "ok": True} for i in range(60)]
    write(repo, "ops/requests.jsonl", "".join(json.dumps(r) + "\n" for r in reqs))
    lat = sorted(r["latency_ms"] for r in reqs)
    p50, p95 = fc._pct(lat, 50), fc._pct(lat, 95)
    write(repo, "docs/operations.md", f"p50: {p50:.0f} ms\np95: {p95:.0f} ms\ncost per request: $0.001\nmeasured: 2026-11-02\n")
    write(repo, "docs/data-handling.md", "Tickets go to the model provider, kept 30 days.\n")
    write(repo, "docs/architecture.md", "API, Postgres, one model, Fly.\n")
    write(repo, "routes.txt", "POST /api/triage spends\nGET /health\n")
    write(repo, "eval/sample-request.json", '{"text": "feed broken"}')
    commit(repo, "eval and docs")
    write(repo, "app.py", "MAX_CONTEXT = 6000\n")
    fix = commit(repo, "fix: cap context length")
    write(repo, "docs/incidents/2026-11-01-context.md", f"Forwarded thread blew the context.\nfix commit: {fix[:10]}\n")
    write(repo, "docs/review.md", "---\nproduct-shape: classify\ndecline-signal: needs_human == true\ntwin: false\n"
          f"eval-command: uv run python -m eval\neval-runtime-minutes: 3\n"
          f"gold-set-registration: sha256={sha} lines={registered} at=https://example.org/registry/issues/1\n---\n")
    commit(repo, "capstone")
    return repo


# ---------- admission ----------

def test_admission_good_has_no_fails(tmp_path):
    r = fc.admission(make_admission(tmp_path))
    assert not fails(r), fails(r)


def test_admission_catches_key_in_runlog_and_generic_failures(tmp_path):
    repo = make_admission(tmp_path)
    write(repo, "run.log", 'Authorization: Bearer sk-proj-abcdefghijklmnopqrstuvwxyz123456\n{"a": 1}\n')
    write(repo, "README.md", ADMISSION_README.replace(
        "1. Tickets that mix two issues get one category.", "1. May hallucinate.").replace(
        "2. Forwarded email", "2. Could be wrong.\n3. Forwarded email"))
    s = statuses(fc.admission(repo))
    assert s["A2 run.log"] == "FAIL"


def test_admission_single_commit_fails(tmp_path):
    repo = tmp_path / "one"
    repo.mkdir()
    git(repo, "init", "-q")
    write(repo, "README.md", ADMISSION_README)
    commit(repo, "initial upload")
    s = statuses(fc.admission(repo))
    assert s["A1"] == "FAIL" and s["A2 run.log"] == "FAIL" and s["A2 lockfile"] == "FAIL"


def test_generic_failure_modes_do_not_count(tmp_path):
    repo = make_admission(tmp_path)
    readme = ADMISSION_README.split("## Failure modes")[0] + "## Failure modes\n1. May hallucinate.\n2. Could be wrong.\n3. Should not lie.\n\n## Not allowed" + ADMISSION_README.split("## Not allowed")[1]
    write(repo, "README.md", readme)
    assert statuses(fc.admission(repo))["A6 count"] == "FAIL"


# ---------- intake ----------

def test_intake_good_has_no_fails(tmp_path):
    r = fc.intake(make_intake(tmp_path))
    assert not fails(r), fails(r)


def test_intake_mostly_synthetic_and_vague_metric_fail(tmp_path):
    repo = make_intake(tmp_path)
    write(repo, "data/README.md", "| file | source |\n| --- | --- |\n| a | synthetic |\n| b | synthetic |\n| c | real |\n")
    write(repo, "docs/00-intake.md", INTAKE.replace(
        "Median time to first response on bank-sync tickets under 30 minutes, from the helpdesk export.",
        "Happier support engineer."))
    s = statuses(fc.intake(repo))
    assert s["M0.6 sources"] == "FAIL" and s["M0.4"] == "FAIL"


def test_intake_template_placeholders_do_not_count(tmp_path):
    repo = make_intake(tmp_path)
    write(repo, "docs/00-intake.md", INTAKE.replace(
        "If triage accuracy on bank_sync is below 85% after Module 2, remove it.", "<what result would make you remove it>"))
    s = statuses(fc.intake(repo))
    assert s["M0 sections"] == "FAIL" and s["M0.9"] == "FAIL"


# ---------- capstone ----------

def test_capstone_good_has_no_fails(tmp_path):
    r = fc.capstone(make_capstone(tmp_path), url=None)
    assert not fails(r), fails(r)


def test_capstone_tampered_registered_case_fails(tmp_path):
    repo = make_capstone(tmp_path)
    text = (repo / "eval/cases.jsonl").read_text().replace('"q0"', '"q0 edited"', 1)
    write(repo, "eval/cases.jsonl", text)
    assert statuses(fc.capstone(repo, None))["S3 registration"] == "FAIL"


def test_capstone_appended_case_needs_reason(tmp_path):
    repo = make_capstone(tmp_path)
    with open(repo / "eval/cases.jsonl", "a") as f:
        f.write(json.dumps({"id": "c999", "input": "x", "expect": None, "decline": True, "source": None}) + "\n")
    assert statuses(fc.capstone(repo, None))["S3 registration"] == "FAIL"


def test_capstone_failures_must_cite_cases_that_failed(tmp_path):
    repo = make_capstone(tmp_path)
    write(repo, "docs/failures.md", "".join(f"## c{i:03}\ninvented\n" for i in range(20, 25)))
    assert statuses(fc.capstone(repo, None))["S4"] == "FAIL"


def test_capstone_ops_numbers_must_match_raw_log(tmp_path):
    repo = make_capstone(tmp_path)
    write(repo, "docs/operations.md", "p50: 80 ms\np95: 200 ms\ncost per request: $0.001\nmeasured: 2026-11-02\n")
    assert statuses(fc.capstone(repo, None))["S6"] == "FAIL"


def test_capstone_incident_with_fake_commit_fails(tmp_path):
    repo = make_capstone(tmp_path)
    write(repo, "docs/incidents/2026-11-01-context.md", "fix commit: deadbeefdeadbeef\n")
    assert statuses(fc.capstone(repo, None))["S10"] == "FAIL"


def test_capstone_too_few_runs_and_declines(tmp_path):
    repo = make_capstone(tmp_path, n_decline=4)
    (repo / "eval/results/run-2.jsonl").unlink()
    s = statuses(fc.capstone(repo, None))
    assert s["S2 cases"] == "FAIL" and s["S2 runs"] == "FAIL"


def test_capstone_without_evidence_map_stops(tmp_path):
    repo = make_capstone(tmp_path)
    (repo / "docs/review.md").unlink()
    r = fc.capstone(repo, None)
    assert statuses(r)["evidence map"] == "FAIL"
    assert r.items[-1].check == "evidence map"


@pytest.mark.parametrize("code,expect", [(401, "PASS"), (200, "FAIL")])
def test_capstone_probes_spending_routes(tmp_path, code, expect):
    class H(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            self.send_response(code)
            self.end_headers()

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        r = fc.capstone(make_capstone(tmp_path), url=f"http://127.0.0.1:{srv.server_port}")
    finally:
        srv.shutdown()
    assert statuses(r)["S8"] == expect


# ---------- gitleaks integration (runs only when gitleaks is installed) ----------

GITLEAKS = shutil.which("gitleaks") or os.environ.get("GITLEAKS")


@pytest.mark.skipif(not GITLEAKS, reason="gitleaks not installed")
def test_secret_in_deleted_file_is_caught_and_noted_ignore_passes(tmp_path, monkeypatch):
    monkeypatch.setattr(fc.shutil, "which", lambda name: GITLEAKS)
    repo = make_admission(tmp_path)
    write(repo, "old.env", "MODEL_API_KEY=sk-proj-AbCdEf1234567890AbCdEf1234567890AbCdEf12\n")
    leak = commit(repo, "oops")
    git(repo, "rm", "-q", "old.env")
    commit(repo, "remove")
    assert statuses(fc.admission(repo))["A7"] == "FAIL"

    out = subprocess.run([GITLEAKS, "git", str(repo), "--no-banner", "--report-format", "json",
                          "--report-path", str(tmp_path / "r.json")], capture_output=True)
    fp = json.loads((tmp_path / "r.json").read_text())[0]["Fingerprint"]
    write(repo, ".gitleaksignore", f"{fp}\n")
    commit(repo, "ignore without note")
    assert statuses(fc.admission(repo))["A7 ignore-notes"] == "FAIL"

    write(repo, ".gitleaksignore", f"# rotated 2026-10-20, revoked at provider\n{fp}\n")
    commit(repo, "ignore with note")
    s = statuses(fc.admission(repo))
    assert s["A7"] == "PASS" and s["A7 ignore-notes"] == "PASS", leak


def test_untouched_stub_readme_fails(tmp_path):
    repo = make_admission(tmp_path)
    stub = Path(__file__).resolve().parents[2] / "stubs/admission-stub-python/README.md"
    write(repo, "README.md", stub.read_text())
    s = statuses(fc.admission(repo))
    assert s["README"] == "FAIL" and s["A6 count"] == "FAIL" and s["README not-allowed"] == "FAIL"


def test_untouched_intake_template_fails(tmp_path):
    repo = make_intake(tmp_path)
    tmpl = (Path(__file__).resolve().parents[2] / "modules/00-intake.md").read_text()
    body = tmpl.split("```markdown\n", 1)[1].split("\n```", 1)[0]
    write(repo, "docs/00-intake.md", body)
    r = fc.intake(repo)
    s = statuses(r)
    assert s["M0 sections"] == "FAIL" and s["M0.5"] == "FAIL" and s["M0.9"] == "FAIL", fails(r)


def test_subset_is_deterministic_and_seed_dependent(tmp_path):
    repo = make_capstone(tmp_path)
    a = fc.subset(repo, "2026-11-14")
    assert a == fc.subset(repo, "2026-11-14") and len(a) == 10 and len(set(a)) == 10
    assert a != fc.subset(repo, "2026-11-15")


# ---------- regressions from the red-team attack (one test per hole) ----------

def test_repo_gitleaks_config_is_refused(tmp_path):
    repo = make_admission(tmp_path)
    write(repo, ".gitleaks.toml", "[allowlist]\npaths = ['''.*''']\n")
    commit(repo, "quiet the scanner")
    assert statuses(fc.admission(repo))["A7"] == "FAIL"


def test_no_code_capstone_fails_on_many_checks(tmp_path):
    repo = make_capstone(tmp_path)
    write(repo, "docs/failures.md", "c013 c014 c015 c016 c017\n")
    write(repo, "ops/requests.jsonl", "".join(json.dumps({"latency_ms": 100, "cost_usd": 0.001}) + "\n" for _ in range(60)))
    write(repo, "docs/build-log.md", "".join(f"## {i}\n" for i in range(8)))
    commit(repo, "hollow")
    s = statuses(fc.capstone(repo, None))
    assert s["S4"] == s["S6"] == s["U5"] == "FAIL"


def test_identical_latencies_and_out_of_range_date_fail(tmp_path):
    repo = make_capstone(tmp_path)
    reqs = [{"ts": f"2026-11-02T10:{i:02}:00Z", "latency_ms": 100, "cost_usd": 0.001} for i in range(60)]
    write(repo, "ops/requests.jsonl", "".join(json.dumps(r) + "\n" for r in reqs))
    write(repo, "docs/operations.md", "p50: 100 ms\np95: 100 ms\ncost per request: $0.001\nmeasured: 1999-01-01\n")
    commit(repo, "flat")
    r = fc.capstone(repo, None)
    detail = next(i.detail for i in r.items if i.check == "S6")
    assert statuses(r)["S6"] == "FAIL" and "identical" in detail and "1999" in detail


def test_local_model_without_cost_does_not_crash(tmp_path):
    repo = make_capstone(tmp_path)
    reqs = [{"ts": f"2026-11-02T10:{i:02}:00Z", "latency_ms": 100 + 10 * i} for i in range(60)]
    write(repo, "ops/requests.jsonl", "".join(json.dumps(r) + "\n" for r in reqs))
    commit(repo, "local model")
    s = statuses(fc.capstone(repo, None))
    assert s["S6"] == "PASS" and s["S6 cost"] == "HUMAN"


@pytest.mark.parametrize("mutate", [
    lambda t: t.replace('"pass": false', '"pass": "false"'),
    lambda t: t.replace('"id": "c000", "pass": true, "declined": true', '"id": "c000", "pass": true, "declined": false'),
])
def test_result_values_must_be_real_booleans_and_consistent(tmp_path, mutate):
    repo = make_capstone(tmp_path)
    for k in range(3):
        p = repo / f"eval/results/run-{k}.jsonl"
        write(repo, f"eval/results/run-{k}.jsonl", mutate(p.read_text()))
    commit(repo, "mutate")
    assert statuses(fc.capstone(repo, None))["S2 runs"] == "FAIL"


def test_cases_retuned_after_first_results_commit_fail(tmp_path):
    repo = make_capstone(tmp_path)
    text = (repo / "eval/cases.jsonl").read_text().replace('"q0"', '"q0 rewritten so the model passes"', 1)
    write(repo, "eval/cases.jsonl", text)
    sha = hashlib.sha256("".join(text.splitlines(keepends=True)[:28]).encode()).hexdigest()
    rv = (repo / "docs/review.md").read_text()
    write(repo, "docs/review.md", re.sub(r"sha256=\w+", "sha256=" + sha, rv))
    commit(repo, "retune")
    detail = next(i for i in fc.capstone(repo, None).items if i.check == "S3 registration")
    assert detail.status == "FAIL" and "first results commit" in detail.detail


def test_tiny_registration_fails(tmp_path):
    repo = make_capstone(tmp_path)
    rv = (repo / "docs/review.md").read_text()
    write(repo, "docs/review.md", re.sub(r"lines=\d+", "lines=0", rv))
    commit(repo, "zero")
    assert statuses(fc.capstone(repo, None))["S3 registration"] == "FAIL"


def test_wc_undercount_without_final_newline_still_passes(tmp_path):
    repo = make_capstone(tmp_path, registered=30)
    raw = (repo / "eval/cases.jsonl").read_text().rstrip("\n")
    write(repo, "eval/cases.jsonl", raw)
    rv = (repo / "docs/review.md").read_text()
    sha = hashlib.sha256(raw.encode()).hexdigest()
    write(repo, "docs/review.md", re.sub(r"lines=\d+", "lines=29", re.sub(r"sha256=\w+", "sha256=" + sha, rv)))
    commit(repo, "no final newline")
    # the first results commit had the file with a final newline; the matcher accepts both forms
    assert statuses(fc.capstone(repo, None))["S3 registration"] == "PASS"


def test_incident_citing_a_docs_only_commit_fails(tmp_path):
    repo = make_capstone(tmp_path)
    docs_only = git(repo, "rev-parse", "HEAD")
    write(repo, "docs/incidents/2026-11-01-context.md", f"fix commit: {docs_only[:8]}\n")
    commit(repo, "point at docs")
    assert statuses(fc.capstone(repo, None))["S10"] == "FAIL"


def test_one_paragraph_listing_ids_does_not_explain_them(tmp_path):
    repo = make_capstone(tmp_path)
    write(repo, "docs/failures.md", "## c013\nCause: x\n## c014\nCause: x\n## c015\nCause: x\n## c016\nCause: x\n## c017\nCause: x\n")
    commit(repo, "terse")
    assert statuses(fc.capstone(repo, None))["S4"] == "FAIL"


def test_product_shape_must_match_intake(tmp_path):
    repo = make_capstone(tmp_path)
    rv = (repo / "docs/review.md").read_text().replace("product-shape: classify", "product-shape: generate")
    write(repo, "docs/review.md", rv)
    commit(repo, "shape")
    assert statuses(fc.capstone(repo, None))["evidence shape"] == "FAIL"


@pytest.mark.parametrize("heading,bullet", [("### Not allowed", "-"), ("## **Not allowed**", "+"),
                                            ("## 4. Not allowed:", "•"), ("# Not Allowed", "*")])
def test_honest_markdown_variants_pass(tmp_path, heading, bullet):
    repo = make_admission(tmp_path)
    write(repo, "README.md", ADMISSION_README.replace("## Not allowed\n- ", f"{heading}\n{bullet} "))
    commit(repo, "variant")
    assert statuses(fc.admission(repo))["README not-allowed"] == "PASS"


def test_bom_and_gfm_table_without_outer_pipes_pass(tmp_path):
    repo = make_capstone(tmp_path)
    (repo / "docs/review.md").write_bytes(b"\xef\xbb\xbf" + (repo / "docs/review.md").read_bytes())
    write(repo, "data/README.md", "file | source\n--- | ---\na | real\nb | real\n")
    commit(repo, "windows editor")
    s = statuses(fc.capstone(repo, None))
    assert s["evidence map"] == "PASS" and s["M0.6 sources"] == "PASS"


def test_shallow_clone_and_bad_url_exit_2(tmp_path):
    repo = make_admission(tmp_path)
    shallow = tmp_path / "shallow"
    subprocess.run(["git", "clone", "-q", "--depth", "1", f"file://{repo}", str(shallow)], check=True)
    assert fc.main(["admission", str(shallow)]) == 2
    assert fc.main(["capstone", str(repo), "--url", "example.com"]) == 2


# ---------- field hardening (T1 runs) ----------

def _github_stub(monkeypatch, created_at, body):
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            payload = json.dumps({"created_at": created_at, "title": "register gold set", "body": body}).encode()
            self.send_response(200)
            self.send_header("content-type", "application/json")
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setenv("FORGE_GITHUB_API", f"http://127.0.0.1:{srv.server_port}")
    return srv


def _github_registration(repo: Path) -> str:
    rv = (repo / "docs/review.md").read_text()
    rv = re.sub(r"at=\S+", "at=https://github.com/academy/registry/issues/7", rv)
    write(repo, "docs/review.md", rv)
    commit(repo, "registry url")
    return re.search(r"sha256=(\w+)", rv).group(1)


@pytest.mark.parametrize("created,expect", [("2020-01-01T00:00:00Z", "PASS"), ("2099-01-01T00:00:00Z", "FAIL")])
def test_online_registration_time_is_checked_against_first_results_commit(tmp_path, monkeypatch, created, expect):
    repo = make_capstone(tmp_path)
    sha = _github_registration(repo)
    srv = _github_stub(monkeypatch, created, f"sha256={sha} lines=28")
    try:
        s = statuses(fc.capstone(repo, None, online=True))
    finally:
        srv.shutdown()
    assert s["S3 timestamp"] == expect


def test_online_registration_must_contain_the_hash(tmp_path, monkeypatch):
    repo = make_capstone(tmp_path)
    _github_registration(repo)
    srv = _github_stub(monkeypatch, "2020-01-01T00:00:00Z", "sha256=" + "0" * 64)
    try:
        assert statuses(fc.capstone(repo, None, online=True))["S3 timestamp"] == "FAIL"
    finally:
        srv.shutdown()


def test_offline_registration_stays_human(tmp_path):
    repo = make_capstone(tmp_path)
    _github_registration(repo)
    assert statuses(fc.capstone(repo, None))["S3 timestamp"] == "HUMAN"


def test_partial_clone_exits_2(tmp_path):
    repo = make_admission(tmp_path)
    git(repo, "config", "uploadpack.allowFilter", "true")
    part = tmp_path / "part"
    subprocess.run(["git", "clone", "-q", "--filter=blob:none", f"file://{repo}", str(part)], check=True)
    assert fc.main(["admission", str(part)]) == 2


def test_failure_writeup_must_name_a_stage(tmp_path):
    repo = make_capstone(tmp_path)
    write(repo, "docs/failures.md", "".join(
        f"## {i}\nCause: something about this ticket went wrong in a way we did not expect at all.\n\n"
        for i in ["c013", "c014", "c015", "c016", "c017"]))
    commit(repo, "no stage")
    assert statuses(fc.capstone(repo, None))["S4"] == "FAIL"


def test_repo_controlled_text_cannot_start_an_output_line(tmp_path, capsys):
    """Git allows newlines in file names. In GitHub Actions, any stdout line starting with :: is a command."""
    repo = make_capstone(tmp_path)
    evil = "2026-11-01\n::error::pwned.md"
    write(repo, f"docs/incidents/{evil}", "no fix line here\n")
    (repo / "docs/incidents/2026-11-01-context.md").unlink()
    commit(repo, "evil name")
    fc.capstone(repo, None).print()
    out = capsys.readouterr().out
    assert not any(line.startswith("::") for line in out.splitlines()), out
