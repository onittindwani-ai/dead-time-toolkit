"""Sort pauses into needed, avoidable or unclassified using a plain rules file.

The rules file is JSON: {"rules": [ {...}, {...} ]}. Rules are tried in order and
the FIRST one that matches wins. A pause that matches no rule is "unclassified",
which means a human decides. The tool never calls a pause avoidable on a guess.

A rule looks like:
  {
    "name": "manager approval",
    "class": "needed",                      # needed or avoidable
    "needs_human": true,                    # a person must decide this one
    "match": {                              # every key must match (AND)
        "wait_reason_contains": ["approval", "sign off"],   # any of these words (OR)
        "to_role": ["manager"],             # next role is one of these
        "from_role": ["sales"],
        "to_step_contains": ["approve"],
        "from_step_contains": ["estimate"],
        "min_hours": 4                      # pause is at least this long
    },
    "suggested_help": ["chase"],            # what an AI could draft; optional
    "why": "plain words"                    # optional
  }
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Sequence, Tuple

from .model import Pause

CLASSES = ("needed", "avoidable")
HELP_KINDS = ("chase", "handoff_brief", "routing")
MATCH_KEYS = {
    "wait_reason_contains", "to_role", "from_role",
    "to_step_contains", "from_step_contains", "min_hours",
}


class RulesError(ValueError):
    pass


def _lower_list(value: Any, where: str) -> List[str]:
    if not isinstance(value, list) or not value or not all(isinstance(v, str) and v.strip() for v in value):
        raise RulesError("%s must be a non empty list of words." % where)
    return [v.strip().lower() for v in value]


def validate_rules(doc: Any) -> List[Dict[str, Any]]:
    if not isinstance(doc, dict) or not isinstance(doc.get("rules"), list):
        raise RulesError('The rules file must look like {"rules": [ ... ]}.')
    clean: List[Dict[str, Any]] = []
    names = set()
    for i, rule in enumerate(doc["rules"], start=1):
        where = "rule %d" % i
        if not isinstance(rule, dict):
            raise RulesError("%s must be an object." % where)
        name = rule.get("name")
        if not isinstance(name, str) or not name.strip():
            raise RulesError("%s needs a name." % where)
        where = "rule '%s'" % name
        if name in names:
            raise RulesError("%s: the name is used twice." % where)
        names.add(name)
        if rule.get("class") not in CLASSES:
            raise RulesError("%s: class must be 'needed' or 'avoidable'." % where)
        extra = set(rule) - {"name", "class", "needs_human", "match", "suggested_help", "why"}
        if extra:
            raise RulesError("%s: unknown key(s): %s." % (where, ", ".join(sorted(extra))))
        match = rule.get("match")
        if not isinstance(match, dict) or not match:
            raise RulesError("%s needs a non empty 'match' (an empty match would hit every pause)." % where)
        bad = set(match) - MATCH_KEYS
        if bad:
            raise RulesError("%s: unknown match key(s): %s." % (where, ", ".join(sorted(bad))))
        norm: Dict[str, Any] = {}
        for key, value in match.items():
            if key == "min_hours":
                if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
                    raise RulesError("%s: min_hours must be a number of hours, zero or more." % where)
                norm[key] = float(value)
            else:
                norm[key] = _lower_list(value, "%s: %s" % (where, key))
        needs_human = rule.get("needs_human", False)
        if not isinstance(needs_human, bool):
            raise RulesError("%s: needs_human must be true or false." % where)
        helps = rule.get("suggested_help", [])
        if not isinstance(helps, list) or any(h not in HELP_KINDS for h in helps):
            raise RulesError("%s: suggested_help items must be from %s." % (where, ", ".join(HELP_KINDS)))
        clean.append({
            "name": name, "class": rule["class"], "needs_human": needs_human,
            "match": norm, "suggested_help": tuple(helps), "why": str(rule.get("why", "")),
        })
    return clean


def load_rules(path: str) -> List[Dict[str, Any]]:
    try:
        with open(path, encoding="utf-8") as handle:
            doc = json.load(handle)
    except OSError as exc:
        raise RulesError("Cannot open rules file %s: %s" % (path, exc.strerror or exc))
    except json.JSONDecodeError as exc:
        raise RulesError("The rules file is not valid JSON (line %d): %s" % (exc.lineno, exc.msg))
    return validate_rules(doc)


def _matches(rule: Dict[str, Any], pause: Pause) -> bool:
    m = rule["match"]
    reason = pause.wait_reason.lower()
    if "wait_reason_contains" in m and not any(w in reason for w in m["wait_reason_contains"]):
        return False
    if "to_role" in m and pause.to_role.lower() not in m["to_role"]:
        return False
    if "from_role" in m and pause.from_role.lower() not in m["from_role"]:
        return False
    if "to_step_contains" in m and not any(w in pause.to_step.lower() for w in m["to_step_contains"]):
        return False
    if "from_step_contains" in m and not any(w in pause.from_step.lower() for w in m["from_step_contains"]):
        return False
    if "min_hours" in m and pause.duration_s < m["min_hours"] * 3600:
        return False
    return True


def classify(pause: Pause, rules: Sequence[Dict[str, Any]]) -> Tuple[str, str, bool, Tuple[str, ...]]:
    """Returns (class, rule name, needs_human, suggested_help)."""
    for rule in rules:
        if _matches(rule, pause):
            return rule["class"], rule["name"], rule["needs_human"], rule["suggested_help"]
    return "unclassified", "", False, ()
