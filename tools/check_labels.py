#!/usr/bin/env python3
"""Compare how the sample rules (data/sample-wait-rules.json) sort the made up pauses with the TRUE causes.

Usage:
    python3 tools/check_labels.py                 # uses data/sample-wait-rules.json (a pinned copy)
    python3 tools/check_labels.py my-rules.json   # try your own rules file on the same made up pauses

Prints a table of label (the truth, decided before the tool ran) against the
tool's answer. The number to read first is the dangerous one: a pause that was
truly NEEDED (an approval, a legal step, an outside party) that the tool called
AVOIDABLE. The sample data and the rules share an author and a vocabulary, so a
good result here says nothing about your own data.
"""
import csv
import json
import os
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from deadtime.csvio import load_holidays, read_events  # noqa: E402
from deadtime.metrics import analyze  # noqa: E402
from deadtime.rules import classify, load_rules  # noqa: E402
from deadtime.timeparse import format_utc, parse_offset  # noqa: E402


def compute(rules_path=None):
    rules = load_rules(rules_path or os.path.join(ROOT, "data", "sample-wait-rules.json"))
    holidays = load_holidays(os.path.join(ROOT, "config", "holidays.txt"))
    with open(os.path.join(ROOT, "data", "datasets.json"), encoding="utf-8") as handle:
        datasets = json.load(handle)["datasets"]
    table = Counter()
    matched = unmatched = 0
    for ds in datasets:
        offset = parse_offset(ds["tz_offset"])
        data = read_events(os.path.join(ROOT, "data", ds["file"]), offset)
        jobs = analyze(data, offset, holidays, lambda p: classify(p, rules))
        labels = {}
        with open(os.path.join(ROOT, "data", "pause-labels-%s.csv" % ds["name"]), newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                labels[(row["job_id"], row["to_role"], row["to_step"], row["started_utc"])] = row["label"]
        for job in jobs:
            for pause in job.pauses:
                truth = labels.get((pause.job_id, pause.to_role, pause.to_step, format_utc(pause.end)))
                if truth is None:
                    unmatched += 1
                    continue
                matched += 1
                table[(truth, pause.klass)] += 1
    return table, matched, unmatched


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    table, matched, unmatched = compute(argv[0] if argv else None)
    print("Pauses matched to a label: %d (%d pauses had no label, for example after a step was left out)" % (matched, unmatched))
    print("")
    print("%-15s %9s %10s %13s" % ("truth \\ tool", "needed", "avoidable", "unclassified"))
    for truth in ("needed", "avoidable", "human_decides"):
        print("%-15s %9d %10d %13d" % (truth, table[(truth, "needed")], table[(truth, "avoidable")], table[(truth, "unclassified")]))
    dangerous = table[("needed", "avoidable")] + table[("human_decides", "avoidable")]
    print("")
    print("Dangerous (a pause that needs a human, called avoidable): %d" % dangerous)
    print("Safe misses (truly avoidable, left unclassified or called needed): %d" % (
        table[("avoidable", "unclassified")] + table[("avoidable", "needed")]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
