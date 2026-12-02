import importlib.util
import json
import os
import re
import unittest

from helpers import ROOT
from deadtime import cli


def load_tool(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BUILD = load_tool("build_instructions")
CHECK = load_tool("check_kit")


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as handle:
        return handle.read()


WORKFLOWS = BUILD.list_workflows()
KEYWORDS = {  # what each workflow's instructions must name, so a wrong or empty file cannot pass
    "01": ["job-choice.md", "start", "end", "roles"],
    "02": ["timestamp-sheet.csv", "python3 -m deadtime check", "arrival"],
    "03": ["email-to-events", "roles file", "ASSUMED", "Never"],
    "04": ["convert_export.py", "WORK", "WAIT", "status"],
    "05": ["python3 -m deadtime report", "lead", "working", "waiting"],
    "06": ["pause-ranking.md", "handoffs", "TOTAL waiting"],
    "07": ["approval-decision-guide.md", "NEEDED", "AVOIDABLE", "UNCLASSIFIED", "wait_rules.json"],
    "08": ["DRAFTS, NOT SENT", "chasers.md", "[NAME]"],
    "09": ["handoff-brief.md", "next action", "always include"],
    "10": ["routing-rules.md", "backup", "escalat"],
    "11": ["--since", "--until", "weekly-note.md", "missing times"],
    "12": ["python3 -m deadtime compare", "python3 -m deadtime split", "before-after.md", "Never"],
}
DRAFT_ONLY = {"08", "09", "10"}


class WorkflowTest(unittest.TestCase):
    def test_there_are_exactly_twelve_numbered_workflows(self):
        self.assertEqual([w["number"] for w in WORKFLOWS], ["%02d" % i for i in range(1, 13)])

    def test_each_workflow_has_every_section_filled(self):
        for wf in WORKFLOWS:
            for section in BUILD.SECTIONS:
                self.assertTrue(wf["sections"][section].strip(), "%s: %s" % (wf["slug"], section))
            self.assertGreaterEqual(len(re.findall(r"^\d+\. ", wf["sections"]["Steps"], re.M)), 5, wf["slug"])

    def test_each_workflow_ends_at_a_human_decision_and_says_what_never_to_do(self):
        for wf in WORKFLOWS:
            self.assertGreaterEqual(len(wf["sections"]["A human must still decide"].splitlines()), 2, wf["slug"])
            self.assertGreaterEqual(len(re.findall(r"^- ", wf["sections"]["Never"], re.M)), 2, wf["slug"])

    def test_drafting_workflows_forbid_sending_in_their_never_list(self):
        for wf in WORKFLOWS:
            if wf["number"] in DRAFT_ONLY:
                self.assertRegex(wf["sections"]["Never"], r"(?m)^- Send", wf["slug"])


class InstructionFilesTest(unittest.TestCase):
    def test_36_files_exist_and_equal_the_generator(self):
        files = BUILD.generate_all()
        self.assertEqual(len(files), 36)
        for rel, text in files.items():
            self.assertEqual(read(rel), text, rel)

    def test_no_stray_instruction_files_exist(self):
        found = {f for f in CHECK.kit_files() if f.startswith((".claude/skills/", ".agents/skills/", ".cursor/rules/"))}
        self.assertEqual(found, set(BUILD.generate_all()) | {".cursor/rules/deadtime-00-safety.mdc"})

    def test_skill_frontmatter_is_valid_for_claude_code_and_codex(self):
        for wf in WORKFLOWS:
            name = BUILD.instruction_name(wf)
            self.assertRegex(name, r"^[a-z0-9]+(-[a-z0-9]+)*$")
            self.assertLessEqual(len(name), 64)
            for tool, rel in BUILD.paths_for(wf).items():
                if tool == "cursor":
                    continue
                text = read(rel)
                self.assertTrue(text.startswith("---\n"), rel)
                head = text.split("\n---\n", 1)[0]
                self.assertIn("name: %s\n" % name, head + "\n")
                self.assertEqual(os.path.basename(os.path.dirname(rel)), name)
                desc = re.search(r"^description: (.+)$", head, re.M).group(1)
                self.assertTrue(40 < len(desc) <= 500, rel)
                self.assertNotRegex(desc, r": | #|^[\"'&*!|>%@`]", rel)
                if tool == "claude":
                    self.assertIn("allowed-tools: Read Grep Glob Bash(python3 -m deadtime *)", head)
                else:
                    self.assertNotIn("allowed-tools", head)

    def test_cursor_rules_are_mdc_files_that_the_agent_requests_by_description(self):
        for wf in WORKFLOWS:
            rel = BUILD.paths_for(wf)["cursor"]
            self.assertTrue(rel.endswith(".mdc"))
            text = read(rel)
            head = text.split("\n---\n", 1)[0]
            self.assertTrue(text.startswith("---\ndescription: "))
            self.assertIn("alwaysApply: false", head)
            self.assertNotIn("globs", head)

    def test_the_always_on_cursor_rule_has_valid_frontmatter_too(self):
        text = read(".cursor/rules/deadtime-00-safety.mdc")
        head = text.split("\n---\n", 1)[0]
        desc = re.search(r"^description: (.+)$", head, re.M).group(1)
        self.assertNotRegex(desc, r": | #")
        self.assertTrue(40 < len(desc) <= 500)

    def test_the_always_on_cursor_rule_is_always_on(self):
        text = read(".cursor/rules/deadtime-00-safety.mdc")
        self.assertIn("alwaysApply: true", text)
        self.assertIn("Never send", text)

    def test_every_file_names_the_right_input_steps_and_human_stop(self):
        for wf in WORKFLOWS:
            for tool, rel in BUILD.paths_for(wf).items():
                text = read(rel)
                for needle in KEYWORDS[wf["number"]]:
                    self.assertIn(needle.lower(), text.lower(), "%s should mention %s" % (rel, needle))
                for part in ("## Rules that always apply", "## What you need", "## Steps", "## A human must still decide",
                             "## Never", "Never send, post, email, message, schedule"):
                    self.assertIn(part, text, rel)
                self.assertLess(text.index("## Steps"), text.index("## A human must still decide"), rel)

    def test_the_three_tools_get_their_own_way_to_start_it(self):
        wf = WORKFLOWS[4]
        name = BUILD.instruction_name(wf)
        paths = BUILD.paths_for(wf)
        self.assertIn("/%s" % name, read(paths["claude"]))
        self.assertIn("$%s" % name, read(paths["codex"]))
        self.assertIn("@%s" % name, read(paths["cursor"]))

    def test_every_file_mentioned_by_a_workflow_exists(self):
        for wf in WORKFLOWS:
            text = "\n".join(wf["sections"].values())
            for rel in re.findall(r"\b((?:templates|docs|config)/[A-Za-z0-9_./-]+?\.(?:md|csv|json|txt))\b", text):
                self.assertTrue(os.path.exists(os.path.join(ROOT, rel)), "%s mentions missing %s" % (wf["slug"], rel))

    def test_every_command_and_option_a_workflow_uses_exists_in_the_tool(self):
        parser = cli.make_parser()
        subs = parser._subparsers._group_actions[0].choices
        for wf in WORKFLOWS:
            text = "\n".join(wf["sections"].values())
            for match in re.finditer(r"python3 -m deadtime ([a-z\-]+)([^\n]*)", text):
                command = match.group(1)
                self.assertIn(command, subs, "%s uses unknown command %s" % (wf["slug"], command))
                known = {o for a in subs[command]._actions for o in a.option_strings}
                for flag in re.findall(r"(--[a-z\-]+)", match.group(2)):
                    self.assertIn(flag, known, "%s: %s has no option %s" % (wf["slug"], command, flag))


class CountsAndHygieneTest(unittest.TestCase):
    def test_readme_counts_equal_the_real_counts(self):
        c = CHECK.counts()
        readme = read("README.md")
        self.assertIn("**%d workflows**" % c["workflows"], readme)
        self.assertIn("**%d instruction files**" % c["instruction_files"], readme)
        self.assertIn("%d for Claude Code, %d for Codex and %d for Cursor" % (c["claude_code_files"], c["codex_files"], c["cursor_files"]), readme)
        self.assertIn("**%d made up jobs** in %d datasets" % (c["jobs"], c["datasets"]), readme)
        self.assertIn("**%d tests**" % c["tests"], readme)
        marker = re.search(r"<!-- counts: ([^>]+) -->", readme).group(1)
        self.assertEqual(marker.strip(), "workflows=%d instruction_files=%d jobs=%d datasets=%d tests=%d" % (
            c["workflows"], c["instruction_files"], c["jobs"], c["datasets"], c["tests"]))

    def test_other_docs_do_not_state_counts_that_differ(self):
        c = CHECK.counts()
        for rel in CHECK.kit_files():
            if not rel.endswith(".md") or rel.startswith("workflows/"):
                continue
            for number, noun in re.findall(r"\b(\d+) (workflows|instruction files|made up jobs)\b", read(rel)):
                expected = {"workflows": c["workflows"], "instruction files": c["instruction_files"], "made up jobs": c["jobs"]}[noun]
                self.assertEqual(int(number), expected, "%s says %s %s" % (rel, number, noun))

    def test_no_dashes_emails_private_links_secrets_or_company_names_anywhere(self):
        self.assertEqual(CHECK.hygiene_findings(), [])

    def test_nothing_in_the_tool_can_reach_a_network_or_mail_server(self):
        self.assertEqual(CHECK.network_imports(), [])

    def test_the_only_github_link_is_the_repo_home_page(self):
        for rel in CHECK.kit_files():
            if rel.lower().endswith(".png"):
                continue   # binary screenshots hold no text links
            for url in re.findall(r"https?://github\.com[^\s)\"'<>`]*", read(rel)):
                self.assertEqual(url.rstrip(".,;:"), "https://github.com/onittindwani-ai/dead-time-toolkit", rel)

    def test_the_owners_files_have_one_home_that_git_ignores_and_the_scans_skip(self):
        ignore = read(".gitignore")
        self.assertIn("work/*", ignore)
        self.assertIn("!work/README.md", ignore)
        self.assertTrue(os.path.exists(os.path.join(ROOT, "work", "README.md")))
        for rel in ("CLAUDE.md", "AGENTS.md", ".cursor/rules/deadtime-00-safety.mdc"):
            self.assertIn("work/", read(rel), rel)
        for rel in BUILD.generate_all():
            self.assertIn("Put every file you make for the owner in the work/ folder", read(rel), rel)

    def test_real_looking_files_in_work_do_not_turn_the_scans_red(self):
        folder = os.path.join(ROOT, "work")
        existed = os.path.isdir(folder)
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, "zz-test-owner-notes.md")
        try:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("Real looking: " + "boss@" + "gmail" + ".com" + " and a long dash \u2014 and /Us" + "ers/someone/x\n")   # built in pieces so this test file stays clean
            self.assertEqual(CHECK.hygiene_findings(), [])
            self.assertNotIn(os.path.join("work", "zz-test-owner-notes.md"), CHECK.kit_files())
        finally:
            os.remove(path)
            if not existed:
                os.rmdir(folder)

    def test_license_ci_and_ignore_files(self):
        self.assertIn("MIT License", read("LICENSE"))
        self.assertIn("Copyright (c) 2026 Onit Tindwani", read("LICENSE"))
        ci = read(".github/workflows/test.yml")
        self.assertIn('python-version: "3.12"', ci)
        self.assertIn("python3 -m unittest discover -s tests", ci)
        ignore = read(".gitignore")
        for entry in ("results/", "__pycache__/", ".env", "drafts/", "reports/"):
            self.assertIn(entry, ignore)

    def test_the_docs_exist_and_the_readme_lists_each_one(self):
        readme = read("README.md")
        for rel in ("00-START-HERE.md", "01-TRACK-ONE-JOB-BY-HAND.md", "02-SETUP-WITH-CLAUDE-CODE.md", "03-SETUP-WITH-CODEX.md",
                    "04-SETUP-WITH-CURSOR.md", "05-GO-LIVE-SAFELY.md", "06-HONEST-LIMITS.md", "07-PRIVACY-AND-TEAM.md",
                    "AGENT-FORMATS.md", "GLOSSARY.md", "HOW-THE-NUMBERS-WORK.md", "DATA-FORMAT.md", "DESIGN-NOTES.md"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, "docs", rel)), rel)
            self.assertIn("docs/" + rel, readme, rel)
        for shot in ("report-desktop-1440x900.png", "report-phone-390x844.png"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, "docs", "screenshots", shot)), shot)
            self.assertIn("docs/screenshots/" + shot, readme, shot)

    def test_honest_limits_say_what_was_not_checked(self):
        text = read("docs/06-HONEST-LIMITS.md")
        for needle in ("NOT checked", "not made or endorsed", "do NOT prove that AI saved", "ASSUMED", "Unclassified is a feature"):
            self.assertIn(needle, text)
        formats = read("docs/AGENT-FORMATS.md")
        self.assertIn("Cursor: NOT fully checked", formats)

    def test_the_decision_guide_and_privacy_docs_carry_the_key_promises(self):
        self.assertIn("Measure the JOB, never the person", read("docs/07-PRIVACY-AND-TEAM.md"))
        self.assertIn("Tell the team first", read("docs/07-PRIVACY-AND-TEAM.md"))
        self.assertIn("Do not automate every pause", read("docs/05-GO-LIVE-SAFELY.md"))
        self.assertIn("Never automate these", read("docs/05-GO-LIVE-SAFELY.md"))


if __name__ == "__main__":
    unittest.main()
