# Set it up with Cursor

Cursor is a code editor with an AI assistant built in. The assistant can read and write files in the folder you open. You never install anything by hand.

## What you need

- Cursor, already working on your computer.
- Python 3.9 or newer. (The assistant can check for you.)
- This folder, downloaded from https://github.com/onittindwani-ai/dead-time-toolkit

## Do this

1. Open this folder in Cursor.
2. Open the AI chat in Agent mode and paste this:

        Set up the Dead Time Toolkit in this folder for my business. Check that python3 is version 3.9 or newer. Run the tests and tell me the result. Run the demo on the made up sample data and tell me where the report is. Then ask me, one question at a time, which job I want to measure first. Never send anything, never ask for a password or a key, and never use real customer names.

3. Approve each terminal command only after you have read it.

## What the files are

- The 12 workflows are project rules in `.cursor/rules/`, one file each, ending in `.mdc`. Each has a short description so the assistant can pick the right one for the job. You can also attach one yourself by typing `@` and its name, for example `@deadtime-05-working-vs-waiting`.
- One more rule, `deadtime-00-safety.mdc`, is always on. It holds the rules that always apply (measure the job not the person, drafts only, never send).

## If something goes wrong

| Problem | What to do |
| --- | --- |
| It says python3 is too old | Install Python 3.9 or newer from python.org, then start again. |
| The rules do not show up | Open a new chat. Rules are read when a chat starts. Check `.cursor/rules` is in the project root. |
| It wants to send something | Say no. This kit never sends. |
| The report looks wrong | Run `python3 -m deadtime check events.csv` and read the problems. |

## Honest note

On 2026-12-02 the author could not open Cursor's own documentation pages (they redirected to another site), so the `.mdc` rule format was checked only against a Cursor forum post and a third party document, not a current Cursor page. See docs/AGENT-FORMATS.md. The author has not run every rule inside Cursor. Try one workflow first and judge it yourself.
