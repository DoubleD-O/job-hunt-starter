---
name: update-tracker
description: Rebuild the Job Hunt HQ tracker page from career/applications/applications.csv and publish it as a claude.ai Artifact, updating the same link every time. Use when the user says "update my tracker" or "refresh the HQ", says yes to a refresh another skill offered, or when a scheduled task runs this skill. Publishing needs one of those; never run it unprompted.
---

1. **Build the page.** Run:
   `python career/applications/build_tracker.py --title "<title>" --eyebrow "<eyebrow>"`
   - Title: `<candidate name> Job Hunt HQ`, using `candidate.name` from
     `job-hunt-app/config/preferences.yaml` if it's filled in, else "Job Hunt HQ".
   - Eyebrow: a short line such as "<function> · <level> search · <city>",
     from `career/candidate-profile.md`. Keep it the same between runs.
   It writes `career/applications/tracker.html` and prints the role counts.

2. **Publish it as an Artifact** with the Artifact tool, `file_path` =
   `career/applications/tracker.html`, `icon` = "chart" on the first publish.
   - If `career/applications/tracker-url.txt` exists, pass its URL as `url`
     so the same link is updated (read the artifact first if the tool asks).
   - If it doesn't exist, publish a new artifact and write the returned URL
     into `career/applications/tracker-url.txt` (that file is the link's
     home; `TRACKER_URL` in `job-hunt-app/.env` can point at the same URL so
     the daily email links to it).

3. **Report** the counts by status and the link, in one or two lines.

Notes:
- The page is private by default; the user decides whether to share it.
- Edits made on the page (status, next step, contacts) are saved in that
  browser only. When the user reports a change ("Acme moved to final round"),
  update the row's `status` / `next_step` / `contacts` / `updated` columns in
  `applications.csv` and rerun this skill, so the change is permanent.
- To run this automatically, create a scheduled task in the Claude desktop
  app (e.g. every morning) whose prompt is "Run the update-tracker skill".
