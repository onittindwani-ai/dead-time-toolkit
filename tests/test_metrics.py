"""Time maths, checked against answers worked out by hand (minutes noted in each test).

Dates used: 2026-03-02 is a Monday, 2026-03-06 a Friday, 2026-03-07 and 08 a weekend.
"""
import unittest
from datetime import timedelta

from helpers import S, ZERO
from deadtime.metrics import (
    analyze_job, fmt_duration, nonworking_seconds, pct, percentile, summarize,
)
from deadtime.timeparse import parse_time

M = 60


def job(steps, **kw):
    return analyze_job("J", steps, **kw)


class SequentialTest(unittest.TestCase):
    def setUp(self):
        # A 09:00-09:30, B 10:00-10:20, C 11:00-11:10
        self.r = job([
            S("J", "a", "one", "2026-03-02 09:00", "2026-03-02 09:30"),
            S("J", "b", "two", "2026-03-02 10:00", "2026-03-02 10:20"),
            S("J", "c", "three", "2026-03-02 11:00", "2026-03-02 11:10"),
        ])

    def test_lead_is_first_start_to_last_finish(self):
        self.assertEqual(self.r.lead_s, 130 * M)

    def test_working_is_the_sum_of_steps(self):
        self.assertEqual(self.r.working_s, 60 * M)

    def test_waiting_is_lead_minus_working(self):
        self.assertEqual(self.r.waiting_s, 70 * M)

    def test_each_gap_is_a_pause_between_the_right_roles(self):
        got = [(p.from_role, p.to_role, p.duration_s) for p in self.r.pauses]
        self.assertEqual(got, [("a", "b", 30 * M), ("b", "c", 40 * M)])

    def test_pauses_add_up_to_waiting(self):
        self.assertEqual(sum(p.duration_s for p in self.r.pauses), self.r.waiting_s)

    def test_job_is_complete_and_has_no_overlap(self):
        self.assertTrue(self.r.complete)
        self.assertEqual(self.r.overlap_s, 0)


class OverlapTest(unittest.TestCase):
    def test_overlapping_steps_are_not_counted_twice(self):
        # A 09:00-10:00, B 09:30-10:30, C 11:00-11:30. Union 09:00-10:30 = 90, plus 30 = 120.
        r = job([
            S("J", "a", "x", "2026-03-02 09:00", "2026-03-02 10:00"),
            S("J", "b", "y", "2026-03-02 09:30", "2026-03-02 10:30"),
            S("J", "c", "z", "2026-03-02 11:00", "2026-03-02 11:30"),
        ])
        self.assertEqual((r.lead_s, r.working_s, r.waiting_s), (150 * M, 120 * M, 30 * M))
        self.assertEqual(r.overlap_s, 30 * M)
        self.assertEqual([(p.from_role, p.to_role) for p in r.pauses], [("b", "c")])

    def test_a_step_inside_another_adds_nothing(self):
        r = job([
            S("J", "a", "x", "2026-03-02 09:00", "2026-03-02 12:00"),
            S("J", "b", "y", "2026-03-02 10:00", "2026-03-02 11:00"),
        ])
        self.assertEqual((r.lead_s, r.working_s, r.waiting_s, r.overlap_s), (180 * M, 180 * M, 0, 60 * M))
        self.assertEqual(r.pauses, [])

    def test_steps_that_touch_leave_no_pause(self):
        r = job([
            S("J", "a", "x", "2026-03-02 09:00", "2026-03-02 10:00"),
            S("J", "b", "y", "2026-03-02 10:00", "2026-03-02 11:00"),
        ])
        self.assertEqual((r.working_s, r.waiting_s), (120 * M, 0))

    def test_pause_is_attributed_to_the_step_that_finished_last_not_the_contained_one(self):
        r = job([
            S("J", "a", "x", "2026-03-02 09:00", "2026-03-02 09:30"),
            S("J", "b", "y", "2026-03-02 09:10", "2026-03-02 09:20"),
            S("J", "c", "z", "2026-03-02 10:00", "2026-03-02 10:30"),
        ])
        self.assertEqual([(p.from_role, p.to_role, p.duration_s) for p in r.pauses], [("a", "c", 30 * M)])

    def test_input_order_does_not_matter(self):
        steps = [
            S("J", "c", "z", "2026-03-02 11:00", "2026-03-02 11:30"),
            S("J", "a", "x", "2026-03-02 09:00", "2026-03-02 10:00"),
            S("J", "b", "y", "2026-03-02 09:30", "2026-03-02 10:30"),
        ]
        self.assertEqual(job(steps).waiting_s, 30 * M)
        self.assertEqual(job(list(reversed(steps))).waiting_s, 30 * M)


class SpecialRowsTest(unittest.TestCase):
    def test_arrival_with_zero_length_counts_the_wait_before_first_touch(self):
        r = job([
            S("J", "intake", "received", "2026-03-02 09:00", "2026-03-02 09:00"),
            S("J", "sales", "reply", "2026-03-02 09:30", "2026-03-02 10:00"),
        ])
        self.assertEqual((r.lead_s, r.working_s, r.waiting_s), (60 * M, 30 * M, 30 * M))
        self.assertEqual(r.pauses[0].from_role, "intake")

    def test_restart_adds_an_interval_and_is_counted(self):
        # A 09:00-09:30, B 10:00-10:30, A again 11:00-11:20
        r = job([
            S("J", "a", "draft", "2026-03-02 09:00", "2026-03-02 09:30"),
            S("J", "b", "review", "2026-03-02 10:00", "2026-03-02 10:30"),
            S("J", "a", "draft", "2026-03-02 11:00", "2026-03-02 11:20"),
        ])
        self.assertEqual(r.restarts, 1)
        self.assertEqual((r.lead_s, r.working_s, r.waiting_s), (140 * M, 80 * M, 60 * M))
        self.assertEqual([(p.from_role, p.to_role) for p in r.pauses], [("a", "b"), ("b", "a")])

    def test_missing_finish_is_left_out_and_the_job_is_incomplete(self):
        r = job([
            S("J", "a", "x", "2026-03-02 09:00", "2026-03-02 09:30"),
            S("J", "b", "y", "2026-03-02 10:00", None, problem="missing_finish"),
            S("J", "c", "z", "2026-03-02 11:00", "2026-03-02 11:10"),
        ])
        self.assertFalse(r.complete)
        self.assertEqual(r.problems, ("missing_finish",))
        self.assertEqual((r.lead_s, r.working_s, r.waiting_s), (130 * M, 40 * M, 90 * M))
        self.assertEqual(r.usable_steps, 2)
        self.assertEqual(r.total_steps, 3)

    def test_last_activity_uses_even_the_unusable_rows(self):
        r = job([
            S("J", "a", "x", "2026-03-02 09:00", "2026-03-02 09:30"),
            S("J", "b", "y", "2026-03-02 15:00", None, problem="missing_finish"),
        ])
        self.assertEqual(r.last_activity, parse_time("2026-03-02 15:00"))
        self.assertEqual(r.last_role, "b")

    def test_a_job_with_no_usable_step_has_no_numbers(self):
        r = job([S("J", "a", "x", None, None, problem="missing_start")])
        self.assertFalse(r.complete)
        self.assertEqual((r.usable_steps, r.lead_s, r.working_s, r.waiting_s), (0, 0, 0, 0))

    def test_single_step_has_no_waiting(self):
        r = job([S("J", "a", "x", "2026-03-02 09:00", "2026-03-02 09:45")])
        self.assertEqual((r.lead_s, r.working_s, r.waiting_s), (45 * M, 45 * M, 0))

    def test_same_instant_in_two_zones_touches(self):
        r = job([
            S("J", "a", "x", "2026-03-02T08:00:00+05:30", "2026-03-02T09:00:00+05:30"),   # 02:30Z to 03:30Z
            S("J", "b", "y", "2026-03-02T03:30:00Z", "2026-03-02T04:30:00Z"),
        ])
        self.assertEqual((r.working_s, r.waiting_s), (120 * M, 0))


class NonWorkingTest(unittest.TestCase):
    def test_weekend_gap_counts_saturday_and_sunday_only(self):
        # Friday 16:30 to Monday 09:00 = 64.5 h; the weekend inside is 48 h.
        r = job([
            S("J", "a", "x", "2026-03-06 16:00", "2026-03-06 16:30"),
            S("J", "b", "y", "2026-03-09 09:00", "2026-03-09 09:30"),
        ])
        self.assertEqual(r.waiting_s, int(64.5 * 3600))
        self.assertEqual(r.nonworking_wait_s, 48 * 3600)

    def test_team_offset_moves_the_weekend(self):
        # At +10:00 the Friday 16:30Z finish is Saturday 02:30 local. Saturday 02:30 to Monday 00:00 = 45.5 h.
        got = nonworking_seconds(parse_time("2026-03-06 16:30"), parse_time("2026-03-09 09:00"),
                                 timedelta(hours=10), set())
        self.assertEqual(got, int(45.5 * 3600))

    def test_listed_holiday_counts_a_full_day(self):
        r = job([
            S("J", "a", "x", "2026-03-02 17:00", "2026-03-02 17:30"),
            S("J", "b", "y", "2026-03-04 09:00", "2026-03-04 09:30"),
        ], holidays={"2026-03-03"})
        self.assertEqual(r.nonworking_wait_s, 24 * 3600)

    def test_a_weekday_gap_has_no_nonworking_time(self):
        self.assertEqual(nonworking_seconds(parse_time("2026-03-03 09:00"), parse_time("2026-03-03 17:00"), ZERO, set()), 0)

    def test_empty_or_backwards_range_is_zero(self):
        t = parse_time("2026-03-07 09:00")
        self.assertEqual(nonworking_seconds(t, t, ZERO, set()), 0)
        self.assertEqual(nonworking_seconds(t, t - timedelta(hours=1), ZERO, set()), 0)


class SummaryTest(unittest.TestCase):
    def setUp(self):
        a = analyze_job("A", [S("A", "a", "x", "2026-03-02 09:00", "2026-03-02 09:30"),
                              S("A", "b", "y", "2026-03-02 10:00", "2026-03-02 10:20"),
                              S("A", "c", "z", "2026-03-02 11:00", "2026-03-02 11:10")])      # 130 / 60 / 70
        b = analyze_job("B", [S("B", "a", "x", "2026-03-02 09:00", "2026-03-02 10:00"),
                              S("B", "b", "y", "2026-03-02 09:30", "2026-03-02 10:30"),
                              S("B", "c", "z", "2026-03-02 11:00", "2026-03-02 11:30")])      # 150 / 120 / 30
        c = analyze_job("C", [S("C", "a", "x", "2026-03-02 09:00", "2026-03-02 12:00"),
                              S("C", "b", "y", "2026-03-02 10:00", "2026-03-02 11:00")])      # 180 / 180 / 0
        self.s = summarize([a, b, c])

    def test_totals(self):
        self.assertEqual(self.s["lead_total_s"], 460 * M)
        self.assertEqual(self.s["working_total_s"], 360 * M)
        self.assertEqual(self.s["waiting_total_s"], 100 * M)

    def test_medians_and_tail(self):
        self.assertEqual(self.s["lead_median_s"], 150 * M)
        self.assertEqual(self.s["waiting_median_s"], 30 * M)
        self.assertEqual(self.s["lead_p90_s"], 180 * M)

    def test_jobs_where_waiting_is_longer(self):
        self.assertEqual(self.s["jobs_waiting_longer"], 1)
        self.assertEqual(self.s["jobs_waiting_longer_share"], 33.3)

    def test_waiting_share_of_lead(self):
        self.assertEqual(self.s["waiting_share_of_lead"], 21.7)

    def test_handoff_table_is_ranked_by_total_waiting(self):
        first = self.s["handoffs"][0]
        self.assertEqual((first["from_role"], first["to_role"], first["total_s"]), ("b", "c", 70 * M))

    def test_incomplete_jobs_are_left_out_by_default_and_listed_as_open(self):
        bad = analyze_job("D", [S("D", "a", "x", "2026-03-02 09:00", "2026-03-02 09:30"),
                                S("D", "b", "y", "2026-03-02 10:00", None, problem="missing_finish")])
        s = summarize([bad])
        self.assertEqual((s["jobs_used"], s["jobs_incomplete"]), (0, 1))
        self.assertEqual(s["open_jobs"][0]["job_id"], "D")
        s2 = summarize([bad], include_incomplete=True)
        self.assertEqual(s2["jobs_used"], 1)

    def test_no_jobs_gives_a_plain_verdict_not_a_crash(self):
        s = summarize([])
        self.assertIn("no complete jobs", s["verdict"])


class FormatTest(unittest.TestCase):
    def test_fmt_duration_shapes(self):
        self.assertEqual(fmt_duration(40), "40s")
        self.assertEqual(fmt_duration(12 * M), "12m")
        self.assertEqual(fmt_duration(5 * 3600 + 20 * M), "5h 20m")
        self.assertEqual(fmt_duration(3 * 86400 + 4 * 3600 + 5 * M), "3d 4h")
        self.assertEqual(fmt_duration(2 * 86400), "2d")

    def test_percentile_nearest_rank(self):
        self.assertEqual(percentile([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 90), 9)
        self.assertEqual(percentile([], 90), 0.0)

    def test_pct_handles_zero(self):
        self.assertEqual(pct(1, 0), 0.0)
        self.assertEqual(pct(1, 3), 33.3)


if __name__ == "__main__":
    unittest.main()
