#!/usr/bin/env python3
"""Make the MADE UP sample data, the same way every time.

Usage:
    python3 tools/make_sample_data.py            # writes into data/
    python3 tools/make_sample_data.py --check    # fails if data/ differs from what this script makes

What it does: it simulates three small businesses (customer inquiries, invoice
approvals, support tickets) working Monday to Friday, 09:00 to 17:00, with
holidays. Every wait gets a TRUE cause that is written down first
(data/pause-labels-*.csv). Then it makes the file messy on purpose: missing
finish times, jobs sent back and redone, steps that overlap, duplicate rows,
mixed time formats and zones, a time zone slip that puts a finish before its
start, odd capital letters and typos in the reasons, and shuffled row order.

Nothing here is real. No real company, client, person or address. Standard library only.
"""
import argparse
import csv
import io
import json
import math
import os
import random
import sys
from datetime import datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = 20261202
WORK_START, WORK_END = 9, 17

# cause: (median business minutes, spread, label, needs_human, plain reason texts)
CAUSES = {
    "approval": (180, 0.8, "needed", True, [
        "waiting for manager approval", "needs sign off", "awaiting approval", "waiting on budget approval",
        "approver has not looked yet", "in the approval queue"]),
    "outside_party": (600, 0.9, "needed", False, [
        "waiting for customer reply", "awaiting vendor confirmation", "customer has not answered",
        "waiting on the other side", "asked them for details"]),
    "legal": (960, 0.7, "needed", True, [
        "legal review", "contract check by counsel", "compliance review", "waiting for legal"]),
    "queue": (40, 0.9, "avoidable", False, [
        "in the queue", "nobody picked it up", "sat in the shared inbox", "no one was assigned yet",
        "waiting for someone to start"]),
    "missing_info": (90, 0.7, "avoidable", False, [
        "missing info from the earlier step", "needed details were not passed along", "had to ask for the details again",
        "information was not in the handoff", "missing details"]),
    "chase": (240, 0.8, "avoidable", False, [
        "no update, had to ask", "waiting for someone to chase", "nobody told us it was ready",
        "no update was sent", "had to chase for an answer"]),
    "away": (900, 0.6, "human_decides", False, [
        "away on leave", "out of office", "owner is on holiday", "person is away this week"]),
    "priority": (90, 0.8, "human_decides", False, [
        "waiting for a priority decision", "risk review before we go on", "needs a call on priority"]),
}
# a few approval waits are described wrongly on purpose (people write what they feel)
MISLEADING = {"approval": ["nobody has looked at it", "no update"], "queue": ["waiting on approval"]}

# step: name, role, mean minutes, spread, probability, cause weights, kind
# kind: work, arrival (zero length at once), outside (zero length, customer or vendor, calendar time)
DATASETS = {
    "inquiries": {
        "title": "Customer inquiries", "prefix": "INQ-", "jobs": 64, "tz": -5,
        "steps": [
            ("received", "intake", 0, 0, 1.0, {}, "arrival"),
            ("triage", "intake", 8, 3, 1.0, {"queue": 1.0}, "work"),
            ("qualify", "sales", 20, 8, 1.0, {"queue": 0.6, "missing_info": 0.4}, "work"),
            ("site_details", "customer", 0, 0, 0.45, {"outside_party": 1.0}, "outside"),
            ("estimate", "estimator", 55, 20, 1.0, {"queue": 0.5, "missing_info": 0.3, "away": 0.2}, "work"),
            ("manager_approval", "manager", 12, 5, 1.0, {"approval": 0.85, "away": 0.15}, "work"),
            ("legal_review", "legal", 25, 10, 0.12, {"legal": 1.0}, "work"),
            ("send_quote", "sales", 10, 3, 1.0, {"queue": 0.6, "chase": 0.4}, "work"),
            ("customer_reply", "customer", 0, 0, 0.8, {"outside_party": 1.0}, "outside"),
            ("follow_up", "sales", 10, 4, 0.5, {"chase": 1.0}, "work"),
        ],
        "parallel": None,
    },
    "invoices": {
        "title": "Invoice approvals", "prefix": "INV-", "jobs": 52, "tz": 1,
        "steps": [
            ("received", "requester", 0, 0, 1.0, {}, "arrival"),
            ("coding", "requester", 10, 4, 1.0, {"queue": 1.0}, "work"),
            ("po_match", "bookkeeper", 20, 8, 1.0, {"queue": 0.6, "missing_info": 0.4}, "work"),
            ("vendor_query", "vendor", 0, 0, 0.2, {"outside_party": 1.0}, "outside"),
            ("budget_signoff", "budget_owner", 8, 3, 1.0, {"approval": 0.8, "away": 0.2}, "work"),
            ("finance_review", "finance_lead", 15, 6, 1.0, {"approval": 0.9, "priority": 0.1}, "work"),
            ("payment_scheduled", "bookkeeper", 10, 3, 1.0, {"queue": 0.5, "chase": 0.5}, "work"),
        ],
        "parallel": "finance_review",
    },
    "tickets": {
        "title": "Support tickets", "prefix": "TKT-", "jobs": 56, "tz": 5.5,
        "steps": [
            ("received", "customer", 0, 0, 1.0, {}, "arrival"),
            ("triage", "support_agent", 6, 2, 1.0, {"queue": 1.0}, "work"),
            ("investigate", "support_agent", 35, 15, 1.0, {"queue": 0.5, "missing_info": 0.5}, "work"),
            ("escalate_t2", "tier2", 40, 15, 0.55, {"queue": 0.4, "priority": 0.3, "chase": 0.3}, "work"),
            ("fix", "engineer", 90, 40, 0.35, {"priority": 0.5, "queue": 0.3, "away": 0.2}, "work"),
            ("security_review", "security", 30, 10, 0.08, {"legal": 1.0}, "work"),
            ("customer_check", "customer", 0, 0, 0.7, {"outside_party": 1.0}, "outside"),
            ("resolve", "support_agent", 8, 3, 1.0, {"chase": 0.5, "queue": 0.5}, "work"),
        ],
        "parallel": None,
    },
}

HOLIDAYS = set()


def load_holidays():
    path = os.path.join(ROOT, "config", "holidays.txt")
    out = set()
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            token = line.split("#", 1)[0].strip()
            if token:
                out.add(token)
    return out


def is_work_day(t):
    return t.weekday() < 5 and t.strftime("%Y-%m-%d") not in HOLIDAYS


def next_work_start(t):
    while True:
        if is_work_day(t):
            mins = t.hour * 60 + t.minute
            if mins < WORK_START * 60:
                return t.replace(hour=WORK_START, minute=0, second=0, microsecond=0)
            if mins < WORK_END * 60:
                return t.replace(second=0, microsecond=0)
        t = (t + timedelta(days=1)).replace(hour=WORK_START, minute=0, second=0, microsecond=0)


def add_work_minutes(t, minutes):
    t = next_work_start(t)
    remaining = float(minutes)
    while True:
        end_of_day = t.replace(hour=WORK_END, minute=0, second=0, microsecond=0)
        avail = (end_of_day - t).total_seconds() / 60.0
        if remaining <= avail:
            return t + timedelta(minutes=remaining)
        remaining -= avail
        t = next_work_start(end_of_day)


def draw_minutes(rng, cause):
    median, sigma = CAUSES[cause][0], CAUSES[cause][1]
    return min(6000.0, max(10.0, rng.lognormvariate(math.log(median), sigma)))


def pick(rng, weights):
    names = sorted(weights)
    return rng.choices(names, weights=[weights[n] for n in names])[0]


def simulate_job(rng, spec, number):
    prefix = spec["prefix"]
    job_id = "%s%04d" % (prefix, number)
    day0 = datetime(2026, 2, 2) + timedelta(days=rng.randrange(0, 118))
    arrival = day0 + timedelta(hours=rng.uniform(7.5, 18.5))
    if rng.random() < 0.12:  # some requests land on a weekend or at night
        arrival += timedelta(days=rng.choice([1, 2]))
    sequence = []
    for entry in spec["steps"]:
        if rng.random() <= entry[4]:
            sequence.append(entry)
    # sent back: repeat the earlier work step and the approval after it
    work_idx = [i for i, e in enumerate(sequence) if e[6] == "work"]
    if len(work_idx) >= 4 and rng.random() < 0.10:
        i = rng.choice(work_idx[2:])
        sequence = sequence[: i + 1] + [sequence[i - 1] if sequence[i - 1][6] == "work" else sequence[work_idx[1]],
                                        sequence[i]] + sequence[i + 1:]
        # the repeat of the earlier step is a rework, the repeat of the step is a second look
    rows = []
    t_ready = arrival
    prev_start = prev_dur = None
    for position, (name, role, mean, sd, _p, weights, kind) in enumerate(sequence):
        cause = pick(rng, weights) if weights else None
        parallel = (spec["parallel"] == name and rng.random() < 0.25 and prev_start is not None)
        if kind == "arrival" and position == 0:
            start = end = arrival
            cause = None
        elif kind in ("arrival", "outside"):
            wait = draw_minutes(rng, cause or "outside_party")
            start = end = t_ready + timedelta(minutes=wait)
        else:
            if parallel:
                start = next_work_start(prev_start + timedelta(minutes=prev_dur * 0.5))
                cause = None
            else:
                start = add_work_minutes(t_ready, draw_minutes(rng, cause) if cause else 5)
            dur = max(2, int(round(rng.gauss(mean, sd))))
            day_end = start.replace(hour=WORK_END, minute=0, second=0, microsecond=0)
            if start + timedelta(minutes=dur) > day_end:
                start = next_work_start(day_end)
            end = start + timedelta(minutes=dur)
            prev_start, prev_dur = start, dur
        start, end = start.replace(second=0, microsecond=0), end.replace(second=0, microsecond=0)
        rows.append({"job": job_id, "role": role, "step": name, "start": start, "end": end, "cause": cause})
        t_ready = max(t_ready, end)
    return rows


FORMATS = ["local_space", "local_t", "local_offset", "utc_z"]
FORMAT_WEIGHTS = [0.45, 0.20, 0.20, 0.15]


def fmt_time(rng, moment, tz_hours, style):
    """moment is local wall clock; the output may be local text or the same instant in UTC."""
    if style == "local_space":
        return moment.strftime("%Y-%m-%d %H:%M")
    if style == "local_t":
        return moment.strftime("%Y-%m-%dT%H:%M:%S")
    sign = "+" if tz_hours >= 0 else "-"
    total = int(abs(tz_hours) * 60)
    if style == "local_offset":
        return moment.strftime("%Y-%m-%dT%H:%M:%S") + "%s%02d:%02d" % (sign, total // 60, total % 60)
    utc = moment - timedelta(hours=tz_hours)
    return utc.strftime("%Y-%m-%dT%H:%M:%SZ")


def utc_text(moment, tz_hours):
    return (moment - timedelta(hours=tz_hours)).strftime("%Y-%m-%dT%H:%M:%SZ")


def reason_text(rng, cause, misleading_ok=True):
    if cause is None:
        return ""
    if rng.random() < 0.35:
        return ""
    pool = CAUSES[cause][4]
    if misleading_ok and cause in MISLEADING and rng.random() < 0.08:
        pool = MISLEADING[cause]
    text = rng.choice(pool)
    roll = rng.random()
    if roll < 0.06:
        text = text.upper()
    elif roll < 0.12:
        text = text.capitalize()
    elif roll < 0.20 and len(text) > 8:
        i = rng.randrange(2, len(text) - 2)
        text = text[:i] + text[i + 1:]  # a dropped letter, like a real typo
    return text


def role_text(rng, role):
    roll = rng.random()
    if roll < 0.03:
        return role.upper()
    if roll < 0.06:
        return role + " "
    if roll < 0.08:
        return role.replace("_", " ")
    return role


def build_dataset(name, rng):
    spec = DATASETS[name]
    tz = spec["tz"]
    sim = []
    for n in range(1, spec["jobs"] + 1):
        sim.extend(simulate_job(rng, spec, 1000 + n * 3 + rng.randrange(0, 3)))
    out_rows, label_rows = [], []
    seen_ids = set()
    for r in sim:
        reason = reason_text(rng, r["cause"])
        style = rng.choices(FORMATS, weights=FORMAT_WEIGHTS)[0]
        start_text = fmt_time(rng, r["start"], tz, style)
        end_text = fmt_time(rng, r["end"], tz, style)
        mess = rng.random()
        is_work = r["end"] != r["start"]
        note_kind = ""
        if is_work and mess < 0.015:
            end_text = ""
            note_kind = "missing_finish"
        elif is_work and mess < 0.020:
            start_text = ""
            note_kind = "missing_start"
        elif is_work and mess < 0.032:
            # logged in the wrong zone: the finish is written as if UTC, hours earlier than the start
            slip = r["end"] - timedelta(hours=6)
            end_text = slip.strftime("%Y-%m-%d %H:%M")
            note_kind = "zone_slip"
        out_rows.append([r["job"], role_text(rng, r["role"]), r["step"], start_text, end_text, reason])
        if rng.random() < 0.04:
            out_rows.append(list(out_rows[-1]))  # exact duplicate
            note_kind = note_kind or "duplicate"
        seen_ids.add(r["job"])
        if r["cause"] and note_kind != "missing_start":
            label = CAUSES[r["cause"]][2]
            label_rows.append([
                r["job"], r["role"], r["step"], utc_text(r["start"], tz), r["cause"], label,
                "yes" if CAUSES[r["cause"]][3] else "no",
            ])
    rng.shuffle(out_rows)
    return out_rows, label_rows, len(seen_ids)


def to_csv(header, rows):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return buf.getvalue()


EMAIL_EXPORT = """\
From: Customer A <contact@customer.example.test>
To: sales.desk@team.example.test
Date: Mon, 02 Mar 2026 09:12:00 -0500
Subject: INQ-9001 quote for office fit out
Message-ID: <m1.9001@customer.example.test>

Hello, we would like a quote for a small fit out. Details are attached.
===
From: Sales Desk <sales.desk@team.example.test>
To: contact@customer.example.test
Date: Mon, 02 Mar 2026 11:40:00 -0500
Subject: Re: INQ-9001 quote for office fit out
Message-ID: <m2.9001@team.example.test>
In-Reply-To: <m1.9001@customer.example.test>

Thanks, we have passed this to estimating.
===
From: Estimating <estimating@team.example.test>
To: sales.desk@team.example.test
Date: Tue, 03 Mar 2026 15:05:00 -0500
Subject: INQ-9001 estimate ready for approval
Message-ID: <m3.9001@team.example.test>

Estimate attached. Needs the manager to approve before it goes out.
===
From: Manager <manager@team.example.test>
To: sales.desk@team.example.test
Date: Fri, 06 Mar 2026 16:45:00 -0500
Subject: Re: INQ-9001 estimate ready for approval
Message-ID: <m4.9001@team.example.test>
In-Reply-To: <m3.9001@team.example.test>

Approved.
===
From: Sales Desk <sales.desk@team.example.test>
To: contact@customer.example.test
Date: Mon, 09 Mar 2026 10:20:00 -0400
Subject: INQ-9001 your quote
Message-ID: <m5.9001@team.example.test>

Your quote is attached.
===
From: Customer A <contact@customer.example.test>
To: sales.desk@team.example.test
Date: Wed, 11 Mar 2026 08:02:00 -0400
Subject: Re: INQ-9001 your quote
Message-ID: <m6.9001@customer.example.test>
In-Reply-To: <m5.9001@team.example.test>

Looks good, please go ahead.
===
From: Customer B <contact@other-customer.example.test>
To: sales.desk@team.example.test
Date: Tue, 03 Mar 2026 13:30:00 -0500
Subject: INQ-9002 price for a repair
Message-ID: <m1.9002@other-customer.example.test>

How much would a repair cost?
===
From: Sales Desk <sales.desk@team.example.test>
To: contact@other-customer.example.test
Date: Wed, 04 Mar 2026 09:15:00 -0500
Subject: Re: INQ-9002 price for a repair
Message-ID: <m2.9002@team.example.test>
In-Reply-To: <m1.9002@other-customer.example.test>

Here is a price.
"""

EMAIL_ROLES = """\
pattern,role
@customer.example.test,customer
@other-customer.example.test,customer
sales.desk@team.example.test,sales
estimating@team.example.test,estimator
manager@team.example.test,manager
"""


def generate_all():
    """Returns {relative path: text}. Pure and repeatable."""
    global HOLIDAYS
    HOLIDAYS = load_holidays()
    files = {}
    manifest = []
    total_jobs = 0
    for name in sorted(DATASETS):
        spec = DATASETS[name]
        rng = random.Random("%s:%s" % (SEED, name))
        rows, labels, jobs = build_dataset(name, rng)
        files["data/%s.csv" % name] = to_csv(["job_id", "role", "step", "started", "finished", "wait_reason"], rows)
        files["data/pause-labels-%s.csv" % name] = to_csv(
            ["job_id", "to_role", "to_step", "started_utc", "true_cause", "label", "needs_human"], labels)
        manifest.append({"name": name, "file": "%s.csv" % name, "tz_offset": "%s%02d:%02d" % (
            "+" if spec["tz"] >= 0 else "-", int(abs(spec["tz"])), int(round((abs(spec["tz"]) % 1) * 60))),
            "title": spec["title"], "jobs": jobs, "rows": len(rows)})
        total_jobs += jobs
    files["data/datasets.json"] = json.dumps({"seed": SEED, "total_jobs": total_jobs, "datasets": manifest},
                                             indent=2, sort_keys=True) + "\n"
    files["data/sample-email-export.txt"] = EMAIL_EXPORT
    files["data/sample-email-roles.csv"] = EMAIL_ROLES
    return files


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true", help="only compare with the files in data/")
    args = parser.parse_args(argv)
    files = generate_all()
    if args.check:
        bad = []
        for rel, text in files.items():
            path = os.path.join(ROOT, rel)
            if not os.path.exists(path) or open(path, encoding="utf-8", newline="").read() != text:
                bad.append(rel)
        if bad:
            print("These files differ from the generator: " + ", ".join(bad))
            return 1
        print("data/ matches the generator.")
        return 0
    for rel, text in files.items():
        path = os.path.join(ROOT, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        print("wrote %s" % rel)
    return 0


if __name__ == "__main__":
    sys.exit(main())
