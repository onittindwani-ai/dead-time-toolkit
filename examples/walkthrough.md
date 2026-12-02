# A walkthrough you can copy and paste

Run these in a terminal, in the kit folder. Nothing here sends anything. Output goes to the `results` folder (the demo) or to the `work` folder (your own files). Git ignores both.

## 1. See that it works

    python3 -m unittest discover -s tests
    python3 -m deadtime demo

Open `results/demo/inquiries/report.html` in your browser. The report is made up sample data.

## 2. Try the problem finder on messy data

    python3 -m deadtime check data/tickets.csv --tz-offset +05:30

It lists missing times, a finish before a start, and exact duplicate rows, each with its row number.

## 3. Your own report

    python3 -m deadtime report work/my-events.csv --tz-offset +05:30 --out-dir work/results/mine --title "My jobs"

If your team is behind UTC, write the offset with the minus sign, like `--tz-offset -05:00`.

## 4. From an email export

    python3 -m deadtime email-to-events data/sample-email-export.txt --roles data/sample-email-roles.csv --out work/emails.csv --job-id-pattern "INQ-[0-9]+"
    python3 -m deadtime report work/emails.csv --out-dir work/results/emails

Working time from email is assumed (5 minutes per internal reply by default). The report says so.

## 5. Before and after a change

    python3 -m deadtime split work/my-events.csv --date 2026-04-01
    python3 -m deadtime compare work/before.csv work/after.csv --out work/compare.md

## 6. Check how the pause sorting does on the made up data

    python3 tools/check_labels.py
