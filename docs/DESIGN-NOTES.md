# Design notes for the HTML report

The report is the one thing in this kit that you open on your own device and look at, so it follows a small, written design. Everything below is in `deadtime/report_html.py`.

## What it is for

Show, in under a minute, where one kind of job waits. Plain words first, numbers second, no chart junk.

## Colour: 60, 30, 10

| Share | Role | Colours |
| --- | --- | --- |
| 60 | Warm neutrals: page and surfaces | cream `#F5EDE0`, oat `#EADFCB`, sand `#DCCBB0`, glass `#FBF6EE` |
| 30 | Coffee browns: text and structure | espresso `#2E1F17`, mocha `#5A3E2E`, latte `#7A5C46` |
| 10 | Two accents with one meaning each | sage `#3F6B4B` for working time, terracotta `#9C4222` for waiting and attention |

No neon, no gradient text, no rainbow. Red is not used at all, because a slow job is not an alarm. Every pair of text and background colours is tested for WCAG AA contrast (4.5 to 1) in `tests/test_reports.py`.

## Surfaces

Soft glass cards: a translucent warm fill, a hairline sand border, a layered soft shadow and a background blur, over a warm page with two blurred shapes that drift very slowly. Where blur is not supported the cards stay solid and readable.

## Type

Two families, both from the system, so nothing is downloaded and it works offline: a serif (Georgia and friends) for headings and big numbers, and the system sans for everything else.

## Feedback

| Moment | What you see |
| --- | --- |
| Page opens | A small chip says "Reading your jobs" with a spinner, then turns into a tick and "Report ready" |
| Cards arrive | They rise and fade in one after another. After 1.4 seconds the final state is forced, so nothing can stay faded |
| Big numbers | They count up to their value |
| Copy summary | The button shows a spinner ("Copying"), then a tick ("Copied"), then returns |
| Hover | Cards lift a little; buttons lift and darken |
| Press | Buttons shrink slightly |
| Keyboard | Every control has a visible focus ring |
| Table | The pause table sorts by column and filters by class |

`prefers-reduced-motion` turns every animation and the drifting shapes off, and the page is complete without scripts.

## Not in the report on purpose

No network calls, no web fonts, no analytics, no external images or scripts. A test fails if the page contains any link other than the repo home page.

## What was looked at

Headless Chrome screenshots of the finished default view at 1440 by 900 and 390 by 844 are in `docs/screenshots/`. Also looked at: the full page at 1280 wide and at a true 390 wide layout, in the reduced motion state. Not looked at in a real browser by the author: the live animation path and the clipboard copy.
