# Review Only

You already built an AI system: after a course, at work, or on your own. You want to know, with evidence, whether it is production-complete, and exactly why not if it is not.

This is the capstone review from [`RUBRIC.md`](RUBRIC.md) without the track. Same checks, same change test, same reviewer.

## Before you ask

1. Run `python3 tools/forge_check.py capstone . --online` on your repo. **Zero FAIL lines.** The script is free; human time goes to judgment, not to things a script can catch.
2. Fill in `docs/review.md` (the evidence map in [`REVIEW-KIT.md`](REVIEW-KIT.md)).
3. Your gold set was registered before your first eval run (see [`EVIDENCE-FORMAT.md`](EVIDENCE-FORMAT.md)). If it was not, register it now and run your eval again; the results from after registration are what get reviewed.
4. An internal tool at work? Submit a public twin on synthetic data. Never send employer code or data.

## What happens

| Step | Who | Time |
| --- | --- | --- |
| Request: repo link, commit hash, a capped review key for your eval and your deployed system | You | |
| Review against the 90-minute plan in `REVIEW-KIT.md`, your code run only in a container | Reviewer | 90 min |
| Change test on a call: the reviewer names a change, you ship it and rerun the eval | Both | 20 min |
| Written note: every failed check with one line of evidence | Reviewer | |

One resubmit within 30 days is included. Reviews run first in, first out; ask for the current queue.

## What you get

**If it passes:** a review record you may publish anywhere.

```
Reviewed against Production-Complete 1.0 on <date>: PASS
Repo <url> at commit <hash>. Checks U1-U5, S1-S12, C1.
Reviewer: <name>. This records what was checked at that commit.
It is not a license, and not a safety, legal, or compliance sign-off.
```

**If it does not:** the note, which says exactly what is missing and where. Most people find that note is the useful part.

## What we do not do

- No help getting hired, no certificate of skill, no claims about you beyond the record above.
- No review of code or data we cannot see, and nothing from your employer.
- No copying your repo or data. The reviewer reads where it lives. We publish nothing about your review without your written consent.

## Price

Reviews are not open yet. Watch this repo for the first slots.
