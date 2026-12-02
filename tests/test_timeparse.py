import unittest
from datetime import datetime, timedelta

from helpers import ZERO  # noqa: F401  (also puts the kit on sys.path)
from deadtime.timeparse import (
    TimeParseError, UTC, format_utc, is_missing, local_naive, parse_offset, parse_time,
)


class ParseTimeTest(unittest.TestCase):
    def test_space_and_t_separator_are_the_same_instant(self):
        self.assertEqual(parse_time("2026-03-02 09:05"), parse_time("2026-03-02T09:05:00"))

    def test_seconds_are_optional_and_read(self):
        self.assertEqual(parse_time("2026-03-02T09:05:30"), datetime(2026, 3, 2, 9, 5, 30, tzinfo=UTC))

    def test_z_means_utc_even_on_old_python(self):
        self.assertEqual(parse_time("2026-03-02T09:05:30Z"), datetime(2026, 3, 2, 9, 5, 30, tzinfo=UTC))

    def test_positive_offset_is_converted_to_utc(self):
        self.assertEqual(parse_time("2026-03-02T09:00:00+05:30"), datetime(2026, 3, 2, 3, 30, tzinfo=UTC))

    def test_negative_offset_without_colon(self):
        self.assertEqual(parse_time("2026-03-02T09:00:00-0500"), datetime(2026, 3, 2, 14, 0, tzinfo=UTC))

    def test_two_zones_can_name_the_same_instant(self):
        self.assertEqual(parse_time("2026-03-02T09:00:00+05:30"), parse_time("2026-03-02T03:30:00Z"))
        self.assertEqual(parse_time("2026-03-02T04:30:00+01:00"), parse_time("2026-03-02T03:30:00Z"))

    def test_time_without_zone_uses_the_team_offset(self):
        self.assertEqual(parse_time("2026-03-02 09:00", parse_offset("+05:30")), datetime(2026, 3, 2, 3, 30, tzinfo=UTC))

    def test_single_digit_hour_and_fraction(self):
        self.assertEqual(parse_time("2026-3-2 9:05:01.5"), datetime(2026, 3, 2, 9, 5, 1, 500000, tzinfo=UTC))

    def test_date_only_is_midnight(self):
        self.assertEqual(parse_time("2026-03-02"), datetime(2026, 3, 2, tzinfo=UTC))

    def test_missing_markers_give_none(self):
        for text in ("", "  ", "null", "N/A", "none", None):
            self.assertIsNone(parse_time(text), repr(text))
            self.assertTrue(is_missing(text))

    def test_slash_dates_are_refused_as_ambiguous(self):
        with self.assertRaises(TimeParseError) as ctx:
            parse_time("03/04/2026 09:00")
        self.assertIn("ambiguous", str(ctx.exception))

    def test_not_a_real_date_is_refused(self):
        with self.assertRaises(TimeParseError):
            parse_time("2026-02-30 09:00")
        with self.assertRaises(TimeParseError):
            parse_time("2026-13-01 09:00")
        with self.assertRaises(TimeParseError):
            parse_time("2026-03-02 25:00")

    def test_zone_without_time_is_refused(self):
        with self.assertRaises(TimeParseError):
            parse_time("2026-03-02-05")

    def test_garbage_is_refused_with_a_plain_message(self):
        with self.assertRaises(TimeParseError) as ctx:
            parse_time("next tuesday")
        self.assertIn("YYYY-MM-DD", str(ctx.exception))


class OffsetTest(unittest.TestCase):
    def test_offset_forms(self):
        self.assertEqual(parse_offset("+05:30"), timedelta(hours=5, minutes=30))
        self.assertEqual(parse_offset("-0500"), timedelta(hours=-5))
        self.assertEqual(parse_offset("+01"), timedelta(hours=1))
        self.assertEqual(parse_offset("Z"), ZERO)
        self.assertEqual(parse_offset(""), ZERO)

    def test_named_zone_is_refused_with_advice(self):
        with self.assertRaises(TimeParseError) as ctx:
            parse_offset("Asia/Kolkata")
        self.assertIn("fixed offset", str(ctx.exception))

    def test_out_of_range_offset_is_refused(self):
        with self.assertRaises(TimeParseError):
            parse_offset("+15:00")
        with self.assertRaises(TimeParseError):
            parse_offset("+05:75")


class FormatTest(unittest.TestCase):
    def test_format_is_always_utc_with_z(self):
        self.assertEqual(format_utc(parse_time("2026-03-02T09:00:00+05:30")), "2026-03-02T03:30:00Z")

    def test_local_naive_applies_offset(self):
        self.assertEqual(local_naive(parse_time("2026-03-02T03:30:00Z"), timedelta(hours=5, minutes=30)),
                         datetime(2026, 3, 2, 9, 0))


if __name__ == "__main__":
    unittest.main()
