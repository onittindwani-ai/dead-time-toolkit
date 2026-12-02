"""Before and after comparison (workflow 12). Reads two summaries, writes plain words.

It reports what changed. It never says a change was caused by AI, and it warns
when the two sets are small or different in size.
"""
from __future__ import annotations

from typing import Any, Dict, List

from .metrics import fmt_duration

MIN_JOBS = 20


def _delta(before: float, after: float, as_time: bool = True) -> str:
    diff = after - before
    if diff == 0:
        return "no change"
    word = "longer" if diff > 0 else "shorter"
    if as_time:
        return "%s %s" % (fmt_duration(abs(diff)), word)
    return "%.1f points %s" % (abs(diff), "higher" if diff > 0 else "lower")


def compare_summaries(before: Dict[str, Any], after: Dict[str, Any], title: str = "Before and after") -> str:
    rows = [
        ("Jobs measured", before["jobs_used"], after["jobs_used"], None),
        ("Typical lead time", fmt_duration(before["lead_median_s"]), fmt_duration(after["lead_median_s"]),
         _delta(before["lead_median_s"], after["lead_median_s"])),
        ("Typical working time", fmt_duration(before["working_median_s"]), fmt_duration(after["working_median_s"]),
         _delta(before["working_median_s"], after["working_median_s"])),
        ("Typical waiting time", fmt_duration(before["waiting_median_s"]), fmt_duration(after["waiting_median_s"]),
         _delta(before["waiting_median_s"], after["waiting_median_s"])),
        ("Slowest tenth of jobs", fmt_duration(before["lead_p90_s"]), fmt_duration(after["lead_p90_s"]),
         _delta(before["lead_p90_s"], after["lead_p90_s"])),
        ("Waiting share of lead time", "%.1f%%" % before["waiting_share_of_lead"], "%.1f%%" % after["waiting_share_of_lead"],
         _delta(before["waiting_share_of_lead"], after["waiting_share_of_lead"], as_time=False)),
        ("Jobs where waiting is longer", "%.1f%%" % before["jobs_waiting_longer_share"],
         "%.1f%%" % after["jobs_waiting_longer_share"],
         _delta(before["jobs_waiting_longer_share"], after["jobs_waiting_longer_share"], as_time=False)),
    ]
    lines: List[str] = ["# %s" % title, "", "| What | Before | After | Change |", "| --- | --- | --- | --- |"]
    for label, b, a, d in rows:
        lines.append("| %s | %s | %s | %s |" % (label, b, a, d or ""))
    b_h = {(h["from_role"], h["to_role"]): h for h in before["handoffs"]}
    a_h = {(h["from_role"], h["to_role"]): h for h in after["handoffs"]}
    keys = sorted(set(b_h) | set(a_h),
                  key=lambda k: -max(b_h.get(k, {"total_s": 0})["total_s"], a_h.get(k, {"total_s": 0})["total_s"]))
    lines += ["", "## Handoffs", "", "Average waiting per job for each handoff, so sets of different size can be compared.", "",
              "| Handoff | Before per job | After per job | Change |", "| --- | --- | --- | --- |"]
    for key in keys[:10]:
        b_val = b_h[key]["total_s"] / max(before["jobs_used"], 1) if key in b_h else 0
        a_val = a_h[key]["total_s"] / max(after["jobs_used"], 1) if key in a_h else 0
        lines.append("| %s to %s | %s | %s | %s |" % (key[0], key[1], fmt_duration(b_val), fmt_duration(a_val), _delta(b_val, a_val)))
    lines += ["", "## Read this before you believe it", ""]
    if min(before["jobs_used"], after["jobs_used"]) < MIN_JOBS:
        lines.append("- **Too few jobs.** One side has fewer than %d jobs, so a change this size can easily be luck." % MIN_JOBS)
    lines += [
        "- This shows what changed, not why. Busy weeks, holidays, a new person, a different mix of jobs or a new price can all move these numbers.",
        "- It does not prove that AI saved time. To say that, keep everything else the same and compare like with like.",
        "- Jobs that were never finished are left out of both sides, so a slow job that is still open can make the 'after' look better than it is.",
        "- It measures the job, not people.", "",
    ]
    return "\n".join(lines)
