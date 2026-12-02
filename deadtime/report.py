"""Write the report files: report.md, report.html, summary.json, pauses.csv, jobs.csv, issues.csv."""
from __future__ import annotations

import csv
import json
import os
from collections import Counter
from typing import Any, Dict, List, Sequence

from .metrics import fmt_duration
from .model import EventData, JobResult
from .report_html import render_html
from .timeparse import format_utc

LIMITS = [
    "This measures how jobs flow, not how people work. Never use it to rank or judge a person.",
    "It shows where time goes. It does not prove that AI saved any time.",
    "Every number comes from your events file. If the file is wrong, the report is wrong.",
    "Pauses are only marked needed or avoidable by your rules file. Everything else is unclassified, and a human decides.",
]


def quality_of(data: EventData) -> Dict[str, Any]:
    counts = Counter(i.kind for i in data.issues)
    return {
        "rows_read": data.rows_read,
        "duplicates_removed": data.duplicates_removed,
        "dropped_rows": data.dropped_rows,
        "issue_counts": dict(sorted(counts.items())),
    }


def _table(headers: Sequence[str], rows: Sequence[Sequence[Any]]) -> str:
    out = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    for row in rows:
        out.append("| " + " | ".join(str(c).replace("|", "/") for c in row) + " |")
    return "\n".join(out)


def render_markdown(summary: Dict[str, Any], title: str, source_name: str, quality: Dict[str, Any]) -> str:
    s = summary
    c = s["classes"]
    lines: List[str] = ["# %s" % title, "", "Read from %s. Made on this device; nothing was sent anywhere." % source_name, ""]
    if quality.get("synthetic"):
        lines += ["**Made up sample data.** These jobs are invented for practice and say nothing about your business.", ""]
    lines += ["## The short version", "", s["verdict"], ""]
    lines += ["- " + step for step in s["start_here"]]
    lines += [
        "", "## Key numbers", "",
        _table(["What", "Number"], [
            ["Jobs measured", "%d of %d read (%d incomplete, left out)" % (s["jobs_used"], s["jobs_total"], s["jobs_incomplete"])],
            ["Typical lead time (the customer's whole wait)", fmt_duration(s["lead_median_s"])],
            ["Slowest tenth of jobs took at least", fmt_duration(s["lead_p90_s"])],
            ["Typical working time", fmt_duration(s["working_median_s"])],
            ["Typical waiting time", fmt_duration(s["waiting_median_s"])],
            ["Jobs where waiting is longer than working", "%d (%.1f%%)" % (s["jobs_waiting_longer"], s["jobs_waiting_longer_share"])],
            ["Waiting that sits on a weekend or holiday", "%.1f%%" % s["nonworking_share_of_wait"]],
            ["Jobs sent back and redone", s["jobs_with_restarts"]],
            ["Jobs with overlapping steps", s["jobs_with_overlap"]],
        ]), "",
        "## Needed or avoidable?", "",
        _table(["Class", "Pauses", "Time", "Share of waiting"], [
            [k.capitalize(), c[k]["pauses"], fmt_duration(c[k]["seconds"]), "%.1f%%" % c[k]["share_of_wait"]]
            for k in ("needed", "avoidable", "unclassified")
        ]), "",
        "Unclassified means no rule matched, so a person decides. The tool never guesses.", "",
        "## Biggest handoffs", "",
    ]
    if s["handoffs"]:
        lines.append(_table(
            ["From", "To", "Pauses", "Total", "Typical", "Longest", "Share of waiting"],
            [[h["from_role"], h["to_role"], h["pauses"], fmt_duration(h["total_s"]), fmt_duration(h["median_s"]),
              fmt_duration(h["max_s"]), "%.1f%%" % h["share_of_wait"]] for h in s["handoffs"][:10]],
        ))
    else:
        lines.append("No pauses found.")
    lines += ["", "## Biggest single pauses", ""]
    if s["top_pauses"]:
        lines.append(_table(
            ["Job", "Handoff", "Pause", "Class", "Reason given"],
            [[p["job_id"], "%s to %s" % (p["from_role"], p["to_role"]), fmt_duration(p["duration_s"]),
              p["class"] + (" (human decides)" if p["needs_human"] else ""), p["wait_reason"] or "no reason given"]
             for p in s["top_pauses"]],
        ))
    else:
        lines.append("No pauses found.")
    if s["open_jobs"]:
        lines += ["", "## Jobs with missing or broken times (left out of the averages)", "",
                  _table(["Job", "Last role seen", "Quiet for", "Problem"],
                         [[o["job_id"], o["last_role"], fmt_duration(o["age_s"]), ", ".join(o["problems"]) or "none"]
                          for o in s["open_jobs"][:10]]),
                  "", "Quiet time is measured up to %s." % s["as_of"]]
    lines += ["", "## Data quality", "",
              "%d rows read, %d exact duplicates removed, %d rows skipped." % (
                  quality.get("rows_read", 0), quality.get("duplicates_removed", 0), quality.get("dropped_rows", 0))]
    for kind, n in sorted(quality.get("issue_counts", {}).items()):
        lines.append("- %s: %d" % (kind, n))
    lines += ["", "## Read this before you act", ""] + ["- " + x for x in LIMITS]
    lines += ["", "Made with the Dead Time Toolkit (https://github.com/onittindwani-ai/dead-time-toolkit), "
                  "an independent kit, not made or endorsed by any AI company.", ""]
    return "\n".join(lines)


def _write_csv(path: str, header: Sequence[str], rows: Sequence[Sequence[Any]]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def write_reports(
    out_dir: str, summary: Dict[str, Any], jobs: Sequence[JobResult], data: EventData,
    title: str, source_name: str, synthetic: bool = False, formats: str = "both",
) -> Dict[str, str]:
    os.makedirs(out_dir, exist_ok=True)
    quality = quality_of(data)
    quality["synthetic"] = synthetic
    paths: Dict[str, str] = {}
    if formats in ("both", "md"):
        paths["markdown"] = os.path.join(out_dir, "report.md")
        with open(paths["markdown"], "w", encoding="utf-8") as handle:
            handle.write(render_markdown(summary, title, source_name, quality))
    if formats in ("both", "html"):
        paths["html"] = os.path.join(out_dir, "report.html")
        with open(paths["html"], "w", encoding="utf-8") as handle:
            handle.write(render_html(summary, title, source_name, quality))
    paths["summary"] = os.path.join(out_dir, "summary.json")
    with open(paths["summary"], "w", encoding="utf-8") as handle:
        json.dump(dict(summary, quality=quality), handle, indent=2, sort_keys=True)
        handle.write("\n")
    paths["pauses"] = os.path.join(out_dir, "pauses.csv")
    _write_csv(paths["pauses"],
               ["job_id", "job_complete", "from_role", "from_step", "to_role", "to_step", "start", "end", "duration_s",
                "nonworking_s", "wait_reason", "class", "rule", "needs_human", "help"],
               [[p.job_id, j.complete, p.from_role, p.from_step, p.to_role, p.to_step, format_utc(p.start), format_utc(p.end),
                 p.duration_s, p.nonworking_s, p.wait_reason, p.klass, p.rule, p.needs_human, " ".join(p.help)]
                for j in jobs for p in j.pauses])
    paths["jobs"] = os.path.join(out_dir, "jobs.csv")
    _write_csv(paths["jobs"],
               ["job_id", "complete", "usable_steps", "total_steps", "restarts", "roles", "first_start", "last_end",
                "lead_s", "working_s", "waiting_s", "overlap_s", "nonworking_wait_s", "pauses", "problems"],
               [[j.job_id, j.complete, j.usable_steps, j.total_steps, j.restarts, " ".join(j.roles),
                 format_utc(j.first_start) if j.first_start else "", format_utc(j.last_end) if j.last_end else "",
                 j.lead_s, j.working_s, j.waiting_s, j.overlap_s, j.nonworking_wait_s, len(j.pauses), " ".join(j.problems)]
                for j in jobs])
    paths["issues"] = os.path.join(out_dir, "issues.csv")
    _write_csv(paths["issues"], ["row", "job_id", "kind", "detail"],
               [[i.row, i.job_id, i.kind, i.detail] for i in data.issues])
    return paths
