"""Read an events CSV: one row per role doing one step of one job.

Required columns: job_id, role, step, started, finished.
Optional columns: wait_reason (why the job waited BEFORE this step), note.
Nothing is guessed. A row that cannot be used is kept in the issues list with
its row number, and its job is marked incomplete.
"""
from __future__ import annotations

import csv
import io
import re
from datetime import timedelta
from typing import Dict, List, Optional, Set, Tuple

from .model import EventData, Issue, Step
from .timeparse import TimeParseError, format_utc, parse_time

ALIASES = {
    "job_id": ["job_id", "job", "jobid", "id", "ticket", "ticket_id", "case", "case_id"],
    "role": ["role", "team_member_role", "team_role", "owner_role"],
    "step": ["step", "stage", "task", "activity"],
    "started": ["started", "start", "started_at", "start_time"],
    "finished": ["finished", "finish", "finished_at", "ended", "end", "end_time", "finish_time"],
    "wait_reason": ["wait_reason", "waiting_reason", "reason", "wait"],
    "note": ["note", "notes", "comment"],
}
REQUIRED = ["job_id", "role", "step", "started", "finished"]


class EventsFileError(ValueError):
    """The file cannot be read at all (missing columns, empty, unreadable)."""


def normalize_label(text: str, empty: str = "unknown") -> str:
    """Roles and steps: trim, lower case, spaces and slashes become underscores."""
    value = re.sub(r"[\s/\-]+", "_", (text or "").strip().lower()).strip("_")
    return value or empty


def _header_map(header: List[str]) -> Dict[str, int]:
    cleaned = [re.sub(r"[\s\-]+", "_", h.strip().lower()) for h in header]
    mapping: Dict[str, int] = {}
    for canonical, names in ALIASES.items():
        for name in names:
            if name in cleaned:
                mapping[canonical] = cleaned.index(name)
                break
    missing = [c for c in REQUIRED if c not in mapping]
    if missing:
        raise EventsFileError(
            "The events file is missing column(s): %s. Found: %s. "
            "See docs/DATA-FORMAT.md." % (", ".join(missing), ", ".join(h.strip() for h in header))
        )
    return mapping


def _delimiter(first_line: str) -> str:
    counts = {d: first_line.count(d) for d in (",", ";", "\t")}
    best = max(counts, key=lambda d: counts[d])
    return best if counts[best] > 0 else ","


def read_events(path: str, tz_offset: timedelta = timedelta(0)) -> EventData:
    try:
        handle = open(path, newline="", encoding="utf-8-sig")
    except OSError as exc:
        raise EventsFileError("Cannot open %s: %s" % (path, exc.strerror or exc))
    with handle:
        text = handle.read()
    if not text.strip():
        raise EventsFileError("The events file %s is empty." % path)
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=_delimiter(text.splitlines()[0]))
    rows = []   # (first line number of the record, cells)
    last = 0
    for cells in reader:
        rows.append((last + 1, cells))
        last = reader.line_num
    mapping = _header_map(rows[0][1])
    data = EventData()
    seen: Set[Tuple[str, ...]] = set()

    def cell(row: List[str], key: str) -> str:
        idx = mapping.get(key)
        if idx is None or idx >= len(row):
            return ""
        return row[idx].strip()

    for line_no, row in rows[1:]:
        if not any(c.strip() for c in row):
            continue
        data.rows_read += 1
        job_id = cell(row, "job_id")
        if not job_id:
            data.issues.append(Issue(line_no, "", "missing_job_id", "Row has no job id; it was skipped."))
            data.dropped_rows += 1
            continue
        role = normalize_label(cell(row, "role"))
        if not cell(row, "role"):
            data.issues.append(Issue(line_no, job_id, "missing_role", "No role given; used 'unknown'."))
        step = normalize_label(cell(row, "step"), "step")
        problem = ""
        start = end = None
        try:
            start = parse_time(cell(row, "started"), tz_offset)
            if start is None:
                problem = "missing_start"
        except TimeParseError as exc:
            problem = "unparseable_start"
            data.issues.append(Issue(line_no, job_id, problem, str(exc)))
        try:
            end = parse_time(cell(row, "finished"), tz_offset)
            if end is None and not problem:
                problem = "missing_finish"
            elif end is None:
                pass
        except TimeParseError as exc:
            if not problem:
                problem = "unparseable_finish"
            data.issues.append(Issue(line_no, job_id, "unparseable_finish", str(exc)))
        if problem == "missing_start":
            data.issues.append(Issue(line_no, job_id, problem, "No start time; step left out of the maths."))
        elif problem == "missing_finish":
            data.issues.append(Issue(line_no, job_id, problem, "No finish time; step left out, job marked incomplete."))
        if start and end and end < start:
            problem = "finish_before_start"
            data.issues.append(
                Issue(line_no, job_id, problem, "Finish is before start (often a time zone mix up); step left out.")
            )
        key = (
            job_id, role, step,
            format_utc(start) if start else cell(row, "started"),
            format_utc(end) if end else cell(row, "finished"),
        )
        if key in seen:
            data.duplicates_removed += 1
            data.issues.append(Issue(line_no, job_id, "duplicate_row", "Exact copy of an earlier row; removed."))
            continue
        seen.add(key)
        data.steps.append(
            Step(job_id, role, step, start, end, cell(row, "wait_reason"), cell(row, "note"), line_no, problem)
        )
    if not data.steps:
        raise EventsFileError("No usable rows found in %s." % path)
    return data


def load_holidays(path: Optional[str]) -> Set[str]:
    """One date per line (YYYY-MM-DD). Lines starting with # are comments."""
    if not path:
        return set()
    out: Set[str] = set()
    try:
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                token = line.split("#", 1)[0].strip()
                if not token:
                    continue
                if not re.match(r"^\d{4}-\d{2}-\d{2}$", token):
                    raise EventsFileError("Holiday '%s' must be written YYYY-MM-DD." % token)
                out.add(token)
    except OSError as exc:
        raise EventsFileError("Cannot open holidays file %s: %s" % (path, exc.strerror or exc))
    return out
