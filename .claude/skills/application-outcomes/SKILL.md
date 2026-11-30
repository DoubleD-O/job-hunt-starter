---
name: application-outcomes
description: Records what happened to applications (applied, recruiter screen, interview, final round, offer, rejection, silence) in applications.csv, and runs the calibration report that checks whether fit scores actually predict the user's outcomes. Use when the user says they applied, got a call, an interview, a rejection or an offer, asks "how is my search going", "are my scores right", "should I change the threshold", or for a periodic review.
---

# Application Outcomes & Score Calibration

Fit scores are only useful if they predict real results. This skill keeps
the outcome data and lets plain counting (not AI judgment) say whether they do.

## Recording an outcome

Find the row in `career/applications/applications.csv` (match company and
role; ask if more than one matches) and update:

| Column | Set to |
|---|---|
| `date_applied` | ISO date (YYYY-MM-DD) the user applied. Ask if unknown; never guess. |
| `furthest_stage` | Highest stage reached so far: `none`, `screen` (recruiter/HR call), `interview` (hiring manager or panel), `final`, `offer`. Only ever move it forward. |
| `status` | Lead / Applied / Interviewing / Offer / Closed / Passed |
| `next_step`, `contacts`, `updated` | What happens next, who's involved, today's date (e.g. "3 Dec") |

A rejection or silence sets `status` to Closed but leaves `furthest_stage`
where it got to: a rejection after the final round is still `final`.

Then:
- After an interview, capture feedback in the role's folder
  (`career/applications/<Company>_<Role>/notes.md`): questions asked, strong
  and weak answers, concerns raised, next steps (CLAUDE.md § 14.2). Never
  change the career profile on an interviewer's opinion alone.
- Offer to refresh the Job Hunt HQ page with the `update-tracker` skill
  (it publishes an artifact, so only on the user's yes).

## Calibration report

Run `python career/applications/calibrate.py` and show the table as printed.

- **Report only.** Never edit thresholds, CLAUDE.md or the CSV because of it;
  the user decides.
- **Don't recompute or "improve" the numbers.** If a band shows `(n<5)`,
  present counts, not a percentage. Small samples are anecdotes.
- Then give at most three plain observations the numbers support, e.g.
  "70–79 roles reached interview 0 of 9 times, 80+ roles 4 of 10: consider
  raising the auto-build threshold to 80", or "most applications get no
  response at all: the problem is likely earlier than the resume (role
  choice, timing, or applying without a referral)".
- If fewer than ~10 applications have a `date_applied`, say the report isn't
  meaningful yet and suggest backfilling dates and stages for past
  applications.

Suggest running it every couple of weeks, or after every ~10 applications.
