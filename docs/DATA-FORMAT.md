# The events file

One row means: one role did one part of one job. It is a plain CSV file you can make in any spreadsheet and "save as CSV".

## Columns

| Column | Required | What goes in it |
| --- | --- | --- |
| job_id | yes | Any short label for the job, such as INQ-1001. No customer names. |
| role | yes | The role that did this part: sales, manager, customer. A label, never a person's name. Spaces, capitals and slashes are tidied (Sales Desk becomes sales_desk). |
| step | yes | What the part was, in 2 or 3 words. |
| started | yes | When the part started. |
| finished | yes | When the part finished. For an arrival, the same as started. |
| wait_reason | no | Why the job waited BEFORE this part started, in your own words. Leave empty if you do not know. |
| note | no | Anything else, such as "about" for a rough time. |

Other names are understood for the same columns (for example start, end, ticket, stage), and commas, semicolons or tabs can separate the columns.

## Time formats that work

    2026-03-02 09:05
    2026-03-02T09:05:30
    2026-03-02T09:05:30Z
    2026-03-02T09:05:30+05:30
    2026-03-02            (read as midnight)

A time without an offset is read in your team's time zone, which you give with `--tz-offset +05:30`. A time with an offset or Z is read as exactly that instant. Dates written with slashes are refused, because day and month cannot be told apart.

## An empty time

Leave it empty. The tool will list the row as a problem, leave that step out and mark the job incomplete. Never fill a time you do not know.

## The arrival row

Add one row at the start of each job: role is whoever received the request (or customer), step is received, and started and finished are the same moment. It adds no working time, but it starts the clock when the customer asked.

## Problems the tool finds

| Problem | Meaning |
| --- | --- |
| missing_job_id | The row has no job id. Skipped. |
| missing_role | No role. Used "unknown". |
| missing_start, missing_finish | A time is empty. Step left out, job incomplete. |
| unparseable_start, unparseable_finish | A time cannot be read. Step left out, job incomplete. |
| finish_before_start | The finish is earlier than the start. Step left out, job incomplete. |
| duplicate_row | An exact copy of an earlier row. Removed. |

Run `python3 -m deadtime check events.csv` to see them with their row numbers.
