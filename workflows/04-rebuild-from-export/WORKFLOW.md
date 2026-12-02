# Workflow 04: Rebuild a job timeline from a spreadsheet, CRM or ticket export

Summary: Convert a CSV export from a sheet, a CRM or a ticket tool into the events file, with a human checking what each status really means.
When to use: the times already exist in a tool or a spreadsheet and you can export them as a CSV

## Goal

Produce work/events.csv from an export, using roles (a team or queue, never a person), and a reviewed conversion that a human agreed with before it ran.

## What you need

- A CSV export saved on this device. Best: a copy where names, emails and phone numbers are already removed.
- docs/DATA-FORMAT.md (the events columns).
- The team's time zone offset.

## Steps

1. Look at the header and the first five rows only. If you see names, emails or phone numbers, tell the owner and ask for a cleaned copy before going on.
2. Find the shape of the export. Two common shapes: (a) one row per step with a start and a finish, (b) a status history, where each row says "status changed to X at time T".
3. For shape (b), a step runs from one status change to the next. List every status and ask the owner to sort each one: WORK (someone is actively working) or WAIT (the job is parked, on hold, waiting on the customer, in a queue). WAIT statuses become gaps with a reason, not working rows. This sorting is the most important decision in this workflow, so do not guess it.
4. Map the columns: job id, role (from the team, group or queue column, NOT the person column), step (the status or stage), started, finished, wait_reason (the WAIT status that came just before).
5. Write a small one off conversion script in the work/ folder (standard library only: csv and datetime). Show it to the owner and explain what it does in plain words. Run it only after the owner agrees. Do not add it to the kit.
6. Make the arrival row for each job (the creation time, zero length).
7. Save work/events.csv, then run python3 -m deadtime check work/events.csv --tz-offset +00:00 and fix problems with the owner.
8. Ask the owner to open 3 jobs in the original tool and compare their times with the rows. Then run the report (workflow 05).

## What you produce

- work/events.csv.
- work/convert_export.py, with a note of the status sorting the owner approved.
- The list of problems found by the checker.

## Checks before you hand it over

- No person column was used as a role.
- Every status is sorted as WORK or WAIT, and the owner agreed.
- 3 jobs match the original tool.
- The time zone of the export is written down.
- Open jobs have a blank finish, not an invented one.

## A human must still decide

- What each status means.
- Which column is the team or queue.
- Whether the export covers all jobs or only a lucky sample.

## Never

- Use names or emails as roles.
- Run the conversion before the owner has read it.
- Fill a missing time to make the job look complete.
