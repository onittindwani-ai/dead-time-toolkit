# Workflow 08: Draft chaser messages for stuck jobs

Summary: Write short, polite reminder drafts for jobs that have gone quiet, for a human to read, edit and send.
When to use: jobs are stuck because nobody sent an update or a reminder

## Goal

Produce work/drafts/chasers.md with one short DRAFT per stuck job. Nothing is sent. A human reads, changes and sends each one.

## What you need

- work/results/this-run/summary.json, the open_jobs list (jobs with missing times, quiet the longest first), or the owner's own list of stuck jobs.
- templates/chaser-draft.md.
- Who each job is waiting on, as a role, and what is missing. If you do not know, ask.

## Steps

1. Read open_jobs from summary.json. Take the 10 jobs that have been quiet the longest. If the owner gave a list, use that instead.
2. For each job, ask the owner two things if the files do not already say: who is it waiting on (a role), and what exactly is needed from them. Do not guess either one.
3. Write one draft per job from the template. Keep each draft under 60 words: one friendly line saying which job, one clear ask, why it matters, and a way to say "this is not mine, try X".
4. Leave the greeting as [NAME] and the date as [DATE] for the human to fill. Do not write real names or addresses.
5. For a job waiting on someone outside the team (a customer, a vendor), mark the draft OUTSIDE and write it extra politely. A human always sends these.
6. Write at most one chaser per job. If the same job already had a chaser, say so and suggest the owner calls instead.
7. Put a banner at the top of work/drafts/chasers.md: DRAFTS, NOT SENT. A person must read each one.
8. Tell the owner how many drafts there are and where the file is. Then stop.

## What you produce

- work/drafts/chasers.md.

## Checks before you hand it over

- Each draft asks for exactly one thing.
- No draft blames, pressures or uses words like "as I said before".
- No name, address, amount or date was invented.
- The banner says DRAFTS, NOT SENT.

## A human must still decide

- Whether to send each chaser at all.
- The exact words, the name and the date.
- Whether a phone call is better than a message.
- Whether an outside party should be reminded now or later.

## Never

- Send, schedule or post anything, or connect to mail or chat.
- Chase the same person about several jobs in one message without the owner asking.
- Write a threat or a deadline the owner did not choose.
