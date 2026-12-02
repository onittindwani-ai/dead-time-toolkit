# Changelog

## 1.0.0 (2026-12-02)

First release.

- 12 workflows, each written once and turned into one file for each of Claude Code (a skill), Codex (a skill) and Cursor (a rule): 36 instruction files.
- `python3 -m deadtime`: report (Markdown and a self contained HTML page), check, email-to-events, compare, split and demo. Standard library only, tested on Python 3.9, 3.11 and 3.14.
- 172 made up jobs in 3 datasets (customer inquiries, invoice approvals, support tickets), made messy on purpose, with a labelling guide and a file of true causes for every pause.
- Docs: start here, track one job by hand, setup for each of the three tools, go live safely, honest limits, privacy and your team, glossary, how the numbers work, data format, what was checked about each tool's file format.
- File formats checked against Claude Code and Codex documentation on 2026-12-02. Cursor's format is confirmed only second hand (see docs/AGENT-FORMATS.md). The instruction files were not run inside the three tools.
