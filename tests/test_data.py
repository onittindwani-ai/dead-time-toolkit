import csv
import importlib.util
import json
import os
import re
import sys
import unittest
from collections import Counter

from helpers import ROOT
from deadtime.csvio import read_events
from deadtime.metrics import analyze
from deadtime.timeparse import parse_offset


def load_tool(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


with open(os.path.join(ROOT, "data", "datasets.json"), encoding="utf-8") as _handle:
    MANIFEST = json.load(_handle)["datasets"]


def analyzed(ds):
    offset = parse_offset(ds["tz_offset"])
    data = read_events(os.path.join(ROOT, "data", ds["file"]), offset)
    return data, analyze(data, offset)


class DatasetShapeTest(unittest.TestCase):
    def test_three_datasets_and_at_least_150_jobs(self):
        self.assertEqual(sorted(d["name"] for d in MANIFEST), ["inquiries", "invoices", "tickets"])
        total = 0
        for ds in MANIFEST:
            data, jobs = analyzed(ds)
            self.assertEqual(len(jobs), ds["jobs"], ds["name"])
            self.assertGreaterEqual(len(jobs), 50, ds["name"])
            total += len(jobs)
        self.assertGreaterEqual(total, 150)

    def test_job_ids_follow_the_dataset_prefix(self):
        prefix = {"inquiries": "INQ-", "invoices": "INV-", "tickets": "TKT-"}
        for ds in MANIFEST:
            _, jobs = analyzed(ds)
            self.assertTrue(all(j.job_id.startswith(prefix[ds["name"]]) for j in jobs), ds["name"])

    def test_shipped_files_equal_the_generator_output(self):
        tool = load_tool("make_sample_data")
        for rel, text in tool.generate_all().items():
            with open(os.path.join(ROOT, rel), encoding="utf-8", newline="") as handle:
                self.assertEqual(handle.read(), text, rel)

    def test_the_generator_is_repeatable(self):
        tool = load_tool("make_sample_data")
        self.assertEqual(tool.generate_all(), tool.generate_all())

    def test_only_reserved_example_addresses_exist_in_data(self):
        for name in os.listdir(os.path.join(ROOT, "data")):
            with open(os.path.join(ROOT, "data", name), encoding="utf-8") as handle:
                for address in re.findall(r"[A-Za-z0-9._%+]+@[A-Za-z0-9.\-]+\.[a-z]{2,}", handle.read()):
                    self.assertTrue(address.endswith(".example.test"), (name, address))


class MessinessTest(unittest.TestCase):
    """The data must be hard on purpose. If a kind of mess disappears, a test says so."""

    def setUp(self):
        self.kinds = Counter()
        self.complete = self.total = 0
        self.raw = ""
        for ds in MANIFEST:
            data, jobs = analyzed(ds)
            for issue in data.issues:
                self.kinds[issue.kind] += 1
            self.complete += sum(1 for j in jobs if j.complete)
            self.total += len(jobs)
            self.kinds["restart_jobs"] += sum(1 for j in jobs if j.restarts)
            self.kinds["overlap_jobs"] += sum(1 for j in jobs if j.overlap_s > 0)
            self.kinds["weekend_wait_s"] += sum(j.nonworking_wait_s for j in jobs)
            with open(os.path.join(ROOT, "data", ds["file"]), encoding="utf-8") as handle:
                self.raw += handle.read()

    def test_each_kind_of_mess_is_present(self):
        for kind in ("missing_finish", "missing_start", "finish_before_start", "duplicate_row", "restart_jobs", "overlap_jobs"):
            self.assertGreater(self.kinds[kind], 0, kind)

    def test_weekend_and_holiday_waits_exist(self):
        self.assertGreater(self.kinds["weekend_wait_s"], 0)

    def test_time_formats_and_zones_are_mixed(self):
        self.assertRegex(self.raw, r"\d{4}-\d{2}-\d{2} \d{2}:\d{2},")
        self.assertRegex(self.raw, r"T\d{2}:\d{2}:\d{2}Z,")
        self.assertRegex(self.raw, r"T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2},")
        self.assertRegex(self.raw, r"T\d{2}:\d{2}:\d{2},")

    def test_roles_come_with_odd_capitals_and_spaces(self):
        self.assertRegex(self.raw, r",[A-Z_]+,[a-z_]+,\d{4}")
        self.assertRegex(self.raw, r", ,[a-z_]+,\d{4}|,[a-z_]+ ,[a-z_]+,\d{4}")

    def test_some_jobs_are_complete_and_some_are_not(self):
        share = self.complete / float(self.total)
        self.assertGreater(share, 0.6)
        self.assertLess(share, 0.95)

    def test_many_reasons_are_blank(self):
        blank = total = 0
        for ds in MANIFEST:
            with open(os.path.join(ROOT, "data", ds["file"]), newline="", encoding="utf-8") as handle:
                for row in csv.DictReader(handle):
                    total += 1
                    blank += 0 if row["wait_reason"].strip() else 1
        self.assertGreater(blank / float(total), 0.3)


class LabelTest(unittest.TestCase):
    def test_labels_were_written_for_every_dataset_with_the_three_answers(self):
        seen = Counter()
        for ds in MANIFEST:
            with open(os.path.join(ROOT, "data", "pause-labels-%s.csv" % ds["name"]), newline="", encoding="utf-8") as handle:
                for row in csv.DictReader(handle):
                    seen[row["label"]] += 1
        self.assertEqual(sorted(seen), ["avoidable", "human_decides", "needed"])

    def test_the_shipped_rules_never_call_a_needed_pause_avoidable(self):
        tool = load_tool("check_labels")
        table, matched, unmatched = tool.compute()
        self.assertGreaterEqual(matched, 900)
        self.assertLessEqual(unmatched, 5)
        self.assertEqual(table[("needed", "avoidable")], 0)
        self.assertEqual(table[("human_decides", "avoidable")], 0)

    def test_pauses_that_are_truly_needed_are_recognised_almost_always(self):
        tool = load_tool("check_labels")
        table, _, _ = tool.compute()
        needed = sum(v for (truth, _), v in table.items() if truth == "needed")
        self.assertGreaterEqual(table[("needed", "needed")] / float(needed), 0.95)

    def test_the_rules_stay_honest_about_what_they_cannot_tell(self):
        tool = load_tool("check_labels")
        table, _, _ = tool.compute()
        self.assertGreater(table[("avoidable", "unclassified")], 0)   # blank or mistyped reasons stay unclassified
        self.assertGreater(table[("human_decides", "unclassified")], 0)


if __name__ == "__main__":
    unittest.main()
