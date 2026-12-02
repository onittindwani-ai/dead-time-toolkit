# Set it up with Codex

Codex is OpenAI's AI coding assistant. It can read and write files in a folder you give it. You never install anything by hand.

## What you need

- Codex, already working on your computer (the command line app or the editor extension).
- Python 3.9 or newer. (Codex can check for you.)
- This folder, downloaded from https://github.com/onittindwani-ai/dead-time-toolkit

## Do this

1. Open a terminal in this folder and start Codex there.
2. Paste this:

        Set up the Dead Time Toolkit in this folder for my business. Check that python3 is version 3.9 or newer. Run the tests and tell me the result. Run the demo on the made up sample data and tell me where the report is. Then ask me, one question at a time, which job I want to measure first. Never send anything, never ask for a password or a key, and never use real customer names.

3. Answer its questions.

## What the files are

- `AGENTS.md` in the main folder holds the rules that always apply. Codex reads it automatically when it starts in this folder.
- The 12 workflows are in `.agents/skills/`, one folder each with a `SKILL.md` file. Codex lists them when you type `/skills` or `$`. You can start one by typing `$` and its name, for example `$deadtime-05-working-vs-waiting`, or by just describing the job.

## If something goes wrong

| Problem | What to do |
| --- | --- |
| It says python3 is too old | Install Python 3.9 or newer from python.org, then start again. |
| The skills do not show up | Restart Codex in this folder. Check that `.agents/skills` is in the project root. |
| It wants to use the network or send something | Say no. This kit never needs the network. |
| The report looks wrong | Run `python3 -m deadtime check events.csv` and read the problems. |

## Honest note

The file format and location were checked against OpenAI's documentation for Codex skills and AGENTS.md (see docs/AGENT-FORMATS.md). The author has not run every skill inside Codex. Try one workflow first and judge it yourself.
