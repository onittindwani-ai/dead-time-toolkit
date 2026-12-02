# Start here (5 minutes)

## The one idea

AI can make your team faster while your customers still wait. That happens because a customer waits for the WHOLE time, from the moment they ask until they get the result. That includes every pause as the work moves from one team member to the next.

So the question is not "how fast is each person?" It is "where does the job sit and wait?"

## What you do

1. **Pick one job.** One kind of job, one real example. (Workflow 01.)
2. **Write down the times.** When each team member started and finished their part. (Workflow 02, 03 or 04.)
3. **Compare working time with waiting time.** If waiting is longer, look at the pauses between team members first. (Workflows 05 and 06.)
4. **Sort the pauses.** Some waits are needed: an approval, a legal check, a reply from the customer. Some are avoidable: nobody picked it up, details were missing, nobody sent an update. (Workflow 07.)
5. **Let AI help with the avoidable ones, as drafts.** It can draft a reminder, write the handoff note for the next person, and suggest who should get the job next. A person reads and sends. (Workflows 08, 09, 10.)
6. **Do not automate every pause.** Some approvals need a human. Decide smartly. (docs/05-GO-LIVE-SAFELY.md)
7. **Look again every week, and after a change.** (Workflows 11 and 12.)

## What is in the box

- 12 workflows. Each one is a playbook that an AI agent follows with you.
- 36 instruction files: each workflow written for Claude Code, for Codex and for Cursor, in the format each one reads.
- A small tool, `python3 -m deadtime`, that turns your times into a report you can open in a browser.
- Made up sample data (three datasets) so you can try everything before you use your own.

## The 2 minute try

Open this folder in your AI coding assistant and paste the prompt from the README. It will check your setup, run the tests, run the demo on the made up data and open the report.

Or run it yourself in a terminal, in this folder:

    python3 -m deadtime demo
    open results/demo/inquiries/report.html

(`open` is for a Mac. On Windows use `start`, on Linux `xdg-open`.)

## Three promises

- It measures the JOB, never the person. Read docs/07-PRIVACY-AND-TEAM.md and tell your team first.
- It sends nothing, anywhere. Everything it writes is a draft or a file on your device.
- It does not claim that AI saved you time. It shows where the time goes. Read docs/06-HONEST-LIMITS.md.
