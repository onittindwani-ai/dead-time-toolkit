# Dead Time Toolkit

**Find where your customers wait, and let AI help with the waiting nobody needed.**

AI can make your team faster while your customers still wait. Customers wait from the moment they ask until they get the result, including every pause as the work moves from one team member to the next. This kit helps you track one job, compare the working time with the waiting time, look at the pauses between team members first, and decide which pauses AI can help with and which ones need a human.

<!-- counts: workflows=12 instruction_files=36 jobs=172 datasets=3 tests=172 -->
What is inside: **12 workflows**, **36 instruction files** (12 for Claude Code, 12 for Codex and 12 for Cursor), a small tool that makes a report you open in your browser, **172 made up jobs** in 3 datasets to practise on, and **172 tests**.

![The report on a computer](docs/screenshots/report-desktop-1440x900.png)

The report is one page you open in your browser. It is shown here on made up sample data. On a phone it looks like this:

![The report on a phone](docs/screenshots/report-phone-390x844.png)

## Start here: paste this into your AI assistant

Open this folder in Claude Code, Codex or Cursor (or give it the link https://github.com/onittindwani-ai/dead-time-toolkit), then paste:

```text
Set up the Dead Time Toolkit for my business. Check that python3 is version 3.9 or newer. Run the tests and tell me the result. Run the demo on the made up sample data and tell me where the report is. Then ask me, one question at a time, which job I want to measure first. Never send anything, never ask for a password or a key, and never use real customer names.
```

You never install anything by hand. The tool uses only Python's built in parts.

Prefer to look first? Run `python3 -m deadtime demo` in this folder and open `results/demo/inquiries/report.html`.

## The 12 workflows

Each one is a playbook an AI agent follows with you: the goal, what it needs, exact steps, what it produces, checks, and the point where a human must decide.

| # | Workflow | What you get |
| --- | --- | --- |
| 01 | Pick the one job to track | One kind of job, where it starts and ends |
| 02 | Track one job by hand | A clean events file from your own notes |
| 03 | Rebuild a timeline from an email thread export | An events file from emails, with roles instead of addresses |
| 04 | Rebuild it from a spreadsheet, CRM or ticket export | An events file, with a human sorting each status as work or wait |
| 05 | Compare working time with waiting time | The first honest picture of where the time goes |
| 06 | Rank the biggest pauses | The pauses to look at first |
| 07 | Sort pauses into needed or avoidable | Which approvals need a human, and which pauses AI can help with |
| 08 | Draft chaser messages for stuck jobs | Drafts for a person to send |
| 09 | Write the handoff brief for the next team member | A one page brief |
| 10 | Draft routing and escalation rules | Who gets the work next, who covers, when to remind |
| 11 | The weekly dead time report | A one page note each week |
| 12 | Compare before and after a change | What changed, and every reason to doubt it |

The same 12 are written for each tool, in the format that tool reads:

| Tool | Where | Format |
| --- | --- | --- |
| Claude Code | `.claude/skills/deadtime-NN-name/SKILL.md` | a skill |
| Codex | `.agents/skills/deadtime-NN-name/SKILL.md` | a skill |
| Cursor | `.cursor/rules/deadtime-NN-name.mdc` | a project rule |

The three files for a workflow carry the same playbook on purpose. Only the wrapper and the "how to start it" note differ. They are made from one source, `workflows/NN-name/WORKFLOW.md`, by `tools/build_instructions.py`.

## What is in the folder

| Path | What it is |
| --- | --- |
| `docs/` | Start here, setup for each tool, go live safely, honest limits, privacy and your team, glossary, how the numbers work, design notes |
| `work/` | YOUR files (events, drafts, notes). Git ignores everything in it |
| `workflows/` | The 12 playbooks, written once |
| `deadtime/` | The tool: `python3 -m deadtime` with report, check, email-to-events, compare, split and demo |
| `data/` | 172 made up jobs (customer inquiries, invoice approvals, support tickets), a labelling guide and the true cause of every pause |
| `templates/` | Job choice, timestamp sheet, chaser draft, handoff brief, routing rules, weekly note, before and after, approval decision guide |
| `config/` | The rules file that sorts pauses, and a holidays file |
| `tests/` | Tests, with answers worked out by hand |
| `examples/` | Commands to copy and paste |

Docs: docs/00-START-HERE.md, docs/01-TRACK-ONE-JOB-BY-HAND.md, docs/02-SETUP-WITH-CLAUDE-CODE.md, docs/03-SETUP-WITH-CODEX.md, docs/04-SETUP-WITH-CURSOR.md, docs/05-GO-LIVE-SAFELY.md, docs/06-HONEST-LIMITS.md, docs/07-PRIVACY-AND-TEAM.md, docs/AGENT-FORMATS.md, docs/GLOSSARY.md, docs/HOW-THE-NUMBERS-WORK.md, docs/DATA-FORMAT.md, docs/DESIGN-NOTES.md.

## Three promises

1. **It measures the job, never the person.** Roles, not names. Tell your team first (docs/07-PRIVACY-AND-TEAM.md).
2. **It sends nothing.** No email, no message, no request. It writes drafts and files on your own device.
3. **It does not claim AI saved you time.** It shows where the time goes. Workflow 12 tells you every reason to doubt a before and after.

## Honest limits

- This is an independent kit, not made or endorsed by Anthropic, OpenAI, Cursor or any other AI company.
- The file formats of the instruction files were checked against the tools' documentation on 2026-12-02. Cursor's own pages could not be opened that day, so its format is confirmed only second hand. The instruction files were NOT run inside Claude Code, Codex or Cursor by the author. Try one workflow first.
- The sample jobs are made up. Your real jobs will be messier. Test your own.
- The sorting of pauses is simple word matching. Anything it does not recognise stays unclassified, and a human decides.
- Working time taken from email is assumed, not measured.
- Read docs/06-HONEST-LIMITS.md before you rely on a number.

## Run the tests

    python3 -m unittest discover -s tests

Needs Python 3.9 or newer. Nothing to install.

MIT licence. Copyright (c) 2026 Onit Tindwani. Source: https://github.com/onittindwani-ai/dead-time-toolkit
