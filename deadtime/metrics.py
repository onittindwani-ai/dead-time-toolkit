"""The time maths. Read docs/HOW-THE-NUMBERS-WORK.md for the plain version.

For one job, using only steps that have a real start and finish:
  lead time    = last finish minus first start (the customer's whole wait)
  working time = the union of all step intervals, so steps that overlap or run
                 in parallel are never counted twice
  waiting time = lead time minus working time = the sum of the gaps
Each gap is a PAUSE, attributed to the handoff from the role that finished last
to the role that starts next. Nothing is guessed: a step with a missing or
broken time is left out and the job is flagged incomplete.
"""
from __future__ import annotations

import math
import statistics
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from .model import EventData, JobResult, Pause, Step
from .timeparse import format_utc, local_naive

Classifier = Callable[[Pause], Tuple[str, str, bool, Tuple[str, ...]]]


def nonworking_seconds(start: datetime, end: datetime, offset: timedelta, holidays: Set[str]) -> int:
    """Seconds of [start, end) that fall on a Saturday, Sunday or listed holiday (team local days)."""
    if end <= start:
        return 0
    ls, le = local_naive(start, offset), local_naive(end, offset)
    total = 0.0
    day = ls.replace(hour=0, minute=0, second=0, microsecond=0)
    while day < le:
        nxt = day + timedelta(days=1)
        if day.weekday() >= 5 or day.strftime("%Y-%m-%d") in holidays:
            total += (min(le, nxt) - max(ls, day)).total_seconds()
        day = nxt
    return int(round(total))


def analyze_job(
    job_id: str,
    steps: Sequence[Step],
    tz_offset: timedelta = timedelta(0),
    holidays: Optional[Set[str]] = None,
    classifier: Optional[Classifier] = None,
) -> JobResult:
    holidays = holidays or set()
    usable = sorted(
        (s for s in steps if not s.problem),
        key=lambda s: (s.start, s.end, s.role, s.step),
    )
    problems = tuple(sorted({s.problem for s in steps if s.problem}))
    stamps = [t for s in steps for t in (s.start, s.end) if t is not None]
    last_activity = max(stamps) if stamps else None
    last_role = ""
    if last_activity is not None:
        for s in steps:
            if s.start == last_activity or s.end == last_activity:
                last_role = s.role
    result = JobResult(
        job_id=job_id,
        complete=bool(usable) and not problems,
        total_steps=len(steps),
        usable_steps=len(usable),
        problems=problems,
        last_activity=last_activity,
        last_role=last_role,
    )
    if not usable:
        return result
    seen: Dict[Tuple[str, str], int] = {}
    for s in usable:
        seen[(s.role, s.step)] = seen.get((s.role, s.step), 0) + 1
    result.restarts = sum(n - 1 for n in seen.values())
    result.roles = tuple(sorted({s.role for s in usable}))
    result.first_start = usable[0].start
    result.last_end = max(s.end for s in usable)
    result.lead_s = int((result.last_end - result.first_start).total_seconds())

    group_start = usable[0].start
    group_end = usable[0].end
    group_last = usable[0]
    working = 0.0
    pauses: List[Pause] = []
    for s in usable[1:]:
        if s.start > group_end:
            working += (group_end - group_start).total_seconds()
            dur = int((s.start - group_end).total_seconds())
            pause = Pause(
                job_id=job_id,
                from_role=group_last.role, from_step=group_last.step,
                to_role=s.role, to_step=s.step,
                start=group_end, end=s.start, duration_s=dur,
                nonworking_s=nonworking_seconds(group_end, s.start, tz_offset, holidays),
                wait_reason=s.wait_reason,
            )
            if classifier:
                pause.klass, pause.rule, pause.needs_human, pause.help = classifier(pause)
            pauses.append(pause)
            group_start, group_end, group_last = s.start, s.end, s
        else:
            if s.end >= group_end:
                group_end, group_last = s.end, s
    working += (group_end - group_start).total_seconds()
    result.working_s = int(round(working))
    result.waiting_s = result.lead_s - result.working_s
    busy = sum((s.end - s.start).total_seconds() for s in usable)
    result.overlap_s = max(0, int(round(busy - working)))
    result.pauses = pauses
    result.nonworking_wait_s = sum(p.nonworking_s for p in pauses)
    return result


def analyze(
    data: EventData,
    tz_offset: timedelta = timedelta(0),
    holidays: Optional[Set[str]] = None,
    classifier: Optional[Classifier] = None,
) -> List[JobResult]:
    by_job: Dict[str, List[Step]] = {}
    for s in data.steps:
        by_job.setdefault(s.job_id, []).append(s)
    return [
        analyze_job(job_id, steps, tz_offset, holidays, classifier)
        for job_id, steps in sorted(by_job.items())
    ]


# ---------------------------------------------------------------- summaries

def pct(part: float, whole: float) -> float:
    return round(100.0 * part / whole, 1) if whole else 0.0


def percentile(values: Sequence[float], p: float) -> float:
    """Nearest rank percentile (p from 0 to 100). Empty list gives 0."""
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = max(1, int(math.ceil(p / 100.0 * len(ordered))))
    return ordered[rank - 1]


def fmt_duration(seconds: float) -> str:
    """'3d 4h', '5h 20m', '12m', '40s'. At most two units, never invented precision."""
    s = int(round(abs(seconds)))
    if s < 60:
        return "%ds" % s
    days, rem = divmod(s, 86400)
    hours, rem = divmod(rem, 3600)
    minutes = rem // 60
    parts = []
    if days:
        parts.append("%dd" % days)
    if hours:
        parts.append("%dh" % hours)
    if minutes and len(parts) < 2 and not (days and hours):
        parts.append("%dm" % minutes)
    return " ".join(parts[:2]) if parts else "0m"


def summarize(
    jobs: Sequence[JobResult],
    as_of: Optional[datetime] = None,
    top: int = 10,
    include_incomplete: bool = False,
) -> Dict[str, Any]:
    jobs = list(jobs)
    used = [j for j in jobs if j.usable_steps > 0 and (j.complete or include_incomplete)]
    incomplete = [j for j in jobs if not j.complete]
    stamps = [j.last_activity for j in jobs if j.last_activity]
    if as_of is None and stamps:
        as_of = max(stamps)

    lead = [j.lead_s for j in used]
    work = [j.working_s for j in used]
    wait = [j.waiting_s for j in used]
    total_lead, total_work, total_wait = sum(lead), sum(work), sum(wait)
    waiting_longer = [j for j in used if j.waiting_s > j.working_s]

    pauses = [p for j in used for p in j.pauses]
    classes: Dict[str, Dict[str, Any]] = {}
    for name in ("needed", "avoidable", "unclassified"):
        secs = sum(p.duration_s for p in pauses if p.klass == name)
        classes[name] = {
            "pauses": sum(1 for p in pauses if p.klass == name),
            "seconds": secs,
            "share_of_wait": pct(secs, total_wait),
        }
    human_s = sum(p.duration_s for p in pauses if p.needs_human)
    safe_help = [p for p in pauses if p.klass == "avoidable" and not p.needs_human]

    pairs: Dict[Tuple[str, str], List[Pause]] = {}
    for p in pauses:
        pairs.setdefault((p.from_role, p.to_role), []).append(p)
    handoffs = []
    for (a, b), items in pairs.items():
        durs = [p.duration_s for p in items]
        handoffs.append({
            "from_role": a, "to_role": b, "pauses": len(items),
            "total_s": sum(durs), "median_s": int(statistics.median(durs)), "max_s": max(durs),
            "share_of_wait": pct(sum(durs), total_wait),
            "needed_s": sum(p.duration_s for p in items if p.klass == "needed"),
            "avoidable_s": sum(p.duration_s for p in items if p.klass == "avoidable"),
            "unclassified_s": sum(p.duration_s for p in items if p.klass == "unclassified"),
            "nonworking_s": sum(p.nonworking_s for p in items),
        })
    handoffs.sort(key=lambda h: (-h["total_s"], h["from_role"], h["to_role"]))

    ranked = sorted(pauses, key=lambda p: (-p.duration_s, p.job_id, format_utc(p.start)))
    top_pauses = [_pause_dict(p) for p in ranked[:top]]

    open_jobs = []
    for j in incomplete:
        if j.last_activity is None or as_of is None:
            continue
        open_jobs.append({
            "job_id": j.job_id,
            "last_activity": format_utc(j.last_activity),
            "age_s": max(0, int((as_of - j.last_activity).total_seconds())),
            "last_role": j.last_role,
            "problems": list(j.problems),
        })
    open_jobs.sort(key=lambda o: (-o["age_s"], o["job_id"]))

    summary: Dict[str, Any] = {
        "as_of": format_utc(as_of) if as_of else "",
        "jobs_total": len(jobs),
        "jobs_complete": len(jobs) - len(incomplete),
        "jobs_incomplete": len(incomplete),
        "jobs_used": len(used),
        "includes_incomplete": include_incomplete,
        "lead_total_s": total_lead, "working_total_s": total_work, "waiting_total_s": total_wait,
        "lead_median_s": int(statistics.median(lead)) if lead else 0,
        "lead_p90_s": int(percentile(lead, 90)),
        "working_median_s": int(statistics.median(work)) if work else 0,
        "waiting_median_s": int(statistics.median(wait)) if wait else 0,
        "waiting_share_of_lead": pct(total_wait, total_lead),
        "jobs_waiting_longer": len(waiting_longer),
        "jobs_waiting_longer_share": pct(len(waiting_longer), len(used)),
        "jobs_with_restarts": sum(1 for j in used if j.restarts),
        "restarts_total": sum(j.restarts for j in used),
        "jobs_with_overlap": sum(1 for j in used if j.overlap_s > 0),
        "nonworking_wait_s": sum(p.nonworking_s for p in pauses),
        "nonworking_share_of_wait": pct(sum(p.nonworking_s for p in pauses), total_wait),
        "pauses_total": len(pauses),
        "classes": classes,
        "needs_human_s": human_s,
        "avoidable_no_human_pauses": len(safe_help),
        "avoidable_no_human_s": sum(p.duration_s for p in safe_help),
        "handoffs": handoffs,
        "top_pauses": top_pauses,
        "open_jobs": open_jobs[:20],
    }
    summary["verdict"], summary["start_here"] = _verdict(summary)
    return summary


def _pause_dict(p: Pause) -> Dict[str, Any]:
    return {
        "job_id": p.job_id, "from_role": p.from_role, "from_step": p.from_step,
        "to_role": p.to_role, "to_step": p.to_step,
        "start": format_utc(p.start), "end": format_utc(p.end),
        "duration_s": p.duration_s, "nonworking_s": p.nonworking_s,
        "wait_reason": p.wait_reason, "class": p.klass, "rule": p.rule,
        "needs_human": p.needs_human, "help": list(p.help),
    }


def _verdict(s: Dict[str, Any]) -> Tuple[str, List[str]]:
    if not s["jobs_used"]:
        return "There are no complete jobs to measure yet.", [
            "Check the data quality section; fix the missing or broken times first."
        ]
    n = s["jobs_used"]
    line = (
        "Across %d job%s, %s of the customer's total wait was waiting between pieces of work "
        "(%s waiting against %s working, in total)."
        % (n, "" if n == 1 else "s", "%.1f%%" % s["waiting_share_of_lead"],
           fmt_duration(s["waiting_total_s"]), fmt_duration(s["working_total_s"]))
    )
    steps: List[str] = []
    if s["waiting_total_s"] > s["working_total_s"]:
        steps.append("Waiting is longer than working, so look at the pauses between team members first.")
    else:
        steps.append("Working time is the bigger part, so look inside the steps before the pauses.")
    if s["handoffs"]:
        h = s["handoffs"][0]
        steps.append(
            "The biggest handoff is %s to %s: %d pause%s, %s in total (%.1f%% of all waiting)."
            % (h["from_role"], h["to_role"], h["pauses"], "" if h["pauses"] == 1 else "s",
               fmt_duration(h["total_s"]), h["share_of_wait"])
        )
    if s["avoidable_no_human_pauses"]:
        steps.append(
            "%d avoidable pause%s need no human decision (%s in total). These are the safest place to try AI help."
            % (s["avoidable_no_human_pauses"], "" if s["avoidable_no_human_pauses"] == 1 else "s",
               fmt_duration(s["avoidable_no_human_s"]))
        )
    unc = s["classes"]["unclassified"]["share_of_wait"]
    if unc:
        steps.append(
            "%.1f%% of waiting is unclassified. A person decides what those pauses are; the tool will not guess."
            % unc
        )
    return line, steps
