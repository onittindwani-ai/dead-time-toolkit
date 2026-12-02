# Workflow 06: Rank the biggest pauses

Summary: List the handoffs and single pauses where jobs waited longest, so you look at the biggest pauses first.
When to use: waiting is longer than working and you need to know which pause to look at first

## Goal

Produce a ranked list of the 5 biggest handoffs (by total waiting) and the 5 biggest single pauses, each explained in one plain sentence, and pick the 3 to investigate first.

## What you need

- work/results/this-run/summary.json and pauses.csv from workflow 05.

## Steps

1. Read the handoffs list in summary.json. A handoff is the move of a job from one role to the next. Rank by TOTAL waiting, not by the single worst pause, because a pause that happens in every job costs more than one rare disaster.
2. For the top 5 handoffs write one line each: from role, to role, how many pauses, total waiting, typical pause, longest pause, share of all waiting, and how much of it sat on weekends or holidays.
3. Read the 5 biggest single pauses in summary.json. These are the stories to check. Note the job id and the reason given, or that no reason was given.
4. For each, write one plain sentence of what the data CAN say, and one of what it CANNOT say. It can say how long and between whom. It cannot say why. Do not invent why.
5. Count how many pauses carry no reason. If it is most of them, say so: that is a finding in itself, because nobody wrote down why the job waited.
6. Pick the top 3 pauses to look at first. Prefer big total, many jobs, and a handoff between two different roles over a pause inside one role.
7. Ask the owner for the story behind each of the 3. Write the answer next to it in the owner's words, without names.
8. Save as work/pause-ranking.md.

## What you produce

- work/pause-ranking.md with two tables (handoffs and single pauses) and the 3 chosen.

## Checks before you hand it over

- Handoffs are ranked by total waiting.
- Shares add up to no more than 100 percent.
- Every row uses role labels.
- Each row says what the data cannot say.

## A human must still decide

- Which 3 matter most to customers.
- Whether a big pause is fine (a planned wait, a legal wait) or a problem.
- The reason behind each pause. Only people know it.

## Never

- Rank people.
- Explain a pause with a guess.
- Treat the biggest single pause as the biggest problem without checking how often it happens.
