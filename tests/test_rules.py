import json
import unittest
from datetime import datetime, timedelta

from helpers import write_temp
from deadtime.model import Pause
from deadtime.rules import RulesError, classify, load_rules, validate_rules
from deadtime.timeparse import UTC


def pause(hours=2.0, reason="", from_role="sales", to_role="manager", from_step="estimate", to_step="review"):
    start = datetime(2026, 3, 2, 9, 0, tzinfo=UTC)
    return Pause("J", from_role, from_step, to_role, to_step, start, start + timedelta(hours=hours),
                 int(hours * 3600), wait_reason=reason)


def rules(*items):
    return validate_rules({"rules": list(items)})


APPROVAL = {"name": "approval", "class": "needed", "needs_human": True, "match": {"wait_reason_contains": ["Approval", "sign off"]}}
QUEUE = {"name": "queue", "class": "avoidable", "match": {"wait_reason_contains": ["queue"]}, "suggested_help": ["routing"]}


class ClassifyTest(unittest.TestCase):
    def test_no_match_is_unclassified_and_never_avoidable(self):
        self.assertEqual(classify(pause(reason="who knows"), rules(APPROVAL, QUEUE))[0], "unclassified")

    def test_no_rules_at_all_means_everything_is_unclassified(self):
        self.assertEqual(classify(pause(reason="approval"), [])[0], "unclassified")

    def test_a_blank_reason_is_unclassified_when_no_role_or_step_rule_matches(self):
        self.assertEqual(classify(pause(reason=""), rules(APPROVAL, QUEUE))[0], "unclassified")

    def test_first_matching_rule_wins(self):
        both = rules(QUEUE, dict(APPROVAL, match={"wait_reason_contains": ["queue"]}))
        self.assertEqual(classify(pause(reason="in the queue"), both)[1], "queue")
        swapped = rules(dict(APPROVAL, match={"wait_reason_contains": ["queue"]}), QUEUE)
        self.assertEqual(classify(pause(reason="in the queue"), swapped)[1], "approval")

    def test_words_match_without_regard_to_capitals(self):
        self.assertEqual(classify(pause(reason="WAITING FOR MANAGER APPROVAL"), rules(APPROVAL))[0], "needed")

    def test_needs_human_and_help_are_carried(self):
        klass, name, human, help_ = classify(pause(reason="needs sign off"), rules(APPROVAL))
        self.assertEqual((klass, name, human, help_), ("needed", "approval", True, ()))
        self.assertEqual(classify(pause(reason="queue"), rules(QUEUE))[3], ("routing",))

    def test_role_and_step_matches(self):
        r = rules({"name": "r", "class": "needed", "match": {"to_role": ["Manager"], "to_step_contains": ["rev"]}})
        self.assertEqual(classify(pause(), r)[0], "needed")
        self.assertEqual(classify(pause(to_role="sales"), r)[0], "unclassified")
        self.assertEqual(classify(pause(to_step="send"), r)[0], "unclassified")

    def test_every_key_must_match(self):
        r = rules({"name": "r", "class": "avoidable", "match": {"from_role": ["sales"], "wait_reason_contains": ["queue"]}})
        self.assertEqual(classify(pause(reason="queue"), r)[0], "avoidable")
        self.assertEqual(classify(pause(reason="queue", from_role="intake"), r)[0], "unclassified")

    def test_min_hours(self):
        r = rules({"name": "long", "class": "avoidable", "match": {"min_hours": 4, "to_role": ["manager"]}})
        self.assertEqual(classify(pause(hours=3.9), r)[0], "unclassified")
        self.assertEqual(classify(pause(hours=4), r)[0], "avoidable")


class ValidateTest(unittest.TestCase):
    def test_bad_class_is_refused(self):
        with self.assertRaises(RulesError):
            rules({"name": "x", "class": "maybe", "match": {"to_role": ["a"]}})

    def test_an_empty_match_is_refused_because_it_would_hit_everything(self):
        with self.assertRaises(RulesError) as ctx:
            rules({"name": "x", "class": "needed", "match": {}})
        self.assertIn("every pause", str(ctx.exception))

    def test_unknown_keys_are_refused_so_typos_do_not_pass_silently(self):
        with self.assertRaises(RulesError):
            rules({"name": "x", "class": "needed", "match": {"to_rol": ["a"]}})
        with self.assertRaises(RulesError):
            rules({"name": "x", "class": "needed", "matchh": {}, "match": {"to_role": ["a"]}})

    def test_duplicate_names_and_bad_help_are_refused(self):
        with self.assertRaises(RulesError):
            rules(QUEUE, QUEUE)
        with self.assertRaises(RulesError):
            rules(dict(QUEUE, suggested_help=["send_email"]))

    def test_the_pinned_sample_rules_keep_human_gates_above_avoidable_rules(self):
        import os
        from helpers import ROOT
        loaded = load_rules(os.path.join(ROOT, "data", "sample-wait-rules.json"))
        classes = [r["class"] for r in loaded]
        first_avoidable = classes.index("avoidable")
        self.assertTrue(all(r["class"] == "needed" for r in loaded[:first_avoidable]))
        self.assertTrue(all(r["needs_human"] is False for r in loaded if r["class"] == "avoidable"))

    def test_the_owners_rules_file_in_config_only_has_to_be_valid(self):
        import os
        from helpers import ROOT
        self.assertGreaterEqual(len(load_rules(os.path.join(ROOT, "config", "wait_rules.json"))), 1)

    def test_broken_json_gives_a_plain_message(self):
        with self.assertRaises(RulesError) as ctx:
            load_rules(write_temp("{not json", "rules.json"))
        self.assertIn("not valid JSON", str(ctx.exception))

    def test_missing_rules_file_is_refused(self):
        with self.assertRaises(RulesError):
            load_rules("/nonexistent/deadtime-rules.json")


if __name__ == "__main__":
    unittest.main()
