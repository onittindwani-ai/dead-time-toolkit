"""Command line: python3 -m deadtime <command>. Nothing here sends anything anywhere."""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from . import __version__
from .compare import compare_summaries
from .csvio import EventsFileError, _delimiter, _header_map, load_holidays, read_events
from .email_import import EmailImportError, email_to_events
from .metrics import analyze, summarize
from .model import EventData, JobResult
from .report import write_reports
from .rules import RulesError, classify, load_rules
from .timeparse import TimeParseError, local_naive, parse_offset, parse_time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_RULES = os.path.join(ROOT, "config", "wait_rules.json")
DEFAULT_HOLIDAYS = os.path.join(ROOT, "config", "holidays.txt")


def _setup(args: argparse.Namespace) -> Tuple[timedelta, Set[str], Optional[List[Dict[str, Any]]]]:
    offset = parse_offset(args.tz_offset)
    holidays = load_holidays(args.holidays) if args.holidays else set()
    rules = None
    if args.rules and args.rules.lower() != "none":
        rules = load_rules(args.rules)
    return offset, holidays, rules


def _filter_window(jobs: Sequence[JobResult], since: Optional[str], until: Optional[str], offset: timedelta) -> List[JobResult]:
    if not since and not until:
        return list(jobs)
    lo = parse_time(since, offset) if since else None
    hi = parse_time(until, offset) if until else None
    out = []
    for j in jobs:
        if j.first_start is None:
            continue
        day = local_naive(j.first_start, offset).replace(hour=0, minute=0, second=0)
        if lo and day < local_naive(lo, offset).replace(hour=0, minute=0, second=0):
            continue
        if hi and day > local_naive(hi, offset).replace(hour=0, minute=0, second=0):
            continue
        out.append(j)
    return out


def build(args: argparse.Namespace, path: str) -> Tuple[Dict[str, Any], List[JobResult], EventData]:
    offset, holidays, rules = _setup(args)
    data = read_events(path, offset)
    classifier = (lambda p: classify(p, rules)) if rules else None
    jobs = analyze(data, offset, holidays, classifier)
    jobs = _filter_window(jobs, getattr(args, "since", None), getattr(args, "until", None), offset)
    as_of = parse_time(args.as_of, offset) if getattr(args, "as_of", None) else None
    summary = summarize(jobs, as_of=as_of, top=args.top, include_incomplete=args.include_incomplete)
    return summary, jobs, data


def _add_common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--tz-offset", default="+00:00", help="team time zone for times without one, like +05:30 (default +00:00)")
    p.add_argument("--rules", default=DEFAULT_RULES if os.path.exists(DEFAULT_RULES) else None,
                   help="rules file that sorts pauses (default config/wait_rules.json; 'none' to turn off)")
    p.add_argument("--holidays", default=DEFAULT_HOLIDAYS if os.path.exists(DEFAULT_HOLIDAYS) else None,
                   help="file with one holiday date per line (default config/holidays.txt)")
    p.add_argument("--top", type=int, default=10, help="how many single pauses to list (default 10)")
    p.add_argument("--include-incomplete", action="store_true", help="also measure jobs that have missing times (off by default)")


def cmd_report(args: argparse.Namespace) -> int:
    summary, jobs, data = build(args, args.events)
    paths = write_reports(args.out_dir, summary, jobs, data, args.title, os.path.basename(args.events),
                          synthetic=args.synthetic, formats=args.format)
    print(summary["verdict"])
    for step in summary["start_here"]:
        print("  - " + step)
    for key in ("markdown", "html", "summary", "pauses", "jobs", "issues"):
        if key in paths:
            print("wrote %s" % paths[key])
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    offset = parse_offset(args.tz_offset)
    data = read_events(args.events, offset)
    jobs = len({s.job_id for s in data.steps})
    print("%d rows read, %d jobs, %d exact duplicates removed, %d rows skipped." % (
        data.rows_read, jobs, data.duplicates_removed, data.dropped_rows))
    if not data.issues:
        print("No problems found.")
        return 0
    for issue in data.issues[:50]:
        print("row %d, job %s: %s. %s" % (issue.row, issue.job_id or "(none)", issue.kind, issue.detail))
    if len(data.issues) > 50:
        print("... and %d more (run report to get issues.csv)." % (len(data.issues) - 50))
    return 0


def cmd_email(args: argparse.Namespace) -> int:
    stats = email_to_events(
        args.inputs, args.roles, args.out, job_pattern=args.job_id_pattern,
        assumed_minutes=args.assumed_work_minutes,
        external_roles=[r for r in args.external_roles.split(",") if r.strip()],
        default_offset=parse_offset(args.tz_offset),
    )
    print("%(messages)d messages became %(jobs)d jobs. %(unmapped_senders)d senders had no role (set to 'unknown', "
          "address dropped). %(skipped_blocks)d blocks could not be read." % stats)
    print("Working time for internal replies is ASSUMED at %g minutes each. Change it with --assumed-work-minutes." % args.assumed_work_minutes)
    print("wrote %s" % args.out)
    return 0


def cmd_compare(args: argparse.Namespace) -> int:
    before, _, _ = build(args, args.before)
    after, _, _ = build(args, args.after)
    text = compare_summaries(before, after, args.title)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(text)
        print("wrote %s" % args.out)
    else:
        print(text)
    return 0


def split_events(path: str, date: str, tz_offset: timedelta, out_before: str, out_after: str) -> Dict[str, int]:
    """Split whole jobs by the day they started: before DATE goes to one file, DATE and later to the other."""
    offset = tz_offset
    cut = parse_time(date, offset)
    if cut is None:
        raise TimeParseError("A split date is needed, like 2026-04-01.")
    data = read_events(path, offset)
    first: Dict[str, datetime] = {}
    for s in data.steps:
        for t in (s.start, s.end):
            if t is not None and (s.job_id not in first or t < first[s.job_id]):
                first[s.job_id] = t
    side = {job: ("before" if t < cut else "after") for job, t in first.items()}
    with open(path, newline="", encoding="utf-8-sig") as handle:
        text = handle.read()
    delim = _delimiter(text.splitlines()[0])
    rows = list(csv.reader(io.StringIO(text, newline=""), delimiter=delim))
    idx = _header_map(rows[0])["job_id"]
    for target in (out_before, out_after):
        os.makedirs(os.path.dirname(os.path.abspath(target)), exist_ok=True)
    counts = {"before_jobs": 0, "after_jobs": 0, "before_rows": 0, "after_rows": 0, "unplaced_rows": 0}
    with open(out_before, "w", newline="", encoding="utf-8") as fb, open(out_after, "w", newline="", encoding="utf-8") as fa:
        wb, wa = csv.writer(fb), csv.writer(fa)
        wb.writerow(rows[0])
        wa.writerow(rows[0])
        for row in rows[1:]:
            if not any(c.strip() for c in row):
                continue
            job = row[idx].strip() if idx < len(row) else ""
            target = side.get(job)
            if target == "before":
                wb.writerow(row)
                counts["before_rows"] += 1
            elif target == "after":
                wa.writerow(row)
                counts["after_rows"] += 1
            else:
                counts["unplaced_rows"] += 1
    counts["before_jobs"] = sum(1 for v in side.values() if v == "before")
    counts["after_jobs"] = sum(1 for v in side.values() if v == "after")
    return counts


def cmd_split(args: argparse.Namespace) -> int:
    counts = split_events(args.events, args.date, parse_offset(args.tz_offset), args.out_before, args.out_after)
    print("%(before_jobs)d jobs (%(before_rows)d rows) before, %(after_jobs)d jobs (%(after_rows)d rows) on or after the date. "
          "%(unplaced_rows)d rows had no usable time and were left out of both." % counts)
    print("wrote %s and %s" % (args.out_before, args.out_after))
    return 0


def cmd_demo(args: argparse.Namespace) -> int:
    manifest = os.path.join(ROOT, "data", "datasets.json")
    if not os.path.exists(manifest):
        raise EventsFileError("The sample data was not found at %s. Run this from the kit folder." % manifest)
    with open(manifest, encoding="utf-8") as handle:
        datasets = json.load(handle)["datasets"]
    for ds in datasets:
        sub = argparse.Namespace(**vars(args))
        sub.tz_offset = ds["tz_offset"]
        path = os.path.join(ROOT, "data", ds["file"])
        summary, jobs, data = build(sub, path)
        out = os.path.join(args.out_dir, ds["name"])
        write_reports(out, summary, jobs, data, ds["title"], ds["file"], synthetic=True)
        print("%s: %s" % (ds["title"], summary["verdict"]))
        print("  wrote %s" % os.path.join(out, "report.html"))
    return 0


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -m deadtime",
        description="Measure where a job's time goes: working time against waiting time. Reads files, sends nothing.",
    )
    parser.add_argument("--version", action="version", version="deadtime " + __version__)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("report", help="read an events CSV and write the reports")
    p.add_argument("events", help="events CSV (job_id, role, step, started, finished, wait_reason)")
    _add_common(p)
    p.add_argument("--out-dir", default="results", help="folder for the report files (default results)")
    p.add_argument("--title", default="Dead time report")
    p.add_argument("--format", choices=["both", "md", "html"], default="both")
    p.add_argument("--since", help="only jobs that started on or after this date (YYYY-MM-DD)")
    p.add_argument("--until", help="only jobs that started on or before this date (YYYY-MM-DD)")
    p.add_argument("--as-of", help="measure how long open jobs have been quiet up to this time (default: latest time in the file)")
    p.add_argument("--synthetic", action="store_true", help="label the report as made up sample data")
    p.set_defaults(func=cmd_report)

    p = sub.add_parser("check", help="only look for problems in an events CSV")
    p.add_argument("events")
    p.add_argument("--tz-offset", default="+00:00")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("email-to-events", help="turn an email thread export into an events CSV")
    p.add_argument("inputs", nargs="+", help=".eml files, a folder of .eml files, .mbox files or a plain text export")
    p.add_argument("--roles", required=True, help="CSV with columns pattern,role")
    p.add_argument("--out", required=True, help="events CSV to write")
    p.add_argument("--job-id-pattern", help="regular expression for a job id in the subject, like INQ-[0-9]+")
    p.add_argument("--assumed-work-minutes", type=float, default=5.0, help="assumed working time per internal reply (default 5)")
    p.add_argument("--external-roles", default="customer", help="comma list of roles that are outside the team (default customer)")
    p.add_argument("--tz-offset", default="+00:00", help="time zone for dates that have none")
    p.set_defaults(func=cmd_email)

    p = sub.add_parser("compare", help="compare two events files, before and after a change")
    p.add_argument("before")
    p.add_argument("after")
    _add_common(p)
    p.add_argument("--title", default="Before and after")
    p.add_argument("--out", help="write the comparison to this file instead of printing it")
    p.set_defaults(func=cmd_compare)

    p = sub.add_parser("split", help="split an events file into jobs that started before a date and on or after it")
    p.add_argument("events")
    p.add_argument("--date", required=True, help="the day of the change, like 2026-04-01")
    p.add_argument("--out-before", default="work/before.csv")
    p.add_argument("--out-after", default="work/after.csv")
    p.add_argument("--tz-offset", default="+00:00")
    p.set_defaults(func=cmd_split)

    p = sub.add_parser("demo", help="run the tool on the three made up sample datasets")
    _add_common(p)
    p.add_argument("--out-dir", default="results/demo")
    p.set_defaults(func=cmd_demo)
    return parser


def fix_argv(argv: Sequence[str]) -> List[str]:
    """argparse reads '-05:00' as a flag. Glue it to its option so '--tz-offset -05:00' works."""
    out: List[str] = []
    glue = False
    for item in argv:
        if glue and item.startswith("-"):
            out[-1] = out[-1] + "=" + item
        else:
            out.append(item)
        glue = item == "--tz-offset"
    return out


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = make_parser()
    args = parser.parse_args(fix_argv(sys.argv[1:] if argv is None else argv))
    try:
        return args.func(args)
    except (EventsFileError, RulesError, TimeParseError, EmailImportError) as exc:
        print("Problem: %s" % exc, file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("Stopped.", file=sys.stderr)
        return 130
