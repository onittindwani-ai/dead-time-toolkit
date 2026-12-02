# Privacy and your team

## The one rule

Measure the JOB, never the person. This kit shows where a job waits. It does not show, and must never be used to show, who is slow, who is good or who should be paid less.

## Tell the team first

Before you measure anything, tell the people whose work passes through the job. Do not measure in secret. Secret measuring destroys trust, and people will start to write times to look good instead of writing the truth.

You can say something like this:

> We want customers to wait less. I am going to follow one kind of job from the moment the customer asks to the moment they get the result, and write down when each part starts and finishes. I am looking at where JOBS wait, not at how any of you work. Nothing will be used to judge anyone. You will see the numbers first, and I want your help to understand them, because you know why the job waited and I do not.

Then keep that promise.

## What the kit stores

| Thing | Where it lives |
| --- | --- |
| The events file (roles, steps, times) | On your device, in the folder you work in |
| Reports | On your device, in the `results` folder, which git ignores |
| Email exports you point the tool at | Wherever you saved them. The tool only reads them and writes roles, not addresses |

The tool never connects to the internet. Check for yourself: it only uses the Python standard library, and the tests check that nothing in it imports a network module.

## Keep names out

- Use roles in the events file: sales, manager, customer.
- Before you give an export to an AI assistant, remove names, email addresses and phone numbers. Work on a copy.
- If a role has only one person, the role IS that person. In a small team, treat the numbers with care and show them at team level only.
- Customer details do not belong in the events file at all. A job id is enough.

## AI assistants and your data

When you open this folder in an AI assistant, whatever it reads may go to that company's servers, under that company's terms. Check the privacy settings and terms of the tool you use before you let it read anything about real jobs or real emails. When in doubt, use roles and job ids only.

## What to do with the results

- Look at them together with the team. Ask "why did this wait?" and listen.
- Never rank people. Never put numbers next to a name.
- Never use the results in a performance review.
- Delete exports you no longer need.

## Customers and the law

If your exports contain personal data of customers, the rules of your country about personal data apply. This kit is not legal advice. Remove personal data before you start and you avoid most of the problem.
