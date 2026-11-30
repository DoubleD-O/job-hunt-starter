# CLAUDE.md — job-hunt-app

This file provides guidance to Claude Code (claude.ai/code) when working
with code in this repository.

## What this is

An automated (Python + Docker) job-discovery and resume-tailoring pipeline,
meant to run daily on a home server, NAS or laptop. This is a **traditional
application that calls the Claude API narrowly** for reasoning tasks (job
fit scoring, resume tailoring, QA, weekly market analysis) — it is NOT an
autonomous Claude Code agent with broad tool access. See
`app/claude_provider.py`'s module docstring for why an unattended Claude
Code agent was tried and abandoned — don't reintroduce that pattern here.

This directory is a subdirectory of the `job-hunt-starter` git repo. Paths
and git operations account for that: `docker-compose.yml` mounts the whole
parent repo (`..:/repo`), not just this directory, because git needs to see
the real repo root to resolve this as a subdirectory correctly.

## Commands

Local setup:
```bash
cd job-hunt-app
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then fill in real values
```

Tests:
```bash
python -m pytest                                    # full suite
python -m pytest tests/test_discovery.py             # one file
python -m pytest tests/test_discovery.py -k greenhouse  # by name
```
There is no linter/formatter configured in this repo currently.

Run the pipeline locally (no Docker required):
```bash
python -m app.runner --dry-run          # discover + score + report only; no Claude calls, no resumes, no git
python -m app.runner --test-source greenhouse   # exercise one discovery adapter and print results, then exit
python -m app.runner                    # full run: discovery -> scoring -> resume generation -> report -> git push
python -m app.runner --limit 0          # score the entire unscored backlog instead of the default cap (see DEFAULT_SCORING_LIMIT in app/runner.py)
python -m app.send_digest               # send today's already-saved pending email digest, if any (see "Email digest" below)
```

Docker:
```bash
docker compose build
docker compose run --rm job-hunt --dry-run
docker compose run --rm job-hunt        # real run; needs ANTHROPIC_API_KEY, GITHUB_REPO, secrets/github_deploy_key
```

Scheduling (see SCHEDULING.md): `scripts/run.sh` and
`scripts/send_digest.sh` run via Docker or plain Python (`RUNNER=docker|native`,
auto-detected); `scripts/schedule.sh` (cron) and `scripts/schedule.ps1`
(Windows) install the daily schedule; `deploy/github-actions.yml` is a
workflow template. `GIT_PUSH=false` turns off git commit/push.

Environment/config sanity check (Docker, Python, git, SQLite writability,
required `profile/`/`config/` files, presence of required env vars, network
reachability to api.anthropic.com and Greenhouse):
```bash
bash scripts/healthcheck.sh
```

## Architecture

`app/runner.py` (`python -m app.runner`) is the single orchestrator. It runs
these stages in order, and is designed so that one stage's per-item failure
never aborts the run (only an infrastructure-level failure does):

1. **Discovery** (`app/discovery/`) — each enabled source in
   `config/sources.yaml` implements the `JobSource` interface
   (`app/discovery/base.py`: `discover_jobs()` returns normalized `Job`s or
   raises `SourceUnavailableError`). `registry.discover_all()` calls every
   enabled source through `safe_discover()`, which catches both
   `SourceUnavailableError` and unexpected exceptions per-source so one dead
   source doesn't kill discovery. Greenhouse, Lever and Adzuna search are
   real; Ashby/Workday are stubs that honestly report themselves
   unavailable. A source must only use legitimate access methods — no
   CAPTCHA-solving, auth bypass, or robots.txt violations (enforced by
   convention, not code).

2. **Normalize + dedupe** (`app/models.py` + `app/database.py`) — `Job` has
   a three-tier identity: `dedup_key` (source+source_id, strongest signal),
   `canonical_url_key` (URL with tracking params like `utm_*` stripped, but
   other query params kept — some boards encode the real job ID in the
   query string), and `fuzzy_key` (normalized company+title+location, a
   fallback signal only, never used alone to discard a posting).
   `Database.dedupe_and_insert()` checks and inserts every job within one
   transaction (a prior per-job-connection loop was a real perf bug on
   slow filesystems).

3. **Scoring backlog selection** (`Database.get_unscored_jobs`) — scoring
   pulls from the *entire* unscored backlog in SQLite (jobs with no
   `fit_analyses` row), not just what was discovered this run, ordered
   oldest-first (FIFO). `--limit` (default `DEFAULT_SCORING_LIMIT` in
   `app/runner.py`) caps how many get scored via Claude in one run without
   ever losing the rest — they simply carry over to the next run. Before
   hitting Claude at all, `target_titles`/`exclude_titles` in
   `config/preferences.yaml` cheaply pre-filter the backlog by title
   substring match, so the daily run doesn't spend a Claude call scoring
   obviously-irrelevant postings.

4. **Matching** (`app/matching/scorer.py` + `claude_matcher.py`) — for each
   backlog job, calls the Claude provider with the candidate's profile
   (`app/matching/scorer.load_profile_texts`, reading `profile/*.md`) to
   produce a `FitAnalysis` (score 0-100 + classification
   PRIORITY/APPLY/CONSIDER/STRETCH/IGNORE via thresholds in
   `config/scoring.yaml`), saved to the `fit_analyses` table.

5. **Resume generation** (`app/resume/builder.py` -> `qa.py` -> `docx.py`) —
   only for jobs whose score clears `scoring.yaml`'s `auto_build_threshold`
   (mirrors the auto-build rule in the top-level CLAUDE.md).
   `builder.py`'s system prompt hard-constrains the model to select/rephrase
   only from the supplied profile text, never invent facts; `qa.py`
   independently checks the result before `docx.py` renders it. A QA
   failure preserves the job/fit-analysis/QA markdown for debugging but
   does **not** write a `resume.docx`.

6. **Daily report** (`app/reports/daily.py`) — writes a `RunSummary` to
   `output/reports/daily/`; `weekly.py` is a separate, less-wired-in
   strategist report.

6b. **Email digest, split across two scheduled tasks** (`app/notifications/
   email.py` + `app/send_digest.py`) — the pipeline run only *saves* a rendered
   Priority/Apply/Consider digest to `output/pending-email/{date}.json`
   (`save_pending_digest`); it does not send it. A second scheduled task
   runs `app/send_digest.py` (via `scripts/send_digest.sh`), which reads
   that file and sends it immediately via Resend. The split exists because
   Resend's `scheduled_at` requires a verified sending domain, which the
   free sandbox sender (`onboarding@resend.dev`) doesn't have.
   RESEND_API_KEY/EMAIL_TO missing just skips sending, same non-fatal
   philosophy as a failed discovery source.

7. **Git automation** (`app/github/git.py`) — commits and pushes every
   changed path (job artifacts + daily report) back to the repo so results
   land in GitHub without a human touching git. Never invoked in `--dry-run`.

**Provider abstraction** (`app/claude_provider.py`) is the *only* place
allowed to talk to Claude directly — two interchangeable backends selected
by `CLAUDE_PROVIDER`: `"api"` (direct Anthropic API, for the unattended
schedule) and `"claude_code"` (shells out to a single foreground `claude -p`
call using your Claude subscription — interactive/supervised use only, per the
module's docstring; never wire this to the unattended daily run).

**Config layering**: `config/*.yaml` (sources/scoring/preferences, committed,
no secrets) + `profile/*.md` (the candidate's career facts, a copy of the
top-level `career/` files) + `.env`/mounted secrets (never committed) are
all loaded through `app/config.py`'s `Settings.load()`.

**Persistence**: a single SQLite file (`app/database.py`, `data/job_hunt.db`)
with four tables — `jobs`, `fit_analyses`, `resumes`, `run_log` — is the only
state carried between runs.

## Relationship to the top-level `career/` workspace

`../` (the repo root) holds the markdown/CSV resume workspace for
interactive work with Claude Code. Its `career/` files are the canonical
career facts; this project's `/profile/*.md` is a copy. If facts change,
update both so they don't drift apart.

## Core rules (do not violate)

- **Never invent career facts.** Employers, titles, dates, metrics, scope —
  only what's in `/profile`. This is enforced by prompt design in
  `app/resume/builder.py` and checked by `app/resume/qa.py`, but any code
  change here should preserve that invariant.
- **Never bypass access controls to discover jobs.** No CAPTCHA-solving, no
  auth bypass, no anti-bot circumvention, no robots.txt violations, no
  scraping a site whose ToS forbids it. See `app/discovery/base.py` — a
  source that can't be accessed legitimately reports itself unavailable and
  the pipeline continues without it.
- **Never let the system autonomously apply to a job or contact anyone.**
  This pipeline discovers, scores, and drafts — a human decides
  what to actually submit.
- **Never commit secrets.** `.env`, deploy keys, API keys stay out of git —
  see `.gitignore` and `.env.example`.
- **One failure should not crash the whole run.** A source failing, one
  job's fit analysis failing, or one resume's QA failing should be logged
  and the run continues — see `app/runner.py`'s resilience design.

## Working on this repo

- Run tests before considering a change done: `python -m pytest`
- Run `bash scripts/healthcheck.sh` after any config/dependency change.
- Prefer extending an existing discovery adapter (`app/discovery/`) over a
  one-off script when adding a new job source — implement the `JobSource`
  interface in `app/discovery/base.py`.
- Keep `app/claude_provider.py` as the only place that talks to Claude
  directly — don't scatter raw API calls through the codebase.
- Follow the phased build order in the original spec (repository/Docker/
  config first, then discovery, then matching, then resume generation, then
  git automation, then weekly strategist) if extending this significantly —
  don't skip straight to later phases while an earlier one is broken.
