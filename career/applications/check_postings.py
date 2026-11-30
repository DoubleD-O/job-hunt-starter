#!/usr/bin/env python3
"""Is the job posting still open? A cheap check before spending time on it.

Usage:
  python career/applications/check_postings.py <url> [<url> ...]
  python career/applications/check_postings.py            # every live row in applications.csv with a source_url

Prints OPEN, CLOSED or CHECK MANUALLY for each URL, with the reason. It never
edits the CSV - update the row yourself (or ask Claude) after checking.

How it decides (standard library only, one request per URL):
- Greenhouse, Lever, Ashby and Workday links are checked against the job
  board's own public API, which says reliably whether the job still exists.
- Any other link: 404/410, or wording like "no longer accepting
  applications" / "this vacancy has expired", means CLOSED. It's OPEN only
  when the job title from the link appears on the page. Anything else
  (blocked, login wall, JavaScript-only page, search page) means CHECK
  MANUALLY - it never guesses OPEN.
"""
import argparse
import csv
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
TIMEOUT = 15
UA = "Mozilla/5.0 (compatible; job-hunt-starter posting check)"
CLOSED_STATUSES = {"closed", "passed", "offer"}
CLOSED_PATTERNS = [re.compile(p) for p in (
    r"no longer (accepting|taking) (applications|applicants|candidates)",
    r"(job|vacancy|position|posting|role|listing|opening|advert)s? (is |are |was |were |has |have )?(now |been )?"
    r"(no longer (available|active|open|live|listed|posted)|expired|closed|filled|removed|taken down|unpublished)",
    r"(has|have|may have) (now )?(been )?(expired|filled|closed|removed|taken down)",
    r"(job|position|page|posting) (was |is )?not found",
    r"page you are looking for (doesn.?t|does not|no longer) exist",
    r"applications? (are |is )?(now )?closed",
)]
STOPWORDS = {"senior", "lead", "with", "and", "the", "for", "job", "jobs", "apac", "asia", "singapore",
             "remote", "based", "level", "team", "manager", "director"}


def fetch(url, accept="text/html"):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            limit = -1 if "json" in accept else 400_000  # APIs in full; pages only need the top
            return r.status, r.geturl(), r.read(limit).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, url, ""
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return None, url, str(getattr(e, "reason", e))


def by_api(api_url, label):
    code, _, body = fetch(api_url, "application/json")
    if code == 200:
        return "OPEN", f"{label} API lists it"
    if code in (404, 410):
        return "CLOSED", f"{label} API: job not found"
    return "CHECK MANUALLY", f"{label} API returned {code or body}"


def check(url):
    u = urllib.parse.urlparse(url.strip())
    host, parts = u.netloc.lower(), [p for p in u.path.split("/") if p]
    qs = urllib.parse.parse_qs(u.query)

    # Greenhouse: boards.greenhouse.io/<board>/jobs/<id> or job-boards.greenhouse.io/...
    if host.endswith("greenhouse.io") and "jobs" in parts:
        i = parts.index("jobs")
        if i >= 1 and i + 1 < len(parts):
            board, job_id = parts[i - 1], parts[i + 1]
            return by_api(f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{job_id}", "Greenhouse")
    if host.endswith("greenhouse.io") and "for" in qs and "token" in qs:
        return by_api(f"https://boards-api.greenhouse.io/v1/boards/{qs['for'][0]}/jobs/{qs['token'][0]}", "Greenhouse")

    # Lever: jobs.lever.co/<company>/<posting-id>
    if host == "jobs.lever.co" and len(parts) >= 2:
        return by_api(f"https://api.lever.co/v0/postings/{parts[0]}/{parts[1]}", "Lever")

    # Ashby: jobs.ashbyhq.com/<company>/<job-id>
    if host == "jobs.ashbyhq.com" and len(parts) >= 2:
        code, _, body = fetch(f"https://api.ashbyhq.com/posting-api/job-board/{parts[0]}", "application/json")
        if code == 200:
            try:
                ids = {j.get("id") for j in json.loads(body).get("jobs", [])}
            except ValueError:
                ids = None
            if ids is not None:
                return ("OPEN", "Ashby board lists it") if parts[1] in ids else ("CLOSED", "Ashby board no longer lists it")
        return "CHECK MANUALLY", f"Ashby API returned {code or body}"

    # Workday: <tenant>.wdN.myworkdayjobs.com/[locale/]<site>/job/<path>
    if "myworkdayjobs.com" in host and "job" in parts:
        tenant = host.split(".")[0]
        j = parts.index("job")
        site_parts = [p for p in parts[:j] if not re.fullmatch(r"[a-z]{2}-[A-Z]{2}", p)]
        if site_parts:
            api = f"https://{host}/wday/cxs/{tenant}/{site_parts[-1]}/job/{'/'.join(parts[j + 1:])}"
            return by_api(api, "Workday")

    # Anything else: fetch the page and look for evidence either way.
    code, final_url, body = fetch(url)
    if code in (404, 410):
        return "CLOSED", f"page returned {code}"
    if code != 200:
        return "CHECK MANUALLY", f"page returned {code or body} (blocked, login wall or unreachable)"
    visible = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", body)
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", visible)).lower()
    for pat in CLOSED_PATTERNS:
        m = pat.search(text)
        if m:
            return "CLOSED", f'page says "{m.group(0)}"'
    if len(text) < 1500:
        return "CHECK MANUALLY", "page is mostly empty (probably needs JavaScript)"
    if urllib.parse.urlparse(final_url).path.rstrip("/") != u.path.rstrip("/"):
        return "CHECK MANUALLY", f"redirected to {final_url} (often means the job was removed)"
    # Only call it OPEN with positive evidence: the job title from the link is on the page.
    slug = re.sub(r"[^a-z]+", " ", urllib.parse.unquote(u.path).lower())
    words = {w for w in slug.split() if len(w) >= 4 and w not in STOPWORDS}
    if not words:
        return "CHECK MANUALLY", "page loads, but the link has no job title to look for"
    found = sum(w in text for w in words) / len(words)
    if found < 0.6:
        return "CHECK MANUALLY", "page loads, but the job title isn't on it (maybe a listing or search page)"
    return "OPEN", "job title is on the page and nothing says it's closed"


def rows_to_check(src):
    with open(src, newline="", encoding="utf8") as f:
        for r in csv.DictReader(f):
            url = (r.get("source_url") or "").strip()
            if url and (r.get("status") or "").strip().lower() not in CLOSED_STATUSES:
                yield f"{r.get('company', '').strip()} - {r.get('role', '').strip()}", url


def main():
    p = argparse.ArgumentParser(description="Check whether job postings are still open.")
    p.add_argument("urls", nargs="*")
    p.add_argument("--csv", default=str(HERE / "applications.csv"))
    a = p.parse_args()
    items = [(u, u) for u in a.urls] or list(rows_to_check(a.csv))
    if not items:
        print("Nothing to check: pass URLs, or fill in source_url in applications.csv.")
        return 0
    for label, url in items:
        verdict, why = check(url)
        print(f"{verdict:<15} {label}\n{'':<15} {why}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
