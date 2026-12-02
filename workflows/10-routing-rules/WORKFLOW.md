# Workflow 10: Draft routing and escalation rules for passing work along

Summary: Write down who gets a job next, who covers when they are away, when to remind, and when to escalate, so work does not wait for someone to notice it.
When to use: pauses are caused by nobody owning the next step, or by a person being away

## Goal

Produce work/routing-rules.md for one kind of job: for each handoff, who receives it, who covers, how they are told, when a reminder is due, when it goes up a level, and which steps always need a human.

## What you need

- work/pause-ranking.md and work/pause-classification.md from workflows 06 and 07.
- work/results/this-run/summary.json (typical and longest pause for each handoff).
- templates/routing-rules.md.
- From the owner: the roles, who covers whom, and the tool the team already uses to tell each other (inbox, chat, ticket tool).

## Steps

1. List the handoffs for the chosen kind of job, in order, using role labels.
2. For each handoff, ask the owner: who receives it (a role), who covers when that person is away (a role), and how they are told today.
3. Take the typical and longest pause for each handoff from summary.json. Offer them as a starting point only, for example: a reminder when the pause passes the typical length, an escalation when it passes the length of the slowest tenth. Say clearly these are suggestions from data, and that the owner sets the real numbers.
4. Write the rule for each handoff in plain words: "When sales finishes an estimate, it goes to manager. If manager is away, it goes to the backup. If it has waited past the reminder time, a reminder is drafted to the receiver. If it has waited past the escalation time, a note goes to the owner."
5. Mark every step that must always stay with a human (from workflow 07). Write "never auto routed, never auto decided" beside it.
6. Say how each rule would be told to the team and when it starts. Rules are announced to the team first (docs/07-PRIVACY-AND-TEAM.md).
7. List what the AI is allowed to do under these rules: draft a reminder, prepare a handoff brief, suggest the next role. Everything is a draft for a person to approve.
8. Save as work/routing-rules.md.

## What you produce

- work/routing-rules.md, one page per kind of job.

## Checks before you hand it over

- Every handoff has a receiver and a backup.
- Every time limit was chosen by the owner, not by you.
- Every human gate from workflow 07 is listed as never auto routed.
- Roles only, no names.

## A human must still decide

- Every number, every receiver and every backup.
- What is escalated, to whom, and how fast.
- Whether a rule is fair to the people it affects. Ask them.

## Never

- Send, assign or change anything in any tool.
- Invent a time limit or a backup.
- Route anything that needs a human decision.
- Turn the rules on in any tool yourself.
