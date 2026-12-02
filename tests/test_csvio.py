import os
import tempfile
import unittest
from datetime import timedelta

from helpers import HEADER, ZERO, write_temp
from deadtime.csvio import EventsFileError, load_holidays, normalize_label, read_events
from deadtime.timeparse import parse_offset


class ReadEventsTest(unittest.TestCase):
    def test_reads_rows_with_a_byte_order_mark_and_other_header_names(self):
        path = write_temp("﻿Ticket,Team Role,Stage,Start,End,Reason\nT1,Sales,qualify,2026-03-02 09:00,2026-03-02 09:30,\n")
        data = read_events(path)
        self.assertEqual(len(data.steps), 1)
        self.assertEqual((data.steps[0].job_id, data.steps[0].role, data.steps[0].step), ("T1", "sales", "qualify"))

    def test_missing_required_column_gives_a_plain_error(self):
        path = write_temp("job_id,role,step,started\nJ1,a,b,2026-03-02 09:00\n")
        with self.assertRaises(EventsFileError) as ctx:
            read_events(path)
        self.assertIn("finished", str(ctx.exception))
        self.assertIn("DATA-FORMAT", str(ctx.exception))

    def test_empty_file_is_refused(self):
        with self.assertRaises(EventsFileError):
            read_events(write_temp("   \n"))

    def test_missing_file_is_refused_without_a_traceback_type_leak(self):
        with self.assertRaises(EventsFileError):
            read_events(os.path.join(tempfile.gettempdir(), "deadtime-does-not-exist.csv"))

    def test_blank_rows_are_skipped_and_row_numbers_count_the_header(self):
        path = write_temp(HEADER + "\nJ1,a,x,2026-03-02 09:00,2026-03-02 10:00,\n,,,,,\nJ1,b,y,2026-03-02 11:00,,\n")
        data = read_events(path)
        self.assertEqual(data.rows_read, 2)
        bad = [i for i in data.issues if i.kind == "missing_finish"]
        self.assertEqual(bad[0].row, 5)

    def test_exact_duplicates_are_removed_and_counted(self):
        row = "J1,a,x,2026-03-02 09:00,2026-03-02 10:00,\n"
        data = read_events(write_temp(HEADER + row + row))
        self.assertEqual((len(data.steps), data.duplicates_removed), (1, 1))
        self.assertEqual([i.kind for i in data.issues], ["duplicate_row"])

    def test_the_same_instant_written_two_ways_is_a_duplicate(self):
        data = read_events(write_temp(
            HEADER + "J1,a,x,2026-03-02 09:00,2026-03-02 10:00,\nJ1,a,x,2026-03-02T09:00:00Z,2026-03-02T10:00:00Z,\n"))
        self.assertEqual(data.duplicates_removed, 1)

    def test_roles_are_tidied(self):
        self.assertEqual(normalize_label("  Sales Desk "), "sales_desk")
        self.assertEqual(normalize_label("QA/Review"), "qa_review")
        self.assertEqual(normalize_label("", "unknown"), "unknown")

    def test_missing_role_is_flagged_and_set_to_unknown(self):
        data = read_events(write_temp(HEADER + "J1,,x,2026-03-02 09:00,2026-03-02 10:00,\n"))
        self.assertEqual(data.steps[0].role, "unknown")
        self.assertIn("missing_role", [i.kind for i in data.issues])

    def test_unreadable_time_marks_the_step_unusable(self):
        data = read_events(write_temp(HEADER + "J1,a,x,soon,2026-03-02 10:00,\n"))
        self.assertEqual(data.steps[0].problem, "unparseable_start")
        self.assertIn("unparseable_start", [i.kind for i in data.issues])

    def test_finish_before_start_is_flagged(self):
        data = read_events(write_temp(HEADER + "J1,a,x,2026-03-02 10:00,2026-03-02 04:30,\n"))
        self.assertEqual(data.steps[0].problem, "finish_before_start")

    def test_row_without_job_id_is_dropped(self):
        data = read_events(write_temp(HEADER + ",a,x,2026-03-02 09:00,2026-03-02 10:00,\nJ1,a,x,2026-03-02 09:00,2026-03-02 10:00,\n"))
        self.assertEqual((len(data.steps), data.dropped_rows), (1, 1))

    def test_semicolon_files_are_read(self):
        data = read_events(write_temp("job_id;role;step;started;finished\nJ1;a;x;2026-03-02 09:00;2026-03-02 10:00\n"))
        self.assertEqual(len(data.steps), 1)

    def test_team_offset_is_applied_to_times_without_a_zone(self):
        data = read_events(write_temp(HEADER + "J1,a,x,2026-03-02 09:00,2026-03-02 10:00,\n"), parse_offset("+05:30"))
        self.assertEqual(data.steps[0].start.hour, 3)
        self.assertEqual(data.steps[0].start.minute, 30)

    def test_a_quoted_note_that_runs_over_several_lines_is_one_row_and_later_row_numbers_stay_right(self):
        text = ("job_id,role,step,started,finished,wait_reason,note\n"
                'J1,a,x,2026-03-02 09:00,2026-03-02 10:00,,"line one\nline two\nline three"\n'
                "J1,b,y,2026-03-02 11:00,,,\n")
        data = read_events(write_temp(text))
        self.assertEqual(len(data.steps), 2)
        self.assertIn("line two", data.steps[0].note)
        missing = [i for i in data.issues if i.kind == "missing_finish"][0]
        self.assertEqual(missing.row, 5)   # the note takes lines 2 to 4, so the next record starts on line 5

    def test_windows_line_endings_are_read(self):
        data = read_events(write_temp("job_id,role,step,started,finished\r\nJ1,a,x,2026-03-02 09:00,2026-03-02 10:00\r\n"))
        self.assertEqual(len(data.steps), 1)

    def test_file_with_only_a_header_is_refused(self):
        with self.assertRaises(EventsFileError):
            read_events(write_temp(HEADER))


class HolidaysTest(unittest.TestCase):
    def test_comments_and_blank_lines_are_ignored(self):
        path = write_temp("# note\n\n2026-05-01  # day\n2026-05-25\n", "holidays.txt")
        self.assertEqual(load_holidays(path), {"2026-05-01", "2026-05-25"})

    def test_a_badly_written_date_is_refused(self):
        with self.assertRaises(EventsFileError):
            load_holidays(write_temp("01/05/2026\n", "holidays.txt"))

    def test_no_file_means_no_holidays(self):
        self.assertEqual(load_holidays(None), set())


if __name__ == "__main__":
    unittest.main()
