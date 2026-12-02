# Labelling guide for the made up sample data

Everything in data/ is MADE UP. There is no real company, customer, person, email address or job. The three datasets are invented small businesses: customer inquiries, invoice approvals and support tickets.

## How the data was made

tools/make_sample_data.py simulates the three businesses working Monday to Friday, 09:00 to 17:00, with the holidays in config/holidays.txt. It always gives the same files (a fixed seed), and tests/test_data.py checks that the shipped files match it.

For every wait it first chooses a TRUE cause, and writes that cause into data/pause-labels-NAME.csv. Only after that does it write the events file, with a reason in words that is sometimes empty, sometimes wrong and sometimes mistyped. The labels were therefore decided BEFORE any rule or tool saw the data.

## The labels, in priority order

Every wait gets exactly one label. Decide in this order and stop at the first yes.

1. The next step is done by someone outside the team (a customer, a vendor): label **needed** (cause: outside_party).
2. A person must approve it, or a law, a contract or a security duty is involved: label **needed**, a human decides (causes: approval, legal).
3. A person is away, or the wait is a call on priority or risk that only a person can make: label **human_decides** (causes: away, priority).
4. Otherwise the job simply sat: nobody picked it up (queue), details were missing (missing_info), or nobody said it was ready (chase): label **avoidable**.

The tool has a third answer, unclassified, for anything its rules do not match. So the labels have three answers and the tool has three: needed, avoidable, unclassified. A human_decides label is correct when the tool says unclassified, and also when it says needed (an approver role is waited for).

## Columns of the label files

| Column | Meaning |
| --- | --- |
| job_id, to_role, to_step | The step that the job waited to start |
| started_utc | When that step started, as an instant in UTC. Joins the label to the pause that ends there |
| true_cause | queue, missing_info, chase, approval, outside_party, legal, away, priority |
| label | needed, avoidable or human_decides |
| needs_human | yes for approval and legal |

## What makes the data hard on purpose

- Missing finish times, and a few missing start times.
- Jobs sent back and redone (the same step twice).
- Steps that overlap, and steps that sit inside others.
- Exact duplicate rows.
- Times written four ways: local, local with a T, local with an offset, and UTC with a Z, mixed in one file.
- A time zone slip: a finish written in the wrong zone, so it is before its start.
- Waits that cross weekends and listed holidays.
- Requests that arrive at night or on a weekend.
- Roles with capital letters, spaces and trailing spaces.
- Reasons that are empty (about a third), mistyped, shouted in capitals, or wrong: some approval waits are described as "nobody has looked at it", and some queue waits as "waiting on approval".
- Row order shuffled.

## What it cannot show

- Errors that look right: a time that is wrong but still in order. No tool can find those.
- Real habits. Real data has odder wording, more gaps and more surprises.
- How good the sorting is on YOUR pauses. Run the report on your data and read the pauses yourself.

## Check it yourself

    python3 tools/check_labels.py

It prints how the rules in data/sample-wait-rules.json (a pinned copy of the shipped rules, so that editing your own config/wait_rules.json never changes this check) sorted every labelled pause, as a table of label against tool answer. To try your own rules on the same made up pauses, add the file name: `python3 tools/check_labels.py work/my-rules.json`. The number to look at first is the dangerous one: pauses labelled needed that the tool called avoidable. On the shipped data it is zero.
