# Workflow 09: Write the handoff brief for the next team member

Summary: Draft a one page brief that gives the next person everything they need, so they do not have to ask and the job does not stall.
When to use: a handoff has pauses caused by missing details, or you want every handoff to arrive complete

## Goal

Produce a one page brief for a job moving from one role to the next, and a short "always include" checklist for that handoff, learned from the reasons recorded in the pauses.

## What you need

- The job's rows from work/events.csv (or what the owner tells you about the job).
- work/results/this-run/pauses.csv, to see which reasons were given before this handoff.
- templates/handoff-brief.md.
- What the first person has done and has not done, in their own words.

## Steps

1. Pick one handoff from work/pause-ranking.md (for example estimator to manager). Say it in role labels.
2. Open pauses.csv and read the wait_reason text of every pause for that handoff. List the things that were missing or had to be asked for again, grouped in plain words. These become the always include checklist.
3. Ask the sender (the first role) for the facts about this one job. Fill the brief in this order: the one line next action for the receiver first, then what the job is, what has been done, what is still open, what the receiver needs from other people, where the material lives (describe the place, do not paste private paths), the date it is needed by (blank for a human to fill), and what to watch out for.
4. Keep it to one page, under 200 words. Put the next action first, because that is what the receiver reads first.
5. Add the always include checklist at the bottom with a tick box for each item.
6. Mark the brief DRAFT. The sender reads and edits it. The AI does not pass it on.
7. Save as work/drafts/handoff-JOBID.md using the job id only, no names.

## What you produce

- work/drafts/handoff-JOBID.md.
- A checklist for that handoff, ready to reuse.

## Checks before you hand it over

- The next action is the first line.
- Under 200 words.
- Nothing is invented: unknown items say "to be confirmed by the sender".
- No names or private paths.

## A human must still decide

- Whether the facts are true and complete.
- The deadline.
- Whether the receiver gets this brief or a call first.

## Never

- Send or pass the job on.
- Fill gaps with a guess.
- Put customer personal data in the brief.
