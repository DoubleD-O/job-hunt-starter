# Job Hunt Starter Kit

A workspace for running a job search with Claude Code: scoring job
descriptions against your real experience, building tailored resumes and
cover letters without inventing anything, and tracking applications. It
comes with an optional automated pipeline that finds jobs and drafts
resumes every day.

Everything personal has been stripped out. The `<placeholders>` are yours
to fill in.

## What's in here

| Path | What it is |
|---|---|
| `CLAUDE.md` | The methodology Claude follows: accuracy rules, how to analyse a job description, the 0–100 fit score, resume and ATS rules, cover letters, outreach, interview prep, tracking. |
| `.claude/skills/tailor-resume/` | A Claude Code skill: paste a job description and it scores fit, then builds a tailored resume if the score is 70 or more. |
| `.claude/skills/update-tracker/` | A Claude Code skill that turns `career/applications/applications.csv` into a Job Hunt HQ tracker page (pipeline with fit scores and statuses, plus a playbook tab) and publishes it as a private claude.ai artifact, updating the same link each time. |
| `career/` | Your data: profile, evidence bank, known gaps, which base resume to use for which kind of role, the application tracker, message templates and resume folders. |
| `job-hunt-app/` | Optional Python + Docker pipeline: finds jobs (Greenhouse, Lever, Adzuna), scores them with Claude, drafts and QA-checks resumes, writes a daily report and can email you a daily digest that links to your tracker. Runs on a Synology NAS, any Linux/Mac/Windows machine, or GitHub Actions; see `job-hunt-app/SCHEDULING.md`. |

## Getting started (interactive use)

1. Install [Claude Code](https://claude.com/claude-code) and open this
   folder in it.
2. Fill in your facts. The easiest way is to give Claude your current
   resume and LinkedIn profile and ask it to fill in
   `career/candidate-profile.md`, `career/career-evidence.md` and
   `career/gaps.md`. Then check every line yourself, because these files
   are the only facts Claude is allowed to use.
3. Put your master resume (.docx) in `career/resumes/master/` and list it
   in `career/resume-mapping.md`.
4. Paste a job description into Claude Code. It analyses the role, scores
   your fit, argues against its own score, and builds a tailored resume if
   the fit is strong.

5. Say "update my tracker" to build and publish your Job Hunt HQ page.
   To keep it fresh automatically, add a scheduled task in the Claude
   desktop app (for example every morning) with the prompt "Run the
   update-tracker skill".

Building .docx/.pdf resumes needs Python and LibreOffice (`soffice`)
installed. See CLAUDE.md § 11.

## Adapting it

- **Your field.** The examples and positioning tracks (CLAUDE.md § 8,
  `job-hunt-app/config/preferences.yaml`) come from a finance / strategy
  job search. Rewrite them for your own field.
- **Standing rules.** When you correct Claude's wording ("I reviewed deals,
  I didn't structure them"), ask it to record that in
  `career/candidate-profile.md` or the templates so it sticks.

## Keep it private

Once you add your own data, this repo holds your career history and
application list. Keep it in a **private** repository.
