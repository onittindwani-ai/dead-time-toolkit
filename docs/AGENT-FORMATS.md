# What was checked about each tool's file format

Checked on 2026-12-02. Tools change fast. If a tool does not find the files, read its current documentation first. The generator that makes all 36 files is tools/build_instructions.py, so a format change is a change in one place.

## Claude Code: checked

- Page read: https://code.claude.com/docs/en/skills
- A project skill is a folder `.claude/skills/<skill-name>/` with a required file `SKILL.md`. The file starts with YAML between `---` lines, then the instructions.
- Fields used here: `name`, `description`, `allowed-tools` (space separated, for example `Bash(python3 -m deadtime *)`). The page says the description is what Claude uses to decide when to load the skill.
- A skill can be started by typing its name after a slash. The older `.claude/commands/*.md` files also still work, but skills are preferred.
- What was not read: the last part of that page (the tool reported about 12,000 of 112,000 characters unread). Nothing used here depends on it as far as the author knows.
- Not done: running the 12 skills inside Claude Code.

## Codex: checked

- Pages read: https://developers.openai.com/codex/skills (it redirected to https://learn.chatgpt.com/docs/build-skills, titled "Build skills", covering ChatGPT and Codex) and https://developers.openai.com/codex/guides/agents-md (it redirected to https://learn.chatgpt.com/docs/agent-configuration/agents-md).
- Repository skills live in `.agents/skills` (the folder you run in, and its parents up to the repository root). Each skill is a folder with a required `SKILL.md` that has `name` and `description` in its frontmatter.
- A skill is started with `$` (or `/skills`), or Codex can pick it from its description.
- `AGENTS.md` is read automatically: one file per folder, from the repository root down to where you run Codex, up to a size limit (32 KiB by default).
- Not done: running the 12 skills inside Codex.

## Cursor: NOT fully checked

- Cursor's own documentation pages (cursor.com/docs and docs.cursor.com) redirected, on 2026-12-02, to a different company's documentation site, so a current Cursor page could not be read.
- What was seen instead:
  - A Cursor community forum post of March 2025 (https://forum.cursor.com/t/my-take-on-cursor-rules/67535) says rules in `.cursor/rules/` that end in `.mdc` are read when a new chat starts, that the frontmatter fields are `description`, `globs` and `alwaysApply`, and that a rule with no description, no globs and `alwaysApply: false` is used only when you attach it by name.
  - A third party documentation page that reads `.cursor/rules` for compatibility says project rules must use the `.mdc` extension, may sit in subfolders, and use the same three fields.
- So the files here are `.cursor/rules/deadtime-NN-name.mdc` with `description` and `alwaysApply: false` (no globs), plus one always on rule. This is the most likely correct format, but it is second hand. Open Cursor's settings, find "Rules" and check that the rules appear.
- Not built: `.cursor/commands`. Nothing was found that confirmed it.
- Not done: running the 12 rules inside Cursor.

## What "36 instruction files" means

12 workflows, each written once (workflows/NN-name/WORKFLOW.md) and turned by tools/build_instructions.py into 3 files: one for Claude Code, one for Codex, one for Cursor. The playbook is the same in all three on purpose, so a workflow that works in one tool reads the same in another. What differs is the wrapper (the frontmatter and the short "how to start" note). The Claude Code and Codex files are almost identical, because both tools read the same kind of skill file.

Besides those, three shared files hold the always on rules: `CLAUDE.md` (Claude Code), `AGENTS.md` (Codex) and `.cursor/rules/deadtime-00-safety.mdc` (Cursor). They are not counted in the 36.

## If a tool changes its format

1. Change the wrapper in tools/build_instructions.py (the `frontmatter` function and the output paths).
2. Run `python3 tools/build_instructions.py`.
3. Run the tests. They compare every shipped file with the generator.
