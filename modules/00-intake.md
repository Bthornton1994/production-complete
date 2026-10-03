# Module 0: Intake

## Goal

Decide what you are building, for whom, and whether AI belongs in it, in one page you will be held to for the rest of the track.

## Prerequisites

- Passed admission.
- Your real product repo. Copy the admission feature into it and move `samples/` into `data/`. The admission repo counts only if the product does not exist yet, and our stub files must be gone by Module 1.
- Access to real inputs from the product, or a plan to collect them this week.

## Time

**6-hour path only.** If this takes 12 hours, the product is too vague. Narrow the user or the job, not the template.

| Block | Time | Do |
| --- | --- | --- |
| 1 | 1 h | Write the user and the job. Talk to one real user, or reread five real requests from one. If you are the user, use your own last five times. |
| 2 | 1.5 h | Collect 20–50 real documents or records. Inventory them. Write three decline cases. |
| 3 | 1.5 h | Write why AI, the strongest case against it, and the cost of a wrong answer. |
| 4 | 1 h | Pick the success metric, the first feature, and the kill condition. |
| 5 | 1 h | Cut. Remove every sentence that would be true of any product. Seed the README "Not allowed" section from your non-goals. |

## The one-pager

Copy into `docs/00-intake.md` and fill it in. The comments are guidance; text that only fills a comment does not count. One page. If it runs long, you have not decided yet.

```markdown
# Intake: <product name>

Product shape: <qa | classify | extract | generate | act | other>

## User
<!-- Who, specifically. One person type, not "teams" or "anyone who". -->

## Job to be done
<!-- When <situation>, they want to <outcome>, so they can <reason>. -->

## How they do it today
<!-- Tools, time spent, what goes wrong. Numbers if you have them. -->

## Why AI
<!-- What the model does here that rules, search, or a form cannot. -->

## Why not AI
<!-- The strongest argument against a model here. Name the non-AI alternative and when it is good enough. -->

## Cost of a wrong answer
<!-- Low (annoying), medium (wasted work, lost trust), or high (money, safety, legal). Who is hurt, one sentence. -->

## Success metric
<!-- One number about the user's outcome, not model accuracy. How you measure it. What value means "worth keeping." -->

## Non-goals
<!-- Three or more things this product will not do, even if asked. One per bullet. -->

## Data
- What: <document or record types>
- How many today: <count>
- Who owns it: <you / your employer / your users>
- Permission to use it: <yes, from whom / synthetic, written by me>
- Sensitive: <yes/no, what kind, how you will handle it>
- Internal tool: <no / yes, reviewed as a public twin (RUBRIC.md)>

## Decline cases
<!-- Three or more inputs where the right behavior is to decline: say it does not know, route to a human,
     leave a field empty, refuse, or ask first. See EVIDENCE-FORMAT.md for what decline means for your shape. -->

## First feature
<!-- One input, one structured output, one place in the product it shows up. -->

## Kill condition
<!-- A number: what eval result or metric value would make you remove the AI. -->
```

## Submit

| File | Contents |
| --- | --- |
| `docs/00-intake.md` | The filled one-pager |
| `data/README.md` | Inventory table with a `source` column: `real` or `synthetic` per file (format in `EVIDENCE-FORMAT.md`). More than half synthetic fails. |
| `data/` | 20–50 real documents, or 5 now plus a dated plan to reach 20 before grounding work starts. Commit only redacted or permitted copies. |
| `README.md` | A "Not allowed" section, seeded from your non-goals |
| `docs/build-log.md` | First entry: what you considered building and dropped |

## Pass / fail

| # | Check |
| --- | --- |
| M0.1 | One user type and one job. Not a list of personas. |
| M0.2 | "Why not AI" names a concrete non-AI alternative (rules, search, a form, a person) and the case where it is good enough. |
| M0.3 | Cost of a wrong answer is rated, with a reason. |
| M0.4 | Success metric is a number about the user's outcome, with a measurement method. |
| M0.5 | Three or more concrete non-goals. |
| M0.6 | Data exists or has a dated plan; permission and sensitive-data handling are stated. |
| M0.7 | Three or more decline cases. These seed the decline cases in your gold set. |
| M0.8 | First feature names one input, one output schema, and where it appears in the product. |
| M0.9 | Kill condition names a measured threshold from the eval or the success metric. |
| U1, U4, U5 | From `RUBRIC.md`. |

Before you submit, run `python3 tools/forge_check.py intake .` from your repo, with `tools/` copied in or pointed at. It checks the mechanical parts. A clean run is not a pass; it means the reviewer's time goes to judgment.

**Concluding that AI does not belong is a pass**, if the reasoning holds. Before Module 1, write a second one-pager for a different job in the same product, or a different product. That counts as a Module 0 resubmit; the 6 hours restart. Knowing when not to build is the first skill on the spine.

**High cost of a wrong answer is not a fail.** It means your eval bar is higher and your "Not allowed" list is longer. The reviewer will hold you to both.

## Common ways to fake it

- **Persona soup.** "Developers, PMs, and founders" is three products.
- **Metric theater.** "Improve productivity" or "user satisfaction" with no measurement.
- **Accuracy as the goal.** "95% correct" is a model number. What changes for the user?
- **Borrowed problem.** The idea came from a list of AI project ideas. Ask who you would call to test it.
- **Strawman "why not."** "Some people don't trust AI" is not the strongest case.
- **Wikipedia corpus.** Public data that has nothing to do with your users.
- **Architecture in the intake.** Naming vector databases and agent frameworks before naming the user.

## Office-hours prompts for the reviewer

- Who is the last real person who had this problem? What did they do instead?
- Read me your "why not AI." Now argue it harder. Does the product survive?
- If the model were free and perfect, what number moves? If it were slow and wrong 20% of the time, does that number still move?
- What happens to the user the first time this is confidently wrong?
- Show me three of the documents. What is in them that a keyword search would miss?
- What is in this data you would not want a model provider to see? Who said you could use it?
- What would make you delete the AI part in eight weeks?

## If time runs out, delete

1. Polish on "How they do it today." Two lines is enough.
2. Extra documents beyond 20.
3. Any sentence about architecture, models, or frameworks.

Never delete: Why not AI, Cost of a wrong answer, Success metric, Kill condition.
