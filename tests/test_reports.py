import contextlib
import csv
import io
import json
import os
import re
import tempfile
import unittest

from helpers import HEADER, ROOT, write_temp
from deadtime import cli
from deadtime.csvio import read_events
from deadtime.metrics import analyze, summarize
from deadtime.report import render_markdown, write_reports
from deadtime.report_html import PALETTE, TEXT_PAIRS, render_html
from deadtime.rules import classify, load_rules

EVENTS = HEADER + """J1,intake,received,2026-03-02 09:00,2026-03-02 09:00,
J1,sales,qualify,2026-03-02 10:00,2026-03-02 10:30,nobody picked it up
J1,manager,manager_approval,2026-03-03 10:00,2026-03-03 10:20,waiting for manager approval
J2,intake,received,2026-03-06 16:00,2026-03-06 16:00,
J2,sales,qualify,2026-03-09 09:30,2026-03-09 10:00,
J3,intake,received,2026-03-02 09:00,2026-03-02 09:00,
J3,sales,qualify,2026-03-02 10:00,,
"""


def run_cli(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = cli.main(list(args))
        except SystemExit as exc:
            code = exc.code
    return code, out.getvalue(), err.getvalue()


def build(text=EVENTS):
    rules = load_rules(os.path.join(ROOT, "data", "sample-wait-rules.json"))
    data = read_events(write_temp(text))
    jobs = analyze(data, classifier=lambda p: classify(p, rules))
    return data, jobs, summarize(jobs)


def luminance(hexcolor):
    channels = [int(hexcolor[i:i + 2], 16) / 255.0 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


class ReportContentTest(unittest.TestCase):
    def setUp(self):
        self.data, self.jobs, self.summary = build()
        self.quality = {"rows_read": 7, "duplicates_removed": 0, "dropped_rows": 0, "issue_counts": {"missing_finish": 1}}

    def test_incomplete_job_is_left_out_and_listed(self):
        self.assertEqual((self.summary["jobs_used"], self.summary["jobs_incomplete"]), (2, 1))
        self.assertEqual(self.summary["open_jobs"][0]["job_id"], "J3")

    def test_weekend_wait_is_reported_separately(self):
        j2 = [j for j in self.jobs if j.job_id == "J2"][0]
        self.assertEqual(j2.nonworking_wait_s, 48 * 3600)
        self.assertGreater(self.summary["nonworking_share_of_wait"], 0)

    def test_approval_pause_is_needed_and_marked_for_a_human(self):
        pauses = [p for j in self.jobs for p in j.pauses if p.to_step == "manager_approval"]
        self.assertEqual((pauses[0].klass, pauses[0].needs_human), ("needed", True))

    def test_markdown_has_every_section_and_honest_limits(self):
        text = render_markdown(self.summary, "Test report", "events.csv", self.quality)
        for heading in ("## The short version", "## Key numbers", "## Needed or avoidable?", "## Biggest handoffs",
                        "## Biggest single pauses", "## Data quality", "## Read this before you act"):
            self.assertIn(heading, text)
        self.assertIn("does not prove that AI saved any time", text)
        self.assertIn("Never use it to rank or judge a person", text)

    def test_html_is_self_contained(self):
        page = render_html(self.summary, "Test report", "events.csv", self.quality)
        urls = set(re.findall(r"https?://[^\s\"'<>)]+", page))
        self.assertEqual(urls, {"https://github.com/onittindwani-ai/dead-time-toolkit"})
        for banned in ("<link", "@import", " src=", "fonts.googleapis", "fetch(", "XMLHttpRequest", "WebSocket"):
            self.assertNotIn(banned, page)

    def test_html_respects_reduced_motion_and_works_without_scripts(self):
        page = render_html(self.summary, "Test report", "events.csv", self.quality)
        self.assertIn("prefers-reduced-motion", page)
        self.assertIn(".js .reveal{opacity:0", page)  # hidden only when the script has switched the page to 'js'
        self.assertNotIn("\n.reveal{opacity:0", page)

    def test_html_has_the_coffee_and_beige_palette_and_glass(self):
        page = render_html(self.summary, "Test report", "events.csv", self.quality)
        for colour in PALETTE.values():
            self.assertIn(colour, page)
        self.assertIn("backdrop-filter", page)

    def test_html_escapes_text_from_the_data(self):
        evil = EVENTS.replace("J1,intake", "<script>alert(1)</script>,intake", 1)
        data, jobs, summary = build(evil)
        page = render_html(summary, "<b>t</b>", "x<y.csv", {"rows_read": 1, "issue_counts": {}})
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertNotIn("<b>t</b>", page)

    def test_every_text_colour_pair_passes_wcag_aa(self):
        for fg, bg in TEXT_PAIRS:
            self.assertGreaterEqual(contrast(PALETTE[fg], PALETTE[bg]), 4.5, "%s on %s" % (fg, bg))

    def test_html_forces_the_final_state_after_a_moment_so_nothing_stays_faded(self):
        page = render_html(self.summary, "Test report", "events.csv", self.quality)
        self.assertIn(".shown .reveal{opacity:1!important", page)
        self.assertIn("setTimeout(function(){forced=true;root.className+=' shown'", page)

    def test_html_has_a_status_chip_and_a_copy_button_with_feedback(self):
        page = render_html(self.summary, "Test report", "events.csv", self.quality)
        self.assertIn('id="status"', page)
        self.assertIn("Reading your jobs", page)
        self.assertIn('id="copy"', page)
        self.assertIn("button.act.busy", page)

    def test_synthetic_label_appears_when_asked(self):
        folder = tempfile.mkdtemp(prefix="deadtime-rep-")
        paths = write_reports(folder, self.summary, self.jobs, self.data, "T", "events.csv", synthetic=True)
        with open(paths["html"], encoding="utf-8") as handle:
            self.assertIn("Made up sample data", handle.read())
        with open(paths["markdown"], encoding="utf-8") as handle:
            self.assertIn("Made up sample data", handle.read())


class OutputFilesTest(unittest.TestCase):
    def test_all_report_files_are_written_and_consistent(self):
        data, jobs, summary = build()
        folder = tempfile.mkdtemp(prefix="deadtime-rep-")
        paths = write_reports(folder, summary, jobs, data, "T", "events.csv")
        self.assertEqual(sorted(os.path.basename(p) for p in paths.values()),
                         ["issues.csv", "jobs.csv", "pauses.csv", "report.html", "report.md", "summary.json"])
        with open(paths["summary"], encoding="utf-8") as handle:
            doc = json.load(handle)
        self.assertEqual(doc["jobs_used"], 2)
        self.assertIn("quality", doc)
        with open(paths["jobs"], newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        for r in rows:
            self.assertEqual(int(r["lead_s"]), int(r["working_s"]) + int(r["waiting_s"]))
        with open(paths["pauses"], newline="", encoding="utf-8") as handle:
            pauses = list(csv.DictReader(handle))
        self.assertTrue(all(p["class"] in ("needed", "avoidable", "unclassified") for p in pauses))

    def test_format_option_limits_what_is_written(self):
        data, jobs, summary = build()
        paths = write_reports(tempfile.mkdtemp(prefix="deadtime-rep-"), summary, jobs, data, "T", "e.csv", formats="md")
        self.assertNotIn("html", paths)


class CliTest(unittest.TestCase):
    def test_report_command_writes_files_and_prints_the_verdict(self):
        folder = tempfile.mkdtemp(prefix="deadtime-cli-")
        code, out, _ = run_cli("report", write_temp(EVENTS), "--out-dir", folder)
        self.assertEqual(code, 0)
        self.assertIn("Across 2 jobs", out)
        self.assertTrue(os.path.exists(os.path.join(folder, "report.html")))

    def test_bad_file_gives_a_plain_problem_and_exit_code_2(self):
        code, _, err = run_cli("report", write_temp("a,b\n1,2\n"))
        self.assertEqual(code, 2)
        self.assertTrue(err.startswith("Problem:"))
        self.assertNotIn("Traceback", err)

    def test_negative_offsets_work_without_an_equals_sign(self):
        self.assertEqual(cli.fix_argv(["report", "f.csv", "--tz-offset", "-05:00", "--top", "3"]),
                         ["report", "f.csv", "--tz-offset=-05:00", "--top", "3"])
        code, _, _ = run_cli("check", write_temp(EVENTS), "--tz-offset", "-05:00")
        self.assertEqual(code, 0)

    def test_check_lists_problems_with_row_numbers(self):
        code, out, _ = run_cli("check", write_temp(EVENTS))
        self.assertEqual(code, 0)
        self.assertIn("row 8", out)
        self.assertIn("missing_finish", out)

    def test_a_named_time_zone_is_refused(self):
        code, _, err = run_cli("check", write_temp(EVENTS), "--tz-offset", "Asia/Kolkata")
        self.assertEqual(code, 2)
        self.assertIn("fixed offset", err)

    def test_since_and_until_pick_jobs_by_the_day_they_started(self):
        folder = tempfile.mkdtemp(prefix="deadtime-cli-")
        code, out, _ = run_cli("report", write_temp(EVENTS), "--out-dir", folder, "--since", "2026-03-06", "--until", "2026-03-08")
        self.assertEqual(code, 0)
        with open(os.path.join(folder, "summary.json"), encoding="utf-8") as handle:
            self.assertEqual(json.load(handle)["jobs_total"], 1)

    def test_rules_none_leaves_everything_unclassified(self):
        folder = tempfile.mkdtemp(prefix="deadtime-cli-")
        run_cli("report", write_temp(EVENTS), "--out-dir", folder, "--rules", "none")
        with open(os.path.join(folder, "summary.json"), encoding="utf-8") as handle:
            classes = json.load(handle)["classes"]
        self.assertEqual((classes["needed"]["pauses"], classes["avoidable"]["pauses"]), (0, 0))

    def test_demo_runs_on_all_three_sample_datasets(self):
        folder = tempfile.mkdtemp(prefix="deadtime-demo-")
        code, out, _ = run_cli("demo", "--out-dir", folder)
        self.assertEqual(code, 0)
        for name in ("inquiries", "invoices", "tickets"):
            self.assertTrue(os.path.exists(os.path.join(folder, name, "report.html")), name)
        self.assertIn("Customer inquiries", out)

    def test_split_keeps_whole_jobs_together(self):
        folder = tempfile.mkdtemp(prefix="deadtime-split-")
        before, after = os.path.join(folder, "b.csv"), os.path.join(folder, "a.csv")
        code, out, _ = run_cli("split", write_temp(EVENTS), "--date", "2026-03-04", "--out-before", before, "--out-after", after)
        self.assertEqual(code, 0)
        with open(before, newline="", encoding="utf-8") as handle:
            self.assertEqual({r["job_id"] for r in csv.DictReader(handle)}, {"J1", "J3"})
        with open(after, newline="", encoding="utf-8") as handle:
            self.assertEqual({r["job_id"] for r in csv.DictReader(handle)}, {"J2"})

    def test_split_creates_the_folders_it_writes_into(self):
        folder = tempfile.mkdtemp(prefix="deadtime-split-")
        before = os.path.join(folder, "new", "deeper", "b.csv")
        after = os.path.join(folder, "new", "deeper", "a.csv")
        code, _, _ = run_cli("split", write_temp(EVENTS), "--date", "2026-03-04", "--out-before", before, "--out-after", after)
        self.assertEqual(code, 0)
        self.assertTrue(os.path.exists(before) and os.path.exists(after))

    def test_split_defaults_point_into_the_work_folder(self):
        parser = cli.make_parser()
        args = parser.parse_args(["split", "x.csv", "--date", "2026-03-04"])
        self.assertEqual((args.out_before, args.out_after), ("work/before.csv", "work/after.csv"))

    def test_compare_prints_a_table_and_the_warnings(self):
        folder = tempfile.mkdtemp(prefix="deadtime-cmp-")
        out_path = os.path.join(folder, "compare.md")
        code, _, _ = run_cli("compare", write_temp(EVENTS), write_temp(EVENTS, "b.csv"), "--out", out_path)
        self.assertEqual(code, 0)
        with open(out_path, encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("Too few jobs", text)
        self.assertIn("does not prove that AI saved time", text)
        self.assertIn("no change", text)

    def test_version_flag(self):
        code, out, _ = run_cli("--version")
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
