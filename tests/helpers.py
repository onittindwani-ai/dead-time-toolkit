"""Shared helpers for the tests. Standard library only."""
import os
import sys
import tempfile
from datetime import timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from deadtime.model import Step  # noqa: E402
from deadtime.timeparse import parse_time  # noqa: E402


def S(job, role, step, start, end, reason="", problem=""):
    """Build a Step from plain text times (UTC unless the text carries an offset)."""
    return Step(
        job_id=job, role=role, step=step,
        start=parse_time(start) if start else None,
        end=parse_time(end) if end else None,
        wait_reason=reason, problem=problem,
    )


def write_temp(text, name="events.csv", folder=None):
    folder = folder or tempfile.mkdtemp(prefix="deadtime-test-")
    path = os.path.join(folder, name)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)
    return path


HEADER = "job_id,role,step,started,finished,wait_reason\n"
ZERO = timedelta(0)
