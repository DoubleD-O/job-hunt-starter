---
name: career-profile-interview-and-updates
description: Interviews the user role by role to build or deepen their career profile, then records confirmed facts in the career files with conflict checks. Use for first-time setup (the career/ files are still templates), when the user says "interview me", "set up my profile", "refine my profile", "update my profile", shares a resume or LinkedIn export to start from, gives new facts about a past role, or when repeated low scores suggest evidence is missing.
---

# Profile Interview & Evidence Updates

Everything else in this workspace (fit scores, resumes, messages) is only as
good as the facts in `career/`. This skill gets those facts in, accurately.

## First-time setup

1. If the user has a resume, LinkedIn profile export or old cover letters,
   ask for them first and draft the career files from them:
   `career/candidate-profile.md` (roles, dates, scope),
   `career/career-evidence.md` (achievements as fact → action → result →
   evidence), `career/gaps.md`. Mark everything drafted this way
   **MEDIUM** confidence until the user confirms it.
2. Ask for the basics not on a resume: target roles and level, locations
   and work rights, industries to favour or avoid. Record them in
   `career/candidate-profile.md` and `job-hunt-app/profile/preferences.md`.
3. Then run the interview below to confirm and deepen each role.

## Interview method

- One role at a time, most recent first.
- Ask **one targeted question at a time** and wait for the answer. Check
  the career files first so you never ask something already recorded.
  Good: "How many direct reports did you have at <Company>?" Bad: "Tell me
  about your career."
- For each role, cover: team size and direct reports; their own work vs
  the team's in a typical month; scope (revenue, budget, markets,
  customers); decisions they owned vs advised on; systems and tools; one
  concrete outcome, with a number if one exists; key stakeholders; what
  they're proudest of; and **what they did not do** (this protects against
  overclaiming later).
- Probe gaps that keep coming up in fit scores (see `career/gaps.md` and
  recent rows in `applications.csv`): is it a real gap, or missing evidence?
- Note the user's own words. Don't upgrade their verbs.

## Recording answers (in the same turn they're given)

1. Add to `career/career-evidence.md` (fact → action → result → evidence,
   with HIGH / MEDIUM / LOW confidence) and, for scope facts, to
   `career/candidate-profile.md`. Update `career/gaps.md` when a gap
   narrows, and record any exact wording the user wants used or avoided in
   the "Wording cautions" section of the candidate profile.
2. If it conflicts with an existing fact, flag it and ask which version is
   right. Never silently choose.
3. If `job-hunt-app/profile/*.md` holds a copy of the facts, update it too
   so the automated pipeline uses the same facts.
4. Don't store salary or other sensitive personal details unless the user
   explicitly asks.
5. Offer (don't force) to refresh resumes that are now out of date or break
   a new wording rule.

## Interview feedback

After a real interview, capture the questions asked, strong and weak
answers, missing examples, the interviewer's concerns and next steps. Use
them to improve preparation. Don't change the canonical profile on an
interviewer's opinion alone.
