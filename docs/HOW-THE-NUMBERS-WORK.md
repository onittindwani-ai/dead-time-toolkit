# How the numbers work

Every number in the report comes from one rule set. Here it is in plain words, with a small example you can check with a pencil.

## The four numbers

- **Lead time:** from the first start to the last finish of the job. This is what the customer lives through.
- **Working time:** the time when at least one person was working on the job. If two people worked at the same time, that time counts ONCE, so it is never double counted.
- **Waiting time:** lead time minus working time. It is the sum of the gaps between pieces of work.
- **Pause:** one gap. A pause belongs to a handoff: from the role whose work ended last, to the role whose work starts next.

## A worked example

A job on a Monday:

| Role | Part | Start | Finish |
| --- | --- | --- | --- |
| sales | one | 09:00 | 09:30 |
| estimator | two | 10:00 | 10:20 |
| manager | three | 11:00 | 11:10 |

- Lead time: 09:00 to 11:10 = 2 hours 10 minutes.
- Working time: 30 + 20 + 10 = 1 hour.
- Waiting time: 2h10m minus 1h = 1 hour 10 minutes.
- Pauses: sales to estimator 30 minutes, estimator to manager 40 minutes. Together 1 hour 10 minutes, which equals the waiting time.

The tests in tests/test_metrics.py check this example and many others against answers worked out by hand.

## Special cases

| Case | What the tool does |
| --- | --- |
| Two steps overlap or run in parallel | The overlap is counted once as working time. The report counts how many jobs had overlap. |
| One step sits inside another | It adds nothing to working time. |
| A step starts exactly when another ends | No pause. |
| The arrival of the request, with the same start and finish | Adds no working time, but starts the clock, so the wait before anyone touched the job is counted. |
| A step is repeated (sent back and redone) | Counted as another piece of work. The report counts how many jobs had a repeat. |
| A finish time is missing | That step is left out and the job is marked incomplete. Nothing is guessed. |
| A finish is before its start (often a time zone mix up) | That step is left out and the job is marked incomplete. |
| An exact copy of an earlier row | Removed, and counted in the data quality section. |
| A weekend or a listed holiday falls inside a pause | The pause keeps its full length. The report ALSO says how much of the waiting sat on weekends and holidays, so you do not call that slowness. |
| The same instant written in two time zones | Both are read as the same instant. |

## A handoff from a role to itself

You may see a handoff like "intake to intake". It means the job waited before the same role picked it up, for example in a shared inbox after it arrived. It is a real pause, and often an avoidable one.

## What "complete" means

A job is complete when every one of its rows has a usable start and finish. Only complete jobs go into the averages, unless you add `--include-incomplete`. Incomplete jobs are listed with how long they have been quiet. This matters: the jobs with missing times are often the slow ones that are still open, so leaving them out can make things look better than they are.

## Weekends and holidays

The tool does not know your business hours. It only knows Saturday, Sunday and the dates in config/holidays.txt, using your team's time zone offset. It does not subtract evenings or lunch. If your team works different days, edit the holidays file or read the weekend share with that in mind.

## Time zones

Give the offset your team lives in, like +05:30 or -05:00. Named zones such as Asia/Kolkata are not used, because they need extra data that some computers do not have. If your offset changes with daylight saving, write the offset into the times, or split the file at the change.

## What the numbers cannot tell you

They cannot tell you why a pause happened, whether it was avoidable, or whether anyone did a good job. They show where the time went. People know why.
