# Set it up with Claude Code

Claude Code is an AI assistant that runs on your computer and can read and write files in a folder you give it. You never install anything by hand.

## What you need

- Claude Code, already working on your computer.
- Python 3.9 or newer. (Claude Code can check for you.)
- This folder, downloaded from https://github.com/onittindwani-ai/dead-time-toolkit

## Do this

1. Open this folder in Claude Code.
2. Paste this:

        Set up the Dead Time Toolkit in this folder for my business. Check that python3 is version 3.9 or newer. Run the tests and tell me the result. Run the demo on the made up sample data and open the report so I can see it. Then ask me, one question at a time, which job I want to measure first. Never send anything, never ask for a password or a key, and never use real customer names.

3. Answer its questions.

## What the files are

The 12 workflows are in `.claude/skills/`. Claude Code reads that folder when you open the project, so each workflow is available as a skill. You can start one by typing its name with a slash, for example `/deadtime-05-working-vs-waiting`, or by just describing the job.

`CLAUDE.md` in the main folder holds the rules that always apply (measure the job not the person, drafts only, never send).

## Permissions

The skills allow Claude Code to read files and to run `python3 -m deadtime` commands. Everything else, such as writing a file or running another command, still asks you. Say yes only to what you understand.

## If something goes wrong

| Problem | What to do |
| --- | --- |
| It says python3 is too old | Install Python 3.9 or newer from python.org, then start again. |
| The skills do not show up | Close and reopen the folder. Check that the folder `.claude/skills` is in the project root. |
| It wants to send an email or message | Stop. This kit never sends. Say no. |
| The report looks wrong | Run `python3 -m deadtime check events.csv` and read the problems. |

## Honest note

The file format and location were checked against Claude Code's own documentation (see docs/AGENT-FORMATS.md). The author has not run every skill inside Claude Code. Try one workflow first and judge it yourself.
