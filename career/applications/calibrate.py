#!/usr/bin/env python3
"""Does the fit score predict YOUR outcomes? Plain counting, no AI.

Usage: python career/applications/calibrate.py [applications.csv] [--min-n 5]

Reads every row with a `date_applied`, groups them by fit band, and reports
how far applications got (`furthest_stage`: none, screen, interview, final,
offer). Applications with no stage after --wait-days (default 21) count as
"no response". Bands with fewer than --min-n applications show "n too small"
instead of a percentage, so a 2-out-of-3 anecdote never looks like a rate.

It only reports. It never changes thresholds or the CSV: you decide what to
do with the evidence (e.g. raise the auto-build threshold in CLAUDE.md § 6
if 70-79 roles never reach interview).
"""
import argparse
import csv
import datetime
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGES = ["none", "screen", "interview", "final", "offer"]
BANDS = [("90-100", 90, 101), ("80-89", 80, 90), ("70-79", 70, 80), ("60-69", 60, 70), ("<60", 0, 60)]


def score(raw):
    raw = (raw or "").strip()
    m = re.fullmatch(r"(\d+)\s*/\s*10", raw)
    if m:
        return int(m.group(1)) * 10
    return int(raw) if re.fullmatch(r"\d{1,3}", raw) else None


def parse_date(raw):
    try:
        return datetime.date.fromisoformat((raw or "").strip())
    except ValueError:
        return None


def stage(raw):
    s = (raw or "").strip().lower()
    return s if s in STAGES else "none"


def load(src):
    with open(src, newline="", encoding="utf8") as f:
        return [r for r in csv.DictReader(f) if (r.get("company") or "").strip()]


def report(rows, today, min_n=5, wait_days=21):
    applied = [r for r in rows if parse_date(r.get("date_applied"))]
    lines = [f"Applications with a date_applied: {len(applied)} (of {len(rows)} rows logged)"]
    skipped = [r for r in applied if score(r.get("fit_score")) is None]
    if skipped:
        lines.append(f"Skipped (no fit score): {len(skipped)}")
    lines.append("")
    lines.append(f"{'Fit band':<9} {'n':>3}  {'screen+':>10}  {'interview+':>10}  {'offer':>8}  {'no response':>11}  {'waiting':>7}")
    pct = lambda k, n: f"{k}/{n} {round(100 * k / n)}%" if n >= min_n else f"{k}/{n} (n<{min_n})"
    for name, lo, hi in BANDS:
        band = [r for r in applied if (s := score(r.get("fit_score"))) is not None and lo <= s < hi]
        if not band:
            continue
        idx = [STAGES.index(stage(r.get("furthest_stage"))) for r in band]
        settled = [r for r, i in zip(band, idx)
                   if i > 0 or (today - parse_date(r["date_applied"])).days >= wait_days]
        waiting = len(band) - len(settled)
        n = len(settled)
        if n == 0:
            lines.append(f"{name:<9} {len(band):>3}  {'-':>10}  {'-':>10}  {'-':>8}  {'-':>11}  {waiting:>7}")
            continue
        sidx = [STAGES.index(stage(r.get("furthest_stage"))) for r in settled]
        screen = sum(i >= 1 for i in sidx)
        interview = sum(i >= 2 for i in sidx)
        offer = sum(i == 4 for i in sidx)
        silent = sum(i == 0 for i in sidx)
        lines.append(f"{name:<9} {n:>3}  {pct(screen, n):>10}  {pct(interview, n):>10}  {pct(offer, n):>8}  {pct(silent, n):>11}  {waiting:>7}")
    lines.append("")
    lines.append(f"Rates use applications that got a response or are older than {wait_days} days; "
                 f"'waiting' are newer with no response yet. Bands under {min_n} show counts only.")
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description="Fit score vs outcome report (deterministic).")
    p.add_argument("src", nargs="?", default=str(HERE / "applications.csv"))
    p.add_argument("--min-n", type=int, default=5)
    p.add_argument("--wait-days", type=int, default=21)
    a = p.parse_args()
    print(report(load(a.src), datetime.date.today(), a.min_n, a.wait_days))


if __name__ == "__main__":
    main()
