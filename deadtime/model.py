"""Plain data holders used across the tool."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Tuple


@dataclass(frozen=True)
class Step:
    """One row of the events file: one role doing one step of one job."""

    job_id: str
    role: str
    step: str
    start: Optional[datetime]
    end: Optional[datetime]
    wait_reason: str = ""
    note: str = ""
    row: int = 0
    # Empty when the row is usable. Otherwise one of: missing_start, missing_finish,
    # unparseable_start, unparseable_finish, finish_before_start.
    problem: str = ""


@dataclass(frozen=True)
class Issue:
    row: int
    job_id: str
    kind: str
    detail: str


@dataclass
class EventData:
    steps: List[Step] = field(default_factory=list)
    issues: List[Issue] = field(default_factory=list)
    rows_read: int = 0
    duplicates_removed: int = 0
    dropped_rows: int = 0


@dataclass
class Pause:
    """Time the job spent waiting between one piece of work and the next."""

    job_id: str
    from_role: str
    from_step: str
    to_role: str
    to_step: str
    start: datetime
    end: datetime
    duration_s: int
    nonworking_s: int = 0
    wait_reason: str = ""
    klass: str = "unclassified"  # needed, avoidable or unclassified
    rule: str = ""
    needs_human: bool = False
    help: Tuple[str, ...] = ()


@dataclass
class JobResult:
    job_id: str
    complete: bool
    total_steps: int
    usable_steps: int
    restarts: int = 0
    roles: Tuple[str, ...] = ()
    first_start: Optional[datetime] = None
    last_end: Optional[datetime] = None
    lead_s: int = 0
    working_s: int = 0
    waiting_s: int = 0
    overlap_s: int = 0
    nonworking_wait_s: int = 0
    pauses: List[Pause] = field(default_factory=list)
    problems: Tuple[str, ...] = ()
    last_activity: Optional[datetime] = None
    last_role: str = ""
