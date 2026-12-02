# Track one job by hand

You do not need any tool for this. A pen and the notes app on your phone are enough. The AI agent can turn your notes into the events file afterwards.

## Before you start (2 minutes)

Tell your team what you are doing. Say: "I am following one job to see where it waits. I am measuring the job, not any of you." More words are in docs/07-PRIVACY-AND-TEAM.md.

## Pick the job

Pick ONE recent or current job of the kind you chose in workflow 01. Not the worst one. A typical one.

## Write down, for each part of the work

| What | Example |
| --- | --- |
| Job id (any short label, no customer name) | JOB-1 |
| Role that did this part (a label, not a name) | sales |
| What the part was, in 2 or 3 words | qualify the request |
| When they started | 2026-03-02 10:15 |
| When they finished | 2026-03-02 10:40 |
| If the job waited before this part, why, in your own words | nobody picked it up |

Also write one line for the very start: when the customer asked, or the request arrived. Start and finish are the same moment for that line.

## Rules for writing times

- Write the year, month, day, hour and minute, like 2026-03-02 10:15. Never 03/02, because nobody can tell if that is March 2 or February 3, and the tool refuses it.
- If you only know roughly, write your best time and add the word "about" in a note. If you do not know at all, leave it empty. An empty time is honest. A made up time is not.
- Use one time zone for the whole job. If you must mix, add the offset, like 2026-03-02 10:15+05:30.

## Put it in a file

Copy templates/timestamp-sheet.csv to work/events.csv and fill it in. (The work folder is yours: git ignores it.) Then:

    python3 -m deadtime check work/events.csv
    python3 -m deadtime report work/events.csv --out-dir work/results/first-job

Open work/results/first-job/report.html. You will see three numbers:

- **Lead time:** how long the customer waited, from the first start to the last finish.
- **Working time:** how long someone was actually working. If two people worked at the same time, that time counts once.
- **Waiting time:** lead time minus working time.

## What to look for

Compare working time with waiting time. If waiting is longer, look at the pauses between team members first. The report lists the biggest ones.

One job is a start. Follow five jobs before you decide anything.
