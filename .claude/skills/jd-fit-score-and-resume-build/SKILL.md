---
name: jd-fit-score-and-resume-build
description: Core job-hunt workflow. When the user pastes a job description or job link (or says "score this role", "match me with this", "build it"), analyse the JD, score fit 0-100 with a mandatory self-challenge, log it to applications.csv, and build a tailored resume (auto-build at 70+, ask first below 70, build on explicit override). Use whenever a JD, job link or role title appears in this workspace, including reposts of roles already scored.
---

# JD → Fit Score → Tailored Resume

`CLAUDE.md` is the authoritative methodology; the `career/` files hold the
facts. Read them rather than relying on memory: `career/candidate-profile.md`,
`career/career-evidence.md`, `career/gaps.md`, `career/resume-mapping.md`,
`career/applications/applications.csv`.

If the career files are still empty templates, say so and offer the
`career-profile-interview-and-updates` skill first. A score against an empty
profile is meaningless.

## 1. On every pasted JD

1. **Check for a repost first.** Search `applications.csv`, the saved
   `job-description.md` files, `resume-mapping.md` and (if it exists)
   `career/applications/job_discoveries.csv` for the company and role, and
   for the link or any job reference number in it (older rows may have an
   empty `source_url`). Agency postings often hide the client, so also
   search for the recruiter's name, the agency, and any licence or
   registration number in the JD. If it was already scored or built, say
   so, point to the existing files and the earlier score, and don't add a
   new row. If the career files have gained evidence since that row was
   scored, re-score and say why the number moved, then offer a rebuild
   (see § 4 for how to record it). If it's a different role from the same
   recruiter, mention the earlier one and how it went.
2. **Check it's still open** when you have a link:
   `python career/applications/check_postings.py <url>`. If it says CLOSED,
   tell the user and stop unless they want to score it anyway. If it says
   CHECK MANUALLY, mention it and carry on.
3. **Save the job description** to
   `career/applications/<Company>_<Role>/job-description.md` (short folder
   name, no spaces, e.g. `Acme_SeniorFPAManager`; for an agency posting
   with a hidden client, use the agency name), with the source URL (or
   "Source: pasted, no link") and today's date at the top. Postings
   disappear; interview prep needs the exact text later.
4. **Analyse** (CLAUDE.md § 5): company, function, seniority, location,
   MUST_HAVE vs preferred, repeated keywords, the hiring manager's likely
   priorities. Classify each requirement STRONG_MATCH / PARTIAL /
   TRANSFERABLE / GAP and map it to evidence in the career files. Never
   claim a requirement without evidence.
5. **Score 0–100** (90+ exceptional, 80–89 strong, 70–79 good, 60–69
   stretch, <60 weak). Directional, never inflated because the user likes
   the role.
6. **Self-challenge before presenting the score** (this is what makes the
   scores trustworthy):
   - **Functional seat:** does the role sit in the user's function, or in a
     neighbouring one that uses similar tools? Overlapping deliverables
     (forecasting, dashboards, reporting) can hide a different day-to-day job.
   - **Named requirements vs nice-to-haves:** an explicit requirement with
     zero evidence (a language, a platform, a certification, an industry)
     caps the score, whatever the seniority.
   - **Adjacency inflation:** exposure to the same industry from a
     different function is not evidence for a differently-functioned
     requirement.
   - **Level mismatch:** a role well below or above the user's level (see
     `job-hunt-app/profile/preferences.md` or the candidate profile) is a
     weaker fit; far below means likely screened out as overqualified.
   Use the challenged number, and say which 1–2 gaps drove any revision
   ("first pass ~72, revised to 66 because…").
7. **Reply concisely:** headline (company – role: score/100, band), what
   matches, top gaps, recommendation. If one fact the user could confirm
   would move the score, ask exactly that one targeted question.
8. **Log** a row in `career/applications/applications.csv`: `company, role,
   fit_score, scale, resume_built, status, next_step, contacts, updated,
   date_applied, furthest_stage, source_url, folder`. Use scale `0-100`;
   fill `folder`, and `source_url` when there's a link (leave it empty for
   a pasted JD); set `updated` to today's date as YYYY-MM-DD; leave
   `date_applied` and `furthest_stage` empty until the user applies (the
   `application-outcomes` skill records those). `resume_built` wording:
   `Yes` / `Yes (user override)` / `No (pending user decision)` /
   `No (recommended pass)` / `No (user pass YYYY-MM-DD)`. Leave `status`
   empty unless the user has told you where the application stands. Quote
   values containing commas, and check the file ends with a newline before
   appending (a missing newline merges two rows).

## 2. Build decision

- Score ≥ 70: build automatically, no need to ask.
- Score < 70: recommend pass or build, and ask. Build on any explicit yes
  ("build it", "let's try"), then change that row's `resume_built` to
  `Yes (user override)` and note the override score in the mapping entry.
- Roles below ~40 get a clear "recommend pass", with a pointer to a
  better-fitting role type when useful.

## 3. Building

Follow `resume-docx-build-pipeline` for the mechanics and
`career-wording-guardrails` for the content. Pick the closest existing base
resume from `career/resume-mapping.md` (or the master resume in
`career/resumes/master/` if there's no close match). Always take the base
from the file currently in the folder: the user may edit resumes in Word
between sessions.

Do the full bullet-by-bullet pass in CLAUDE.md § 9.2, not just the header,
summary and competencies. Re-check **every** bullet you keep against
`career/career-evidence.md`, not only the ones you rewrite: a base resume
can carry an old mistake, and a kept bullet repeats it. Fix it in the new
resume and tell the user which base file still has the error. Keep titles, dates, employers and metrics
unchanged. Keep the header to one line when rendered.

## 4. After the build

Save the .docx and .pdf to `career/resumes/targeted/`, verify them, update
`applications.csv` (for a rebuild of a repost, update the existing row
instead of adding one: new `fit_score`, and note the rebuild in
`resume_built`, e.g. `Yes (rebuilt 2026-12-01, was 71)`), and add an entry to `career/resume-mapping.md` (company,
role, base used, score, and the claims deliberately NOT made). Then offer to
refresh the Job Hunt HQ page with the `update-tracker` skill; it publishes
an artifact, so run it only when the user says yes (or a scheduled task
runs it).

Finish with 1–2 sentences: what the resume leads with, what it deliberately
doesn't claim, and one question that could make it stronger. When the
user says they've applied, record it with `application-outcomes`.

## 5. Style of replies

Short. Lead with the score. No recap of the steps.
