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
| `.claude/skills/` | Claude Code skills that load automatically in this folder (see **Skills** below). |
| `career/` | Your data: profile, evidence bank, known gaps, which base resume to use for which kind of role, the application tracker, message templates and resume folders. |
| `job-hunt-app/` | Optional Python + Docker pipeline: finds jobs (Greenhouse, Lever, Adzuna), scores them with Claude, drafts and QA-checks resumes, writes a daily report and can email you a daily digest that links to your tracker. Runs on a Synology NAS, any Linux/Mac/Windows machine, or GitHub Actions; see `job-hunt-app/SCHEDULING.md`. |

## Make your own private copy first

Your copy will hold your career history, so it must be **private**. Don't
use GitHub's Fork button: a fork of a public repo is always public. Instead:

```bash
gh repo clone DoubleD-O/job-hunt-starter my-job-hunt
cd my-job-hunt
git remote rename origin upstream
gh repo create my-job-hunt --private --source=. --remote=origin --push
```

(No GitHub CLI? Clone it, create an empty **private** repo on github.com,
then `git remote rename origin upstream`, `git remote add origin <your-repo-url>`
and `git push -u origin main`.)

To pick up later improvements to the starter: `git pull upstream main`.

## Getting started (interactive use)

1. Install [Claude Code](https://claude.com/claude-code) and open your
   private copy in it.
2. Fill in your facts. Say **"set up my profile"** and give Claude your
   current resume or LinkedIn export: it drafts `career/candidate-profile.md`,
   `career/career-evidence.md` and `career/gaps.md`, then interviews you one
   role at a time to confirm and deepen them. Check every line yourself,
   because these files are the only facts Claude is allowed to use.
3. Put your master resume (.docx) in `career/resumes/master/` and list it
   in `career/resume-mapping.md`.
4. Paste a job description into Claude Code. It analyses the role, scores
   your fit, argues against its own score, and builds a tailored resume if
   the fit is strong.
5. Say "update my tracker" to build and publish your Job Hunt HQ page.
   To keep it fresh automatically, add a scheduled task in the Claude
   desktop app (for example every morning) with the prompt "Run the
   update-tracker skill".

Handy scripts (standard-library Python, no install):
`career/applications/check_postings.py <url>` (is it still open?),
`career/applications/calibrate.py` (do your scores predict interviews?),
`career/applications/build_tracker.py` (the HQ page).

Building .docx/.pdf resumes needs Python, plus LibreOffice (`soffice`) or,
on Windows, Microsoft Word. See CLAUDE.md § 11 and the
`resume-docx-build-pipeline` skill.

## Skills

| Skill | What it does | Say something like |
|---|---|---|
| `career-profile-interview-and-updates` | Builds your profile from your resume, then interviews you role by role and records confirmed facts | "set up my profile", "interview me" |
| `jd-fit-score-and-resume-build` | Checks the posting is still open, saves the job description, scores fit 0–100 (and argues against its own score), logs it, builds a tailored resume at 70+ | paste a job description or link |
| `resume-docx-build-pipeline` | Edits your Word resume in place and renders a PDF, with visual checks | (used by the one above) |
| `career-wording-guardrails` | Truthfulness rules for anything written about your career | (used by all the writing skills) |
| `job-outreach-and-application-answers` | LinkedIn messages, referral blurbs, recruiter replies, written application answers | "write a message to…", "how should I answer this question" |
| `update-tracker` | Publishes your Job Hunt HQ tracker page as a claude.ai artifact | "update my tracker" |
| `application-outcomes` | Records applications, interviews, rejections and offers, and reports whether your fit scores predict real outcomes (`calibrate.py`) | "I applied to Acme", "got rejected by…", "are my scores right?" |
| `interview-prep` | Prep pack for a specific interview stage from the saved job description and the resume you sent, plus a mock interview | "prep me for my interview at…" |

**Using them in the Claude app instead of Claude Code:** zip a skill's
folder (e.g. `.claude/skills/jd-fit-score-and-resume-build/`) and upload it
in Claude under Settings → Capabilities → Skills, then work in a project
with your `career/` files attached. Claude Code is the smoother route,
because the skills read and write the files in this folder directly.

## Adapting it

- **Your field.** The examples and positioning tracks (CLAUDE.md § 8,
  `job-hunt-app/config/preferences.yaml`) come from a finance / strategy
  job search. Rewrite them for your own field.
- **Standing rules.** When you correct Claude's wording ("I reviewed deals,
  I didn't structure them"), ask it to record that in
  `career/candidate-profile.md` or the templates so it sticks.

## Keep it private

Once you add your own data, this repo holds your career history and
application list. Keep it in a **private** repository (see "Make your own
private copy first"), and never push it to the public starter.
