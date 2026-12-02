# Honest limits

Read this before you trust a number or promise a result.

## What this kit is

An independent kit. It is not made or endorsed by Anthropic, OpenAI, Cursor or any other AI company. The author is Onit Tindwani.

## What was checked, and what was not

| Checked | How |
| --- | --- |
| The tool's maths | Tests with answers worked out by hand (tests/test_metrics.py) |
| The tool on made up data | Run on all three sample datasets and on a generated email export |
| The tool and tests on three Python versions | Run on 3.9.6, 3.11 and 3.14 on one Mac. CI (.github/workflows/test.yml) is set to 3.12 and has not run until the repo is on GitHub |
| The file format and location of the instruction files | Read against each tool's documentation on 2026-12-02 (docs/AGENT-FORMATS.md) |

| NOT checked | What that means |
| --- | --- |
| Running the 36 instruction files inside Claude Code, Codex and Cursor | The structure is right. Whether each assistant follows each playbook well is not tested. Try one first |
| Cursor's format on a current Cursor page | Cursor's own documentation pages could not be opened on that day, so that format is confirmed only second hand |
| Anything on your own data | The sample data is invented. Your jobs will be messier |
| Windows | Run on a Mac only. The tool uses only standard Python and should work, but it was not run on Windows |

## What the numbers can and cannot say

- They show where the time of a job went. They do not say why.
- They do NOT prove that AI saved time or money. Nothing in this kit measures savings. Workflow 12 shows what changed, and tells you every reason to doubt it.
- Working time is the time between a start and a finish that someone wrote down. Work that nobody logged is invisible. Time before the first logged row is invisible too, unless you add an arrival row.
- Working time taken from email is ASSUMED, not measured. An email shows when someone replied, not how long they worked on it.
- The tool does not know your business hours. It knows Saturday, Sunday and the holidays you list. It reports that share separately and does not subtract evenings.
- Time zones are fixed offsets. A clock change in the middle of your data can shift an hour.
- Incomplete jobs are left out of the averages. They are often the slow ones that are still open, so the picture can look better than it is.
- A pause is attributed to the handoff between the role that finished last and the role that starts next. With overlapping work that is a simplification.

## The sorting of pauses

- The tool sorts pauses by simple word and role matches that you can read and edit (config/wait_rules.json). A typo in a reason, or an empty reason, is not matched, so the pause stays unclassified.
- Unclassified is a feature. The tool never calls a pause avoidable on a guess.
- On the made up sample data, the shipped rules never marked a pause that was truly needed as avoidable (tests/test_data.py checks it). That says nothing about YOUR data. The rules and the sample data were written by the same author, with the same vocabulary, so the agreement is flattering by construction. Check the rules on your own pauses.
- Many pauses on the sample data stay unclassified or are sorted as needed when they were avoidable. That is the safe direction, and it means the tool misses chances.

## The AI part

- The instruction files tell an AI assistant what to do. An AI can still misread a file, make a mistake in a draft or ignore a rule. Read every draft.
- Every workflow ends at a point where a human decides. That is on purpose.
- The kit produces drafts and rules. It never sends anything. Whatever you connect to your own tools later is your responsibility (docs/05-GO-LIVE-SAFELY.md).

## No statistics are claimed

The kit contains no statistic about how much time AI saves, how many businesses wait or how common dead time is. If you see such a number elsewhere, check its source.

## Not legal advice

Nothing here is legal, tax or employment advice.
