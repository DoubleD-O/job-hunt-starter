# Running it every day

The pipeline does two things on a schedule:

1. **Daily run** (`scripts/run.sh`) — finds new jobs, scores them, drafts
   resumes for strong matches, writes a report and saves the email digest.
   It can take a while, so run it overnight (e.g. 01:00).
2. **Email** (`scripts/send_digest.sh`) — sends the digest saved by the run.
   Schedule it for when you want the email (e.g. 07:00).

Pick whichever setup matches what you have. They all run the same code.

| You have… | Use | Needs to be switched on? |
|---|---|---|
| A Synology NAS | [A. Synology Task Scheduler](#a-synology-nas) | NAS on |
| A Linux box, Mac, Raspberry Pi or other NAS | [B. cron](#b-linux-macos-or-another-nas-cron) | that machine on |
| Only a Windows PC | [C. Windows Task Scheduler](#c-windows-pc) | PC on (catches up when it wakes) |
| Nothing always-on | [D. GitHub Actions](#d-github-actions-no-machine-needed) | nothing |
| You'd rather run it by hand | [E. On demand](#e-on-demand) | – |

## Before you schedule anything (all options)

1. Fill in `config/preferences.yaml` and `profile/*.md`.
2. Copy `.env.example` to `.env` and set at least `ANTHROPIC_API_KEY` and
   `CLAUDE_PROVIDER=api`. **Unattended runs must use `api`**, not
   `claude_code` (see `app/claude_provider.py`).
3. Email (optional): set `RESEND_API_KEY` and `EMAIL_TO` — see "Daily email
   digest" in `README.md` — and check with `python -m app.send_digest --test`.
4. Git (optional): the run commits its results to your repo. If you don't
   want that, set `GIT_PUSH=false` and skip `GITHUB_REPO` and the deploy key.
5. Do a dry run (no Claude calls, no email, no git) and read the report:
   `bash scripts/run.sh --dry-run`, then `output/reports/daily/<today>.md`.

`run.sh` and `send_digest.sh` use Docker if `docker compose` works,
otherwise plain Python (`.venv/bin/python`, or `python3`). Force one with
`RUNNER=docker` or `RUNNER=native`.

**Cost:** each run scores up to 30 new jobs (`DEFAULT_SCORING_LIMIT` in
`app/runner.py`) with the Anthropic API. Check your usage after the first
few days and lower the limit if needed (`--limit N`).

---

## A. Synology NAS

This is the setup the pipeline was built and tested on.

1. **Install Container Manager** (Package Center). It provides Docker.
2. **Put the repo on the NAS**, e.g. in `/volume1/docker/job-hunt-starter`.
   Either clone it from a computer onto a shared folder, or over SSH (DSM has
   no git, so use a throwaway container):
   ```bash
   cd /volume1/docker
   sudo /usr/local/bin/docker run --rm -v "$PWD:/work" -w /work alpine/git clone <your-repo-url> job-hunt-starter
   ```
3. **Add `.env`** (and `secrets/github_deploy_key` if `GIT_PUSH=true`) in
   `job-hunt-starter/job-hunt-app/`.
4. **Build and test over SSH:**
   ```bash
   cd /volume1/docker/job-hunt-starter/job-hunt-app
   sudo /usr/local/bin/docker compose build
   sudo DOCKER=/usr/local/bin/docker bash scripts/run.sh --dry-run
   ```
5. **Create two tasks** in DSM: Control Panel → Task Scheduler → Create →
   Scheduled Task → User-defined script.

   | | Daily run | Email |
   |---|---|---|
   | General → User | `root` | `root` |
   | Schedule | Daily, 01:00 | Daily, 07:00 |
   | Task Settings → Run command | `DOCKER=/usr/local/bin/docker bash /volume1/docker/job-hunt-starter/job-hunt-app/scripts/run.sh` | `DOCKER=/usr/local/bin/docker bash /volume1/docker/job-hunt-starter/job-hunt-app/scripts/send_digest.sh` |

   Tick "Send run details by email" if you want DSM to tell you when a task
   fails. Then select the task and click **Run** once to check it.

Synology notes:
- **Why root:** Synology's folder permissions blocked a non-root container
  user from the mounted repo (see the Dockerfile comment). If you'd rather
  not run the task as root, use a user with passwordless `sudo` for docker
  and put `DOCKER="sudo -n /usr/local/bin/docker" bash …/run.sh` as the command.
- **Don't edit `/etc/crontab`** for this — DSM rewrites it. Use Task Scheduler.
- **git pull:** with no git on DSM, `run.sh` pulls through an `alpine/git`
  container. For a private repo that needs credentials, either set up a
  deploy key for it or put `GIT_PULL=false` in front of the command and
  update the files on the NAS yourself.
- Times are the NAS's timezone (Control Panel → Regional Options).

## B. Linux, macOS or another NAS (cron)

On the machine that will run it:

```bash
cd job-hunt-starter/job-hunt-app
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # skip if using Docker
bash scripts/schedule.sh install --run 01:00 --email 07:00
```

- `bash scripts/schedule.sh show` lists what's installed; `remove` deletes it.
- `--email none` schedules the run only.
- To force a runner, set it when installing:
  `RUNNER=native bash scripts/schedule.sh install`.
- Logs go to `logs/schedule.log`.
- On a Mac, cron needs **Full Disk Access** if the repo is in Documents or
  Desktop (System Settings → Privacy & Security), or keep the repo elsewhere.
  Like any computer, it has to be awake at the scheduled time.

## C. Windows PC

In PowerShell, from `job-hunt-starter\job-hunt-app`:

```powershell
python -m venv .venv; .venv\Scripts\pip install -r requirements.txt
powershell -ExecutionPolicy Bypass -File scripts\schedule.ps1 install -RunAt 01:00 -EmailAt 07:00
```

- `schedule.ps1 show` / `schedule.ps1 remove` / add `-WhatIf` to preview.
- `-Runner docker` uses Docker Desktop instead of the venv.
- The tasks run as you, while you're logged in. If the PC was off or asleep
  at 01:00, the run starts as soon as it's back on.
- Logs go to `logs\schedule.log`.

## D. GitHub Actions (no machine needed)

GitHub runs it for you once a day. Free for private repos within GitHub's
monthly Actions minutes (a run takes a few minutes to ~1 hour, depending on
how many jobs get scored).

1. Copy `deploy/github-actions.yml` to `.github/workflows/job-hunt.yml` at
   the **root** of your own **private** copy of the repo, and push it.
2. Add secrets under Settings → Secrets and variables → Actions:
   `ANTHROPIC_API_KEY` (required), and optionally `ADZUNA_APP_ID`,
   `ADZUNA_APP_KEY`, `RESEND_API_KEY`, `EMAIL_TO`. Optional variables:
   `TRACKER_URL`, `TZ`.
3. Actions tab → "job-hunt daily" → **Run workflow** to test it.
4. Change the `cron:` line to your preferred time. It's in **UTC**.

Notes: the email is sent straight after the run, not at a separate time.
Results are committed back to the repo by the workflow (no deploy key
needed). The job database is kept in the Actions cache; if it expires
(after 7 days without a run), jobs already seen may be scored again once.

## E. On demand

Run it when you feel like it:

```bash
bash scripts/run.sh            # or: python -m app.runner
bash scripts/send_digest.sh    # or: python -m app.send_digest
```

---

## Also schedule the tracker page (optional)

The Job Hunt HQ tracker is published by Claude, not by this pipeline. In
the Claude desktop app, create a scheduled task (e.g. every morning) with
the prompt "Run the update-tracker skill", set to work in the repo folder.

## Troubleshooting

- **Nothing happened:** check `logs/schedule.log` (B, C), DSM's task
  history (A), or the Actions run log (D). The app's own log is
  `logs/job-hunt.log`.
- **Exit code 2:** `ANTHROPIC_API_KEY` is missing.
- **Exit code 3:** git push failed. Results are still saved locally; fix
  the deploy key or set `GIT_PUSH=false`.
- **No email:** run `python -m app.send_digest --test`. With Resend's free
  sender, `EMAIL_TO` must be the address you signed up with.
- **Run is slow or costly:** lower the number of jobs scored per run with
  `--limit`, or narrow `target_titles` in `config/preferences.yaml`.
