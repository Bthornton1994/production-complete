#!/usr/bin/env python3
"""forge-check: the mechanical half of RUBRIC.md.

    python3 tools/forge_check.py admission <repo>
    python3 tools/forge_check.py intake    <repo>
    python3 tools/forge_check.py capstone  <repo> [--url https://your.app] [--online]
    python3 tools/forge_check.py subset    <repo> --seed <review-date>

Reads files and git history. Never executes the repo's code.
Every result is PASS, FAIL, or HUMAN (a person must judge it).
Exit code 0 means no FAIL; 2 means it could not check (not a repo, shallow clone).
HUMAN lines still need a reviewer. Formats: EVIDENCE-FORMAT.md. Python 3.10+, stdlib only.
"""

from __future__ import annotations

import argparse
import os
import datetime as dt
import hashlib
import http.client
import json
import math
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

GENERIC_LIMITS = re.compile(
    r"^((should|must|will) (not |never )|never |won'?t |doesn'?t |does not |can'?t |cannot |no )?"
    r"(hallucinat\w*|make (things|stuff) up|be wrong|make mistakes|give wrong answers|lie|lies|errors?|wrong answers)\.?$",
    re.I,
)
KEY_LIKE = re.compile(r"(sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{30,}|Bearer\s+[A-Za-z0-9._-]{20,})")
BULLET = re.compile(r"^\s*(?:[-*+•–]|\d+[.)])\s+(\S.*)$")
SHAPES = {"qa", "classify", "extract", "generate", "act", "other"}
LOCKFILES = ("uv.lock", "poetry.lock", "requirements.txt", "Pipfile.lock", "pdm.lock",
             "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lockb", "bun.lock")
EVIDENCE_DIRS = ("docs/", "eval/", "ops/", "data/")
MIN_CASES, MIN_DECLINE, MIN_RUNS, MIN_REQUESTS = 25, 10, 3, 50
STAGE = re.compile(r"\b(retriev\w*|search|chunk\w*|index\w*|rerank\w*|prompt\w*|model|tool\w*|data|pars\w*|rout\w*|judge)\b", re.I)


@dataclass
class Result:
    check: str
    status: str  # PASS | FAIL | HUMAN
    detail: str


class Report:
    def __init__(self) -> None:
        self.items: list[Result] = []

    def add(self, check: str, ok: bool | None, detail: str) -> None:
        status = "HUMAN" if ok is None else ("PASS" if ok else "FAIL")
        self.items.append(Result(one_line(check), status, one_line(detail)))

    def print(self) -> int:
        width = max((len(r.check) for r in self.items), default=4)
        for r in self.items:
            print(f"{r.status:<5}  {r.check:<{width}}  {r.detail}")
        fails = [r for r in self.items if r.status == "FAIL"]
        humans = [r for r in self.items if r.status == "HUMAN"]
        print()
        print(f"{len(self.items) - len(fails) - len(humans)} pass, {len(fails)} fail, {len(humans)} for a human.")
        if fails:
            print(f"Next: {fails[0].check}: {fails[0].detail}")
        return 1 if fails else 0


def one_line(text: str) -> str:
    """Details can carry text from the checked repo (git allows newlines in file names).
    Keep every result on one line so repo text can never start an output line, where CI
    systems such as GitHub Actions would read it as a command."""
    return re.sub(r"[\r\n\u2028\u2029]+", " ", str(text))


# ---------- reading ----------

def decode(raw: bytes) -> str:
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    return raw.decode("utf-8-sig")


def read(path: Path) -> str | None:
    try:
        return decode(path.read_bytes())
    except (FileNotFoundError, IsADirectoryError, PermissionError, UnicodeDecodeError):
        return None


def git(repo: Path, *args: str) -> tuple[int, str]:
    p = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    return p.returncode, p.stdout.decode("utf-8", "replace").strip()


def strip_comments(text: str) -> str:
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)


def norm_heading(h: str) -> str:
    h = re.sub(r"[*_`]", "", h)
    h = re.sub(r"^\s*\d+[.)]\s*", "", h)
    h = h.replace("-", " ").strip().rstrip(":").strip()
    return re.sub(r"\s+", " ", h).lower()


def sections(md: str) -> dict[str, str]:
    """Map normalized heading (any level) to its body, up to the next heading."""
    out: dict[str, str] = {}
    current, buf, in_fence = None, [], False
    for line in strip_comments(md).splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
        m = None if in_fence else re.match(r"^#{1,6}\s+(.+?)\s*#*\s*$", line)
        if m:
            if current is not None:
                out.setdefault(current, "\n".join(buf).strip())
            current, buf = norm_heading(m.group(1)), []
        elif current is not None:
            buf.append(line)
    if current is not None:
        out.setdefault(current, "\n".join(buf).strip())
    return out


def find_section(secs: dict[str, str], *names: str) -> str | None:
    for name in names:
        for heading, body in secs.items():
            if heading.startswith(name):
                return body
    return None


def items(body: str | None) -> list[str]:
    if not body:
        return []
    return [m.group(1).strip() for l in strip_comments(body).splitlines() if (m := BULLET.match(l))]


def filled(body: str | None) -> bool:
    if not body:
        return False
    text = re.sub(r"<[^>]*>", "", strip_comments(body))
    text = re.sub(r"^\s*(?:[-*+•–]|\d+[.)])\s*$", "", text, flags=re.M)
    return bool(text.strip())


def has_number(text: str | None) -> bool:
    return bool(text) and bool(re.search(r"\d", re.sub(r"<[^>]*>", "", strip_comments(text))))


def front_matter(md: str) -> dict[str, str]:
    m = re.match(r"^\s*---\s*\n(.*?)\n---\s*(?:\n|\Z)", md, re.S)
    if not m:
        return {}
    out = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            out[k.strip().lower()] = v.strip().strip("'\"").strip()
    return out


def jsonl(path: Path) -> tuple[list[dict], list[str]]:
    rows, errors = [], []
    text = read(path)
    if text is None:
        return rows, [f"{path.name} missing or unreadable"]
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
            if not isinstance(obj, dict):
                raise ValueError("not an object")
            rows.append(obj)
        except ValueError as e:
            errors.append(f"{path.name}:{n}: {e}")
    return rows, errors


def md_table(md: str) -> list[dict[str, str]]:
    """First markdown table only. Outer pipes optional."""
    lines = md.splitlines()
    sep = next((i for i, l in enumerate(lines) if i > 0 and "|" in lines[i - 1]
                and re.match(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$", l)), None)
    if sep is None:
        return []
    block = [lines[sep - 1], lines[sep]]
    for l in lines[sep + 1:]:
        if "|" not in l or not l.strip():
            break
        block.append(l)
    split = lambda l: [c.strip() for c in l.strip().strip("|").split("|")]  # noqa: E731
    header = [h.lower() for h in split(block[0])]
    return [dict(zip(header, split(l))) for l in block[2:]]


def is_num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def cites(text: str, ident: str) -> bool:
    return re.search(rf"(?<![\w-]){re.escape(ident)}(?![\w-])", text) is not None


def parse_ts(s) -> dt.datetime | None:
    if not isinstance(s, str):
        return None
    try:
        t = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return None


# ---------- shared checks ----------

def check_secrets(repo: Path, r: Report, check: str) -> None:
    if (repo / ".gitleaks.toml").exists() or (repo / ".gitleaksconfig").exists():
        r.add(check, False, "repo ships its own gitleaks config; remove it (use .gitleaksignore with notes instead)")
        return
    ignore = read(repo / ".gitleaksignore")
    if ignore:
        lines = ignore.splitlines()
        bad = [i + 1 for i, l in enumerate(lines)
               if l.strip() and not l.lstrip().startswith("#")
               and not (i > 0 and lines[i - 1].lstrip().startswith("#") and lines[i - 1].strip("# \t"))]
        r.add(f"{check} ignore-notes", not bad,
              "every .gitleaksignore entry has a note" if not bad
              else f".gitleaksignore lines without a note directly above: {bad}")
    exe = shutil.which("gitleaks")
    if not exe:
        r.add(check, None, "gitleaks not installed: run `gitleaks git . --ignore-gitleaks-allow` by hand")
        return
    with tempfile.TemporaryDirectory() as td:
        cfg = Path(td) / "academy.toml"
        cfg.write_text("[extend]\nuseDefault = true\n")
        rep = Path(td) / "r.json"
        # Background `git gc --auto` can race gitleaks' own `git log -p`; turn it off for this run only.
        env = {**os.environ, "GIT_CONFIG_COUNT": "1",
               "GIT_CONFIG_KEY_0": "gc.auto", "GIT_CONFIG_VALUE_0": "0"}
        try:
            p = subprocess.run([exe, "git", str(repo), "--no-banner", "--exit-code", "3", "--config", str(cfg),
                                "--ignore-gitleaks-allow", "--report-format", "json", "--report-path", str(rep)],
                               capture_output=True, text=True, env=env, timeout=900)
        except subprocess.TimeoutExpired:
            r.add(check, None, "gitleaks took over 15 minutes: run `gitleaks git . --ignore-gitleaks-allow` by hand")
            return
        if p.returncode not in (0, 3):
            r.add(check, None, f"gitleaks error: {p.stderr.strip()[:120]}")
            return
        found = json.loads(read(rep) or "[]")
    if found:
        f = found[0]
        r.add(check, False, f"{len(found)} secret(s) in history, first: {f.get('File')} at commit {str(f.get('Commit'))[:8]}")
    else:
        r.add(check, True, "no secrets in full git history")


def check_not_allowed(repo: Path, r: Report, check: str = "U4") -> None:
    body = find_section(sections(read(repo / "README.md") or ""), "not allowed")
    its = items(body)
    specific = [i for i in its if not GENERIC_LIMITS.match(i.strip())]
    if not its:
        r.add(check, False, 'README has no "Not allowed" items')
    elif not specific:
        r.add(check, False, '"Not allowed" items are all generic ("should not hallucinate")')
    else:
        r.add(check, True, f'"Not allowed": {len(specific)} specific item(s)')


def check_build_log(repo: Path, r: Report, minimum: int) -> None:
    secs = sections(read(repo / "docs/build-log.md") or "")
    real = [h for h, body in secs.items() if len(re.findall(r"\w+", body)) >= 5]
    r.add("U5", len(real) >= minimum,
          f"docs/build-log.md has {len(real)} entr{'y' if len(real) == 1 else 'ies'} with content, need {minimum}")


def check_data_inventory(repo: Path, r: Report) -> None:
    rows = md_table(read(repo / "data/README.md") or "")
    if not rows or "source" not in rows[0]:
        r.add("M0.6 sources", False, "data/README.md needs a table with a `source` column (real|synthetic)")
        return
    vals = [row.get("source", "").strip("*`_ ").lower() for row in rows]
    bad = [v for v in vals if v not in ("real", "synthetic")]
    synth = sum(v == "synthetic" for v in vals)
    if bad:
        r.add("M0.6 sources", False, f"source values must be real|synthetic, found: {sorted(set(bad))}")
    elif synth * 2 > len(vals):
        r.add("M0.6 sources", False, f"{synth}/{len(vals)} files synthetic; more than half is not your product's data")
    else:
        r.add("M0.6 sources", True, f"{len(vals) - synth} real, {synth} synthetic")


def intake_shape(doc: str) -> str | None:
    m = re.search(r"product shape\W*:\W*([a-z]+)", doc, re.I)
    return m.group(1).lower() if m else None


# ---------- admission ----------

def _json_obj(line: str) -> bool:
    try:
        return isinstance(json.loads(line.strip()), dict)
    except ValueError:
        return False


def admission(repo: Path) -> Report:
    r = Report()
    check_secrets(repo, r, "A7")

    _, log = git(repo, "log", "--oneline")
    n = len([l for l in log.splitlines() if l.strip()])
    r.add("A1", n >= 2, f"{n} commit(s)")

    _, tracked = git(repo, "ls-files")
    lock = [f for f in tracked.splitlines() if f.rsplit("/", 1)[-1] in LOCKFILES]
    r.add("A2 lockfile", bool(lock), f"lockfile: {lock[0]}" if lock else "no lockfile committed")

    runlog = read(repo / "run.log")
    if runlog is None:
        r.add("A2 run.log", False, "run.log missing")
    elif KEY_LIKE.search(runlog):
        r.add("A2 run.log", False, "run.log contains something that looks like a key")
    elif not any(_json_obj(l) for l in runlog.splitlines()):
        r.add("A2 run.log", False, "run.log has no line that is a JSON object (the structured result)")
    elif not re.search(r"token", runlog, re.I):
        r.add("A2 run.log", False, "run.log shows no token counts (needed for cost per call)")
    else:
        r.add("A2 run.log", True, "structured result with token counts")

    samples = [p for p in (repo / "samples").rglob("*")
               if p.is_file() and p.name != ".gitkeep" and p.stat().st_size > 0] if (repo / "samples").is_dir() else []
    r.add("A5 samples", len(samples) >= 5, f"{len(samples)} non-empty sample file(s), need 5 or more")

    secs = sections(read(repo / "README.md") or "")
    money = lambda t: bool(t) and bool(re.search(r"\$\s*\d|\d\s*(usd|cents?|\u00a2)\b|\d*\.\d+", strip_comments(t), re.I))  # noqa: E731
    needed = {"what it does": filled, "how to run": filled, "shipped before": filled,
              "inputs": filled, "time spent": filled, "cost per call": money}
    missing = [k for k, fn in needed.items() if not fn(find_section(secs, k))]
    r.add("README", not missing, "all sections filled" if not missing else f"empty or missing: {', '.join(missing)}")
    fm = [i for i in items(find_section(secs, "failure modes")) if not GENERIC_LIMITS.match(i)]
    r.add("A6 count", len(fm) >= 3, f"{len(fm)} non-generic failure mode(s), need 3")
    r.add("A6 specific", None, "are the failure modes about this data, not any product?")
    check_not_allowed(repo, r, "README not-allowed")
    r.add("A3", None, "read run(): can unvalidated text reach the caller? does it retry once, then raise a typed error?")
    r.add("A4", None, "run tests in a container with --network none (REVIEW-KIT.md)")
    r.add("A8", None, '"Shipped before" shows something running outside a laptop')
    r.add("A9", None, "change test: 15 minutes, live, in their repo")
    return r


# ---------- intake ----------

INTAKE_SECTIONS = ["user", "job to be done", "how they do it today", "why ai", "why not ai",
                   "cost of a wrong answer", "success metric", "non goals", "data",
                   "decline cases", "first feature", "kill condition"]


def intake(repo: Path, r: Report | None = None, build_log_min: int = 1) -> Report:
    r = r or Report()
    doc = read(repo / "docs/00-intake.md")
    if doc is None:
        r.add("U1", False, "docs/00-intake.md missing")
        return r
    r.add("U1", None, "does the repo serve the job named in docs/00-intake.md?")
    secs = sections(doc)
    missing = [s for s in INTAKE_SECTIONS if not filled(find_section(secs, s))]
    r.add("M0 sections", not missing, "all sections filled" if not missing else f"empty or missing: {', '.join(missing)}")

    shape = intake_shape(strip_comments(doc))
    r.add("M0 shape", shape in SHAPES,
          f"product shape: {shape}" if shape in SHAPES else "no valid `Product shape:` line (qa|classify|extract|generate|act|other)")
    cost = find_section(secs, "cost of a wrong answer") or ""
    r.add("M0.3", bool(re.search(r"\b(low|medium|high)\b", cost, re.I)), "cost of a wrong answer rated low/medium/high")
    r.add("M0.4", has_number(find_section(secs, "success metric")), "success metric contains a number")
    ng = items(find_section(secs, "non goals"))
    r.add("M0.5", len(ng) >= 3, f"{len(ng)} non-goal(s), need 3")
    data = find_section(secs, "data") or ""
    perm = re.search(r"permission[^:\n]*:\s*(.+)", data, re.I)
    perm_ok = bool(perm and filled(perm.group(1))
                   and not re.match(r"\W*(no|not yet|unknown|tbd)\b", perm.group(1), re.I))
    r.add("M0.6 permission", perm_ok,
          "permission to use the data is stated" if perm_ok else "permission missing, or stated as no / not yet")
    check_data_inventory(repo, r)
    dc = items(find_section(secs, "decline cases"))
    r.add("M0.7", len(dc) >= 3, f"{len(dc)} decline case(s), need 3")
    r.add("M0.9", has_number(find_section(secs, "kill condition")), "kill condition contains a number")
    r.add("M0.1", None, "one user type, one job")
    r.add("M0.2", None, "concrete non-AI alternative and when it is good enough")
    r.add("M0.8", None, "one input, one schema, one place in the product")
    check_not_allowed(repo, r)
    check_build_log(repo, r, build_log_min)
    return r


# ---------- capstone ----------

def capstone(repo: Path, url: str | None, online: bool = False) -> Report:
    r = Report()
    check_secrets(repo, r, "U3")
    intake(repo, r, build_log_min=8)

    rv = read(repo / "docs/review.md")
    if not rv:
        r.add("evidence map", False, "docs/review.md missing: review does not start")
        return r
    fm = front_matter(rv)
    need = ["product-shape", "decline-signal", "twin", "eval-command", "eval-runtime-minutes", "gold-set-registration"]
    miss = [k for k in need if not fm.get(k)]
    r.add("evidence map", not miss, "front matter complete" if not miss else f"missing keys: {', '.join(miss)}")
    shape = fm.get("product-shape", "").lower()
    ishape = intake_shape(strip_comments(read(repo / "docs/00-intake.md") or ""))
    r.add("evidence shape", shape in SHAPES and (ishape is None or shape == ishape),
          f"product-shape: {shape or '?'}"
          + ("" if shape in SHAPES else " (not one of qa|classify|extract|generate|act|other)")
          + (f"; intake says {ishape}" if ishape and shape != ishape else ""))

    for f, c in [("docs/failures.md", "S4"), ("docs/operations.md", "S6"), ("docs/data-handling.md", "S11"),
                 ("docs/architecture.md", "S12"), ("routes.txt", "S8"), ("eval/sample-request.json", "S8")]:
        body = read(repo / f)
        if body is None or not body.strip():
            r.add(c, False, f"{f} missing or empty")

    # ---- gold set ----
    cases, errs = jsonl(repo / "eval/cases.jsonl")
    bad_ids = [c.get("id") for c in cases
               if isinstance(c.get("id"), bool) or not isinstance(c.get("id"), (str, int)) or str(c.get("id")) == ""]
    ids = [str(c.get("id")) for c in cases]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    bad_decline = [ids[k] for k, c in enumerate(cases) if not isinstance(c.get("decline"), bool)]
    declines = [c for c in cases if c.get("decline") is True]
    problems = errs[:1] + ([f"ids must be strings or integers: {bad_ids[:3]}"] if bad_ids else []) \
        + ([f"duplicate ids {dup[:3]}"] if dup else []) \
        + ([f"`decline` must be true/false: {bad_decline[:3]}"] if bad_decline else [])
    enough = len(cases) >= MIN_CASES and len(declines) >= MIN_DECLINE
    r.add("S2 cases", enough and not problems,
          f"{len(cases)} cases, {len(declines)} decline" + (f"; {'; '.join(problems)}" if problems else "")
          + ("" if enough else f" (need {MIN_CASES}+, {MIN_DECLINE}+ decline)"))
    check_registration(repo, fm, cases, r, online)
    r.add("S3 surprise", None, "rewrite 3 of their cases, ask 3 decline cases of your own: 4 of 6 right")

    # ---- results ----
    case_ids = ids
    decline_ids = {str(c.get("id")) for c in declines}
    rdir = repo / "eval/results"
    runs = sorted(rdir.glob("*.jsonl")) if rdir.is_dir() else []
    rates, recalls, overs, failed_ids, broken = [], [], [], set(), []
    for run in runs:
        rows, rerrs = jsonl(run)
        got = {str(row.get("id")): row for row in rows}
        missing_ids = set(case_ids) - set(got)
        nonbool = [i for i in case_ids if i in got
                   and not (isinstance(got[i].get("pass"), bool) and isinstance(got[i].get("declined"), bool))]
        inconsistent = [i for i in decline_ids if i in got and isinstance(got[i].get("pass"), bool)
                        and got[i].get("pass") != got[i].get("declined")]
        if rerrs or missing_ids or nonbool or inconsistent:
            why = (rerrs[:1] or ([f"missing {sorted(missing_ids)[:2]}"] if missing_ids else [])
                   or ([f"pass/declined not true/false: {nonbool[:2]}"] if nonbool else [])
                   or [f"decline case where pass != declined: {sorted(inconsistent)[:2]}"])
            broken.append(f"{run.name} ({why[0]})")
            continue
        rates.append(sum(got[i]["pass"] for i in case_ids) / len(case_ids))
        should = [i for i in case_ids if i in decline_ids]
        shouldnt = [i for i in case_ids if i not in decline_ids]
        if should:
            recalls.append(sum(got[i]["declined"] for i in should) / len(should))
        if shouldnt:
            overs.append(sum(got[i]["declined"] for i in shouldnt) / len(shouldnt))
        failed_ids |= {i for i in case_ids if not got[i]["pass"]}
    if not case_ids:
        r.add("S2 runs", False, "no cases to score runs against")
    else:
        good = len(rates)
        detail = f"{good} complete run(s)" + (f"; rejected: {'; '.join(broken[:2])}" if broken else "")
        if good:
            detail += f"; pass rate mean {statistics.mean(rates):.0%}, spread {(max(rates) - min(rates)) * 100:.0f} pts"
        r.add("S2 runs", good >= MIN_RUNS and not broken, detail + ("" if good >= MIN_RUNS else f" (need {MIN_RUNS}+)"))
        if good >= MIN_RUNS and len({round(x, 6) for x in rates}) == 1:
            r.add("S2 variance", None, "every run scored identically: deterministic, or copied? check the eval command")
        if recalls and overs:
            r.add("S5", True, f"decline recall {statistics.mean(recalls):.0%}, "
                              f"over-decline {statistics.mean(overs):.0%} (mean of runs)")
        else:
            r.add("S5", False, "cannot compute decline rates from complete runs")
        rt = _float(fm.get("eval-runtime-minutes"))
        r.add("S2 reproduce", None, f"run `{fm.get('eval-command', '?')}` in a container; compare to the mean "
                                    "within 2 cases or 10 pts"
              + ("; runtime over 10 min: use `subset --seed <date>`" if rt and rt > 10 else ""))

    check_failures(repo, failed_ids, r)
    check_ops(repo, r)
    check_incidents(repo, r)
    check_routes(repo, url, r)

    twin = fm.get("twin", "").lower() == "true"
    r.add("S1", None, "use it as a stranger from the README alone" + (" (public twin)" if twin else ""))
    if twin:
        r.add("S1 twin", None, "twin: same architecture, synthetic data; internal deployment described in docs/review.md")
    r.add("S7", None, "find the spend cap or rate limit the app enforces")
    r.add("S9", None, "deploy history or two release tags; date in build log")
    r.add("S11", None, "data flow, retention, one tested abuse case")
    r.add("S12", None, "each component beyond API, store, model, host has a reason")
    r.add("C1", None, "change test: 20 minutes; reviewer names a change, student ships it and reruns the eval")
    return r


def check_registration(repo: Path, fm: dict[str, str], cases: list[dict], r: Report, online: bool = False) -> None:
    reg = fm.get("gold-set-registration", "")
    sha = re.search(r"sha256\s*=\s*([0-9a-f]{64})", reg, re.I)
    lines = re.search(r"lines\s*=\s*(\d+)", reg, re.I)
    at = re.search(r"at\s*=\s*(\S+)", reg, re.I)
    if not (sha and lines and at):
        r.add("S3 registration", False, "gold-set-registration needs sha256=<64 hex> lines=<n> at=<where>")
        return
    want, n = sha.group(1).lower(), int(lines.group(1))
    if n < MIN_CASES:
        r.add("S3 registration", False,
              f"registered {n} lines; register once you have {MIN_CASES}+ cases, before any run")
        return

    def matches(data: bytes) -> int:
        """Registered line count that reproduces the hash, or 0. `wc -l` undercounts a file with no final newline."""
        ls = data.replace(b"\r\n", b"\n").splitlines(keepends=True)
        for k in (n, n + 1):
            pre = b"".join(ls[:k])
            for v in (pre, pre.rstrip(b"\n")):
                for form in (v, v.replace(b"\n", b"\r\n")):
                    if len(ls) >= k and hashlib.sha256(form).hexdigest() == want:
                        return k
        return 0

    path = repo / "eval/cases.jsonl"
    k = matches(path.read_bytes() if path.exists() else b"")
    if not k:
        r.add("S3 registration", False, f"first {n} lines of eval/cases.jsonl do not match the registered hash")
        return
    _, first = git(repo, "log", "--diff-filter=A", "--format=%H", "--reverse", "--", "eval/results")
    first = first.splitlines()[0] if first else ""
    if first:
        p = subprocess.run(["git", "-C", str(repo), "show", f"{first}:eval/cases.jsonl"], capture_output=True)
        if p.returncode != 0 or not matches(p.stdout):
            r.add("S3 registration", False,
                  f"at the first results commit {first[:8]}, eval/cases.jsonl did not match the registered hash")
            return
    later = cases[k:]
    unflagged = [str(c.get("id")) for c in later if not str(c.get("added_later", "")).strip()]
    r.add("S3 registration", not unflagged,
          "registered prefix intact, including at the first results commit"
          + (f"; {len(later)} later case(s)" if later else "")
          + (f", missing added_later reason: {unflagged[:3]}" if unflagged else ""))
    check_registration_time(repo, at.group(1), want, first, r, online)


GITHUB_ISSUE = re.compile(r"^https://github\.com/([\w.-]+)/([\w.-]+)/issues/(\d+)/?$")


def check_registration_time(repo: Path, where: str, sha: str, first: str, r: Report, online: bool) -> None:
    """Registration must predate the first results commit. A GitHub issue's created_at is set by GitHub, not the student."""
    m = GITHUB_ISSUE.match(where)
    target = f"commit {first[:8]}" if first else "the first results commit"
    if not (online and m):
        how = "rerun with --online to verify it" if m else "a GitHub issue URL can be verified with --online"
        r.add("S3 timestamp", None, f"confirm the registration at {where} predates {target} ({how})")
        return
    api = os.environ.get("FORGE_GITHUB_API", "https://api.github.com").rstrip("/")
    req = urllib.request.Request(f"{api}/repos/{m.group(1)}/{m.group(2)}/issues/{m.group(3)}",
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "forge-check"})
    try:
        issue = json.loads(urllib.request.urlopen(req, timeout=15).read().decode())
    except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError) as e:
        r.add("S3 timestamp", None, f"could not read {where} ({type(e).__name__}); check it by hand")
        return
    created = parse_ts(issue.get("created_at"))
    text = f"{issue.get('title') or ''}\n{issue.get('body') or ''}".lower()
    if sha not in text:
        r.add("S3 timestamp", False, f"{where} does not contain the registered sha256")
        return
    if created is None:
        r.add("S3 timestamp", None, f"{where} has no created_at; check it by hand")
        return
    if not first:
        r.add("S3 timestamp", True, f"registered {created:%Y-%m-%d %H:%M}Z; no results committed yet")
        return
    _, when = git(repo, "show", "-s", "--format=%cI", first)
    committed = parse_ts(when)
    ok = committed is not None and created < committed
    r.add("S3 timestamp", ok, f"registered {created:%Y-%m-%d %H:%M}Z, first results commit {first[:8]} at {when}"
          + ("" if ok else ": registration came after results"))


def check_failures(repo: Path, failed_ids: set[str], r: Report) -> None:
    md = strip_comments(read(repo / "docs/failures.md") or "")
    # A cause can sit under a heading that names the case, or in a paragraph that names it.
    blocks = re.split(r"(?m)^(?=#{1,6}\s)", md) + re.split(r"\n\s*\n", md)
    explained = set()
    for block in blocks:
        here = {i for i in failed_ids if cites(block, i)}
        if here and len(re.findall(r"[A-Za-z]{2,}", block)) >= 8 * len(here) and STAGE.search(block):
            explained |= here
    cited = {i for i in failed_ids if cites(md, i)}
    r.add("S4", len(explained) >= 5,
          f"{len(explained)} failed case(s) cited with a written cause and stage"
          + ("" if len(explained) >= 5 else f" (need 5; {len(cited)} failed case(s) cited at all)"))
    if explained:
        r.add("S4 quality", None, f"read the causes for {', '.join(sorted(explained)[:5])}: real causes, not filler?")


def check_ops(repo: Path, r: Report) -> None:
    reqs, _ = jsonl(repo / "ops/requests.jsonl")
    good = [x for x in reqs if is_num(x.get("latency_ms")) and parse_ts(x.get("ts"))]
    if len(good) < MIN_REQUESTS:
        r.add("S6", False, f"ops/requests.jsonl has {len(good)} usable request(s) "
                           f"(numeric latency_ms and ISO ts), need {MIN_REQUESTS}")
        return
    lat = sorted(float(x["latency_ms"]) for x in good)
    stamps = sorted(parse_ts(x["ts"]) for x in good)
    problems = []
    if len(set(lat)) == 1:
        problems.append("every latency identical")
    if len(set(stamps)) < 0.9 * len(stamps):
        problems.append("timestamps mostly repeated")
    costs = [x.get("cost_usd") for x in good if "cost_usd" in x]
    if costs and not all(is_num(c) for c in costs):
        problems.append("cost_usd must be numbers")
    p50, p95 = _pct(lat, 50), _pct(lat, 95)
    avg = statistics.mean(costs) if costs and all(is_num(c) for c in costs) else None

    ops = strip_comments(read(repo / "docs/operations.md") or "").replace("*", "")

    def stated(key: str) -> float | None:
        m = re.search(rf"^\W*{key}\s*(?::|=|\|)\s*\$?\s*([\d,]*\.?\d+)\s*(ms|s\b)?", ops, re.I | re.M)
        if not m:
            return None
        v = float(m.group(1).replace(",", ""))
        return v * 1000 if (m.group(2) or "").lower() == "s" else v

    for key, actual in (("p50", p50), ("p95", p95)):
        s = stated(key)
        if s is None or abs(s - actual) > 0.1 * actual + 1:
            problems.append(f"{key} stated {s} vs log {actual:.0f}")
    if avg is None:
        if not costs:
            r.add("S6 cost", None, "no cost_usd in the log: confirm nothing costs money per request (local model, no paid APIs)")
    else:
        s = stated(r"cost per request")
        if s is None or abs(s - avg) > 0.1 * avg + 1e-9:
            problems.append(f"cost per request stated {s} vs log {avg:.4g}")
    md = re.search(r"measured\s*(?::|=|\|)\s*(\d{4}-\d{2}-\d{2})", ops, re.I)
    if not md:
        problems.append("no `measured: YYYY-MM-DD`")
    else:
        day = dt.date.fromisoformat(md.group(1))
        if not (stamps[0].date() <= day <= stamps[-1].date() + dt.timedelta(days=7)):
            problems.append(f"measured {day} is outside the log's dates {stamps[0].date()} to {stamps[-1].date()}")
    r.add("S6", not problems, f"log: p50 {p50:.0f} ms, p95 {p95:.0f} ms"
          + (f", ${avg:.4g}/req" if avg is not None else "") + f" over {len(good)} requests"
          + (f"; {'; '.join(problems)}" if problems else ""))


def check_incidents(repo: Path, r: Report) -> None:
    notes = sorted((repo / "docs/incidents").glob("*.md")) if (repo / "docs/incidents").is_dir() else []
    verified, why = [], []
    _, roots = git(repo, "rev-list", "--max-parents=0", "HEAD")
    for note in notes:
        line = next((l for l in (read(note) or "").splitlines() if re.search(r"fix commit", l, re.I)), "")
        m = re.search(r"\b([0-9a-f]{7,40})\b", line, re.I)
        if not m:
            why.append(f"{note.name}: no `fix commit: <sha>` line")
            continue
        sha = m.group(1).lower()
        if git(repo, "merge-base", "--is-ancestor", sha, "HEAD")[0] != 0 or any(x.startswith(sha) for x in roots.splitlines()):
            why.append(f"{note.name}: {sha[:8]} is not a non-root commit in history")
            continue
        _, files = git(repo, "show", "--name-only", "--format=", sha)
        code = [f for f in files.splitlines() if f and not f.startswith(EVIDENCE_DIRS) and not f.lower().endswith(".md")]
        if not code:
            why.append(f"{note.name}: {sha[:8]} changes no code")
            continue
        verified.append((note.name, sha[:8]))
    r.add("S10", bool(verified),
          f"{len(verified)} incident(s) cite a fix commit that changes code" if verified
          else (why[0] if why else "no notes in docs/incidents/"))
    if verified:
        r.add("S10 diff", None, f"read the diff of {verified[0][1]}: does it fix what {verified[0][0]} describes?")


def check_routes(repo: Path, url: str | None, r: Report) -> None:
    text = read(repo / "routes.txt")
    if text is None:
        return
    routes = [l.split() for l in text.splitlines() if l.strip() and not l.lstrip().startswith("#")]
    spend = [(p[0].upper(), p[1]) for p in routes if len(p) >= 3 and p[2].lower() == "spends"]
    if not spend:
        r.add("S8", False, "routes.txt lists no `spends` routes")
        return
    if not url:
        r.add("S8", None, f"{len(spend)} spending route(s) listed; rerun with --url to probe them")
        return
    body = (read(repo / "eval/sample-request.json") or "{}").encode()

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None

    opener = urllib.request.build_opener(NoRedirect)
    bad = []
    for method, path in spend:
        req = urllib.request.Request(url.rstrip("/") + path, data=None if method == "GET" else body,
                                     method=method, headers={"content-type": "application/json"})
        try:
            code = opener.open(req, timeout=15).status
        except urllib.error.HTTPError as e:
            code = e.code
        except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError) as e:
            code = f"unreachable ({type(e).__name__})"
        if code not in (401, 403):
            bad.append(f"{method} {path} -> {code}")
    r.add("S8", not bad, f"{len(spend)} spending route(s) refuse without credentials" if not bad else "; ".join(bad))


def _pct(sorted_vals: list[float], p: float) -> float:
    k = (len(sorted_vals) - 1) * p / 100
    lo, hi = int(k), min(int(k) + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (k - lo)


def _float(s: str | None) -> float | None:
    try:
        return float(s) if s else None
    except ValueError:
        return None


def subset(repo: Path, seed: str, k: int = 10) -> list[str]:
    """Deterministic case sample for slow evals. Same repo + seed gives the same ids on any machine."""
    cases, _ = jsonl(repo / "eval/cases.jsonl")
    ids = [str(c["id"]) for c in cases if c.get("id") is not None and str(c.get("id")) != ""]
    return sorted(ids, key=lambda i: hashlib.sha256(f"{seed}:{i}".encode()).hexdigest())[:k]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["admission", "intake", "capstone", "subset"])
    ap.add_argument("repo", type=Path)
    ap.add_argument("--url", help="deployed base URL, to probe spending routes without credentials")
    ap.add_argument("--seed", help="subset mode: the review date, e.g. 2026-11-14")
    ap.add_argument("--online", action="store_true", help="capstone: verify a GitHub-issue registration time via the GitHub API")
    a = ap.parse_args(argv)
    repo = a.repo.resolve()
    if git(repo, "rev-parse", "--git-dir")[0] != 0:
        print(f"{repo} is not a git repository", file=sys.stderr)
        return 2
    if git(repo, "rev-parse", "--is-shallow-repository")[1] == "true":
        print("shallow clone: run `git fetch --unshallow` first; history checks need every commit", file=sys.stderr)
        return 2
    if git(repo, "config", "--get-regexp", r"remote\..*\.partialclonefilter")[1]:
        print("partial clone (--filter): clone again without --filter; the secret scan needs every file locally", file=sys.stderr)
        return 2
    if a.url and urllib.parse.urlparse(a.url).scheme not in ("http", "https"):
        print("--url must start with http:// or https://", file=sys.stderr)
        return 2
    if a.mode == "subset":
        if not a.seed:
            print("subset needs --seed (use the review date)", file=sys.stderr)
            return 2
        print(" ".join(subset(repo, a.seed)))
        return 0
    code, head = git(repo, "rev-parse", "--short", "HEAD")
    print(f"forge-check {a.mode} at {head if code == 0 else '(no commits)'}\n")
    report = {"admission": lambda: admission(repo), "intake": lambda: intake(repo),
              "capstone": lambda: capstone(repo, a.url, a.online)}[a.mode]()
    return report.print()


if __name__ == "__main__":
    sys.exit(main())
