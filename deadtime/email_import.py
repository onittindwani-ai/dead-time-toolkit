"""Turn an email thread export into an events CSV.

Reads .eml files (one file or a folder of them), .mbox files and a simple plain
text export. It only READS files you point it at. It never connects to a mail
server and never sends anything.

Privacy by design: the output holds roles, not addresses or names. A sender is
mapped to a role by a roles file; an unmapped sender becomes 'unknown' and the
address is dropped.

What an email can and cannot tell you: a message tells you WHEN someone replied,
not how long they worked on it. So each internal reply is given an ASSUMED
working time (default 5 minutes, set it to 0 to count none). It is an
assumption, it is written in the note column, and you should change it to what
is true for your team. Messages from outside roles (like the customer) are
arrival points with no working time.
"""
from __future__ import annotations

import csv
import email
import email.policy
import email.utils
import hashlib
import mailbox
import os
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Sequence, Tuple

from .timeparse import UTC, format_utc

SEPARATOR = re.compile(r"^\s*[-_=]{3,}\s*$", re.M)
COLUMNS = ["job_id", "role", "step", "started", "finished", "wait_reason", "note"]


class EmailImportError(ValueError):
    pass


class Message:
    def __init__(self, sender_name: str, sender_addr: str, when: datetime, subject: str,
                 message_id: str, refs: List[str]):
        self.sender_name = sender_name
        self.sender_addr = sender_addr
        self.when = when
        self.subject = subject
        self.message_id = message_id
        self.refs = refs


def load_roles(path: str) -> List[Tuple[str, str]]:
    """CSV with columns pattern,role. A pattern is an address, a domain like @example.test, or part of a name."""
    out: List[Tuple[str, str]] = []
    try:
        with open(path, newline="", encoding="utf-8-sig") as handle:
            for row in csv.DictReader(handle):
                pattern = (row.get("pattern") or "").strip().lower()
                role = (row.get("role") or "").strip().lower().replace(" ", "_")
                if pattern and role:
                    out.append((pattern, role))
    except OSError as exc:
        raise EmailImportError("Cannot open roles file %s: %s" % (path, exc.strerror or exc))
    if not out:
        raise EmailImportError("The roles file has no 'pattern,role' rows.")
    return out


def role_for(name: str, addr: str, roles: Sequence[Tuple[str, str]]) -> Optional[str]:
    hay_addr = (addr or "").lower()
    hay_name = (name or "").lower()
    for pattern, role in roles:
        if pattern in hay_addr or pattern in hay_name:
            return role
    return None


def normalize_subject(subject: str) -> str:
    s = re.sub(r"^\s*((re|fwd?|aw|sv)\s*:\s*)+", "", subject or "", flags=re.I)
    return re.sub(r"\s+", " ", s).strip().lower()


def _to_message(msg, default_offset: timedelta) -> Optional[Message]:
    raw_from = str(msg.get("From", "") or "")
    raw_date = str(msg.get("Date", "") or "")
    if not raw_from or not raw_date:
        return None
    try:
        when = email.utils.parsedate_to_datetime(raw_date)
    except (TypeError, ValueError, IndexError):
        return None
    if when is None:
        return None
    if when.tzinfo is None:
        when = (when - default_offset).replace(tzinfo=UTC)
    else:
        when = when.astimezone(UTC)
    name, addr = email.utils.parseaddr(raw_from)
    refs = re.findall(r"<[^>]+>", " ".join(str(msg.get(h, "") or "") for h in ("References", "In-Reply-To")))
    mid = str(msg.get("Message-ID", "") or "").strip()
    return Message(name, addr, when, str(msg.get("Subject", "") or ""), mid, refs)


def _read_text_export(path: str) -> List:
    with open(path, encoding="utf-8", errors="replace") as handle:
        text = handle.read()
    blocks = [b for b in SEPARATOR.split(text) if b.strip()]
    return [email.message_from_string(b.strip("\n") + "\n") for b in blocks]


def read_messages(paths: Sequence[str], default_offset: timedelta = timedelta(0)) -> Tuple[List[Message], int]:
    """Returns (messages, number of blocks that could not be read)."""
    raw: List = []
    for path in paths:
        if os.path.isdir(path):
            for name in sorted(os.listdir(path)):
                if name.lower().endswith(".eml"):
                    with open(os.path.join(path, name), "rb") as handle:
                        raw.append(email.message_from_binary_file(handle, policy=email.policy.default))
        elif path.lower().endswith(".eml"):
            with open(path, "rb") as handle:
                raw.append(email.message_from_binary_file(handle, policy=email.policy.default))
        elif path.lower().endswith(".mbox"):
            box = mailbox.mbox(path)
            try:
                raw.extend(list(box))
            finally:
                box.close()
        elif os.path.isfile(path):
            raw.extend(_read_text_export(path))
        else:
            raise EmailImportError("Cannot find %s." % path)
    messages: List[Message] = []
    skipped = 0
    for item in raw:
        m = _to_message(item, default_offset)
        if m is None:
            skipped += 1
        else:
            messages.append(m)
    return messages, skipped


def _group(messages: Sequence[Message], job_pattern: Optional[str]) -> List[Tuple[str, List[int]]]:
    parent = list(range(len(messages)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    rx = re.compile(job_pattern) if job_pattern else None
    keyed: Dict[str, int] = {}
    ids: Dict[str, int] = {m.message_id: i for i, m in enumerate(messages) if m.message_id}
    for i, m in enumerate(messages):
        found = rx.search(m.subject) if rx else None
        key = ("id:" + found.group(0)) if found else ("subject:" + normalize_subject(m.subject))
        if key in keyed:
            union(i, keyed[key])
        else:
            keyed[key] = i
        for ref in m.refs:
            if ref in ids:
                union(i, ids[ref])
    groups: Dict[int, List[int]] = {}
    for i in range(len(messages)):
        groups.setdefault(find(i), []).append(i)
    out: List[Tuple[str, List[int]]] = []
    for members in groups.values():
        members.sort(key=lambda i: (messages[i].when, i))
        job_id = ""
        if rx:
            for i in members:
                found = rx.search(messages[i].subject)
                if found:
                    job_id = found.group(0)
                    break
        if not job_id:
            digest = hashlib.sha1(normalize_subject(messages[members[0]].subject).encode("utf-8")).hexdigest()[:6]
            job_id = "THREAD-" + digest
        out.append((job_id, members))
    out.sort(key=lambda t: (messages[t[1][0]].when, t[0]))
    return out


def build_events(
    messages: Sequence[Message],
    roles: Sequence[Tuple[str, str]],
    job_pattern: Optional[str] = None,
    assumed_minutes: float = 5.0,
    external_roles: Sequence[str] = ("customer",),
) -> Tuple[List[List[str]], Dict[str, int]]:
    external = {r.strip().lower() for r in external_roles}
    rows: List[List[str]] = []
    unmapped = 0
    groups = _group(messages, job_pattern)
    for job_id, members in groups:
        prev: Optional[datetime] = None
        for position, i in enumerate(members):
            m = messages[i]
            role = role_for(m.sender_name, m.sender_addr, roles)
            if role is None:
                role = "unknown"
                unmapped += 1
            if role in external:
                start = end = m.when
                step = "arrival" if position == 0 else "reply_from_outside"
                note = "from email; arrival point, no working time"
            else:
                end = m.when
                start = end - timedelta(minutes=assumed_minutes)
                if prev is not None and start < prev:
                    start = prev
                step = "first_message" if position == 0 else "reply"
                note = "from email; working time ASSUMED at %g minutes" % assumed_minutes
            rows.append([job_id, role, step, format_utc(start), format_utc(end), "", note])
            prev = m.when
    return rows, {"messages": len(messages), "jobs": len(groups), "unmapped_senders": unmapped}


def email_to_events(
    inputs: Sequence[str],
    roles_path: str,
    out_path: str,
    job_pattern: Optional[str] = None,
    assumed_minutes: float = 5.0,
    external_roles: Sequence[str] = ("customer",),
    default_offset: timedelta = timedelta(0),
) -> Dict[str, int]:
    if assumed_minutes < 0 or assumed_minutes > 240:
        raise EmailImportError("--assumed-work-minutes must be between 0 and 240.")
    roles = load_roles(roles_path)
    messages, skipped = read_messages(inputs, default_offset)
    if not messages:
        raise EmailImportError("No readable messages found (each needs From and Date headers).")
    rows, stats = build_events(messages, roles, job_pattern, assumed_minutes, external_roles)
    folder = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(folder, exist_ok=True)
    with open(out_path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(COLUMNS)
        writer.writerows(rows)
    stats["skipped_blocks"] = skipped
    return stats
