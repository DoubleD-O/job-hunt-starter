# job-hunt-app

Automated, Docker-based job-discovery and resume-tailoring pipeline. Run it
daily (cron, a NAS task scheduler, or by hand): it discovers jobs from
legitimate public sources, scores them against your career profile, drafts
tailored resumes for strong matches, QA-checks every generated resume for
fabrication, writes a daily report, and optionally emails you a digest and
commits the results to your private GitHub repo. It never submits an
application or contacts anyone on its own.

This is a conventional Python application that calls the Claude API for
specific reasoning steps — not an autonomous agent with broad tool access.
See `CLAUDE.md` for why that distinction is deliberate.

## Status

Greenhouse, Lever and Adzuna (keyword search) discovery are implemented;
Ashby and Workday are stubs that report themselves unavailable. Matching,
resume generation/QA, the daily report, the email digest and git automation
are implemented and have been run end-to-end. Start with a dry run.

## Local setup

```bash
cd job-hunt-app
python3 -m venv .venv
source .venv/bin/activate   # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill in real values (see **Configuration**
below).

## Running tests

```bash
python -m pytest
```

## Running a dry run locally (no Docker required)

A dry run discovers, scores (skipped — see below), and writes the daily
report. It does **not** call the Anthropic API, generate resumes, or touch
git.

```bash
python -m app.runner --dry-run
cat output/reports/daily/$(date +%Y-%m-%d).md
```

## Testing a single discovery source

```bash
python -m app.runner --test-source greenhouse
```

## Building and running with Docker

```bash
docker compose build
docker compose run --rm job-hunt --dry-run
```

For a real (non-dry-run) run, `.env` needs `ANTHROPIC_API_KEY` and
`GITHUB_REPO` set, and a GitHub deploy key needs to be present at
`secrets/github_deploy_key` (see `.env.example` and
`scripts/install.sh`):

```bash
docker compose run --rm job-hunt
```

## Health check

```bash
bash scripts/healthcheck.sh
```

Checks Docker, Python, git, SQLite writability, required profile/config
files, presence (not values) of required environment variables, and
network reachability to the Anthropic API and Greenhouse's API. Never
prints secret values.

## Configuration

- `config/sources.yaml` — which discovery sources are enabled and which
  companies to check on each.
- `config/scoring.yaml` — scoring weights and classification thresholds.
- `config/preferences.yaml` — target titles/companies and location
  preferences.
- `profile/*.md` — your career facts (blank templates to fill in). These are
  the only facts the Resume Builder Agent is allowed to draw from.
- `.env` (never committed) — secrets: `GITHUB_REPO`, `GITHUB_SSH_KEY`,
  `ANTHROPIC_API_KEY`, `CLAUDE_PROVIDER`, `TZ`, `ADZUNA_APP_ID`/`ADZUNA_APP_KEY`,
  `RESEND_API_KEY`/`EMAIL_TO`. See `.env.example`.

## Git setup

1. Create a **private** GitHub repository for this project.
2. Generate a repo-scoped deploy key (write access) rather than reusing a
   broad personal credential:
   ```bash
   ssh-keygen -t ed25519 -f secrets/github_deploy_key -N "" -C "job-hunt"
   gh repo deploy-key add secrets/github_deploy_key.pub --repo <you>/<repo> --allow-write
   ```
3. Set `GITHUB_REPO` in `.env` to the repo's SSH URL.
4. `git init && git remote add origin <ssh-url> && git add -A && git commit -m "Initial commit" && git push -u origin master`

## Daily email digest

Each run saves a short email: how many jobs were found and scored, and links
to the Priority / Apply / Consider roles with their fit scores. A second
scheduled step sends it, so the email can land in the morning even if the
pipeline runs overnight.

1. Sign up at [resend.com](https://resend.com) (free) **with the address you
   want the email sent to**. The free sender (`onboarding@resend.dev`) only
   delivers to the address the account was created with.
2. Create an API key and add it to `.env`:
   ```
   RESEND_API_KEY=re_...
   EMAIL_TO=you@example.com
   TRACKER_URL=https://claude.ai/artifact/...   # optional, see below
   ```
3. Check it works:
   ```bash
   python -m app.send_digest --test
   ```
4. Schedule `scripts/run.sh` (the pipeline, e.g. 01:00) and
   `scripts/send_digest.sh` (the email, e.g. 07:00). Example crontab:
   ```
   0 1 * * * bash /path/to/job-hunt-starter/job-hunt-app/scripts/run.sh >> /path/to/job-hunt-starter/job-hunt-app/logs/cron.log 2>&1
   0 7 * * * bash /path/to/job-hunt-starter/job-hunt-app/scripts/send_digest.sh >> /path/to/job-hunt-starter/job-hunt-app/logs/cron.log 2>&1
   ```
   No Docker? Run `python -m app.runner` and `python -m app.send_digest`
   from this folder (with the venv's python) on the same schedule instead.

**Linking the tracker.** If you publish your Job Hunt HQ tracker as a
claude.ai artifact (the `update-tracker` skill at the repo root does this),
put its link in `TRACKER_URL` and every email ends with a link to it.



See `scripts/install.sh` for a step-by-step walkthrough (it explains rather
than executes). Summary:

1. Set up `.env` and `secrets/github_deploy_key`.
2. `docker compose build`
3. `bash scripts/healthcheck.sh`
4. `docker compose run --rm job-hunt --dry-run` and inspect the output.
5. Only once that looks right, schedule `scripts/run.sh` daily, and
   optionally `scripts/send_digest.sh` a few hours later for the email.
   Use `CLAUDE_PROVIDER=api` for any unattended run.

## What you need to provide

- **`ANTHROPIC_API_KEY`** — needed for any real (non-dry-run) run.
- **Your profile** — `config/preferences.yaml` (name, contact, target
  titles) and every file in `profile/`.
- **Companies to watch** — `config/sources.yaml`.
- **Optional:** a private GitHub repo + deploy key (for git push), Adzuna
  keys (keyword search), Resend key (email digest).

## Known limitations

- Ashby and Workday discovery are stubs. LinkedIn is intentionally not a
  source: no legitimate, permitted access method was available.
- `docker-compose.yml` mounts the whole repo read-write into the container
  (so it can commit/push), so the container can modify any file in it.
- The container runs as root - see the Dockerfile comment for why. Revisit
  if your host doesn't need it.
