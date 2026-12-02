# Glossary

Plain words, in the order you meet them.

| Word | What it means here |
| --- | --- |
| Job | One thing a customer asked for, followed from the ask to the result. A quote, an invoice, a support ticket. |
| Role | The kind of person who does a part, such as sales or manager. We use roles, never names. |
| Step | One part of a job, done by one role. |
| Team member | Someone who does a step. The kit never measures or ranks them. |
| Lead time | The customer's whole wait: first start to last finish. |
| Working time | Time when someone was actually working on the job. Overlaps count once. |
| Waiting time | Lead time minus working time. |
| Pause | One stretch of waiting between two pieces of work. Also called dead time. |
| Handoff | The move of a job from one role to the next. Each pause belongs to a handoff. |
| Needed pause | A wait that should stay: an approval, a legal check, a reply from the customer. |
| Avoidable pause | A wait nobody needed: nobody picked it up, details were missing, nobody sent an update. |
| Unclassified | No rule matched. A human decides. The tool never guesses. |
| Rules file | A small file (config/wait_rules.json) that tells the tool how to sort pauses. |
| Events file | The CSV of who did what, and when. See docs/DATA-FORMAT.md. |
| Incomplete job | A job with at least one missing or broken time. Left out of the averages. |
| Restart | A step that was done again after the job was sent back. |
| Parallel steps | Steps that overlap in time. |
| Chaser | A short reminder message. The kit only writes drafts. |
| Handoff brief | A one page note that gives the next person what they need. |
| Routing rule | A written rule for who gets the job next and who covers when someone is away. |
| Escalate | Tell someone higher up, because a job has waited too long. |
| Draft | Text for a human to read and change. Never sent by the kit. |
| AI agent | An AI assistant that can read files and run commands on your computer when you allow it. |
| Claude Code, Codex, Cursor | Three AI coding assistants. Each can open a folder, read it and follow instructions in it. |
| Skill | An instruction file an AI agent can load when a job fits it (Claude Code and Codex). |
| Project rule | The same idea in Cursor: an instruction file in .cursor/rules. |
| CSV | A simple table saved as text, which any spreadsheet can open and save. |
| Time zone offset | How far your local time is from UTC, like +05:30. |
| UTC | The shared world clock. The tool turns every time into UTC inside. |
| Synthetic data | Data made up for practice. Nothing in the sample files is real. |
