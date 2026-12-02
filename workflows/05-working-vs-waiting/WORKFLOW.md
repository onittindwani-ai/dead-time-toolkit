# Workflow 05: Compare working time with waiting time

Summary: Run the report on an events file and explain, in plain words, how much of the customer's wait was someone working and how much was waiting.
When to use: you have an events file and want the first honest picture of where the time goes

## Goal

Say, for the jobs measured, the typical lead time, working time and waiting time, whether waiting is longer than working, and which jobs were left out because their times were broken. Write the answer into work/findings.md.

## What you need

- work/events.csv (from workflow 02, 03 or 04), already passing python3 -m deadtime check.
- Optional: config/wait_rules.json (to sort pauses) and config/holidays.txt (days the team does not work).
- The team's time zone offset.

## Steps

1. Run: python3 -m deadtime report work/events.csv --tz-offset +00:00 --out-dir work/results/this-run --title "Dead time report" . Add --holidays config/holidays.txt if the holidays file has the team's real dates.
2. Open work/results/this-run/summary.json and report.md. Read the short version first.
3. Explain three numbers in plain words: lead time (the customer's whole wait, from the first start to the last finish), working time (someone actually working, overlaps counted once), waiting time (lead minus working).
4. Say clearly: waiting is longer than working in X of Y jobs. If waiting is longer, say the next step is to look at the pauses between team members first (workflow 06). If working is longer, say to look inside the steps first.
5. Say how many jobs were left out and why (see issues.csv: missing finish, missing start, finish before start, duplicates removed).
6. Check the maths on two jobs by hand from jobs.csv: lead_s should equal working_s plus waiting_s.
7. Mention how much waiting sits on weekends and holidays. This is time nobody was at work, not slowness.
8. Write work/findings.md with only these parts: the three numbers, the verdict, the left out jobs, the weekend share, and what the numbers cannot say.

## What you produce

- work/results/this-run/report.html, report.md, summary.json, pauses.csv, jobs.csv, issues.csv.
- work/findings.md in plain words.

## Checks before you hand it over

- Lead equals working plus waiting for two jobs checked by hand.
- The count of left out jobs and the reason are stated.
- No sentence says AI saved anything, or that a person is slow.
- Numbers in work/findings.md match summary.json.

## A human must still decide

- Whether the jobs measured are typical enough to act on.
- Whether the left out jobs hide the slowest cases (often they do).
- What to do next.

## Never

- Round a number to make a story.
- Call weekend time slowness.
- Say the report proves anything about AI.
