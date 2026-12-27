# Usability test plan

The dashboard has not been tested with its intended users yet. This plan sets out a small study that can be run in a week, and the tables below are empty until sessions take place. No results are reported here before they exist.

## Goal

Find out whether the dashboard's intended readers can answer its four questions (when, where, how, who) quickly and correctly, and which parts slow them down or mislead them.

## Participants

Five to eight people, which is enough to surface most usability problems in a small product:

- two or three students from statistics, social science or international studies;
- two or three people who work with data or policy (an analyst, an NGO staffer, a researcher);
- one or two people who have never used Tableau.

Record only each participant's role and Tableau experience, never names. Ask for consent to take notes and to time tasks.

## Setup

- The published Tableau Public link, opened in a desktop browser at full screen.
- One session per person, 20 to 25 minutes, in person or on a video call with screen sharing.
- The facilitator reads each task aloud, does not help, and notes time, the path taken and anything said.

## Tasks

Each task has one correct answer, so success can be scored.

| # | Task | Correct answer | Page |
|---|---|---|---|
| 1 | In which year were the most people killed? | 2014 | Overview |
| 2 | Which region had the largest share of deaths in 2020? | South Asia | Overview |
| 3 | Show only Sub-Saharan Africa. Which country there had the most deaths? | Nigeria | Where |
| 4 | Which attack type killed the most people per attack? | Hijacking | How |
| 5 | Which group caused the most deaths in Sub-Saharan Africa? | Boko Haram | Who |
| 6 | Return the dashboard to all regions and all years. | Both controls back to All | any |
| 7 | Roughly what share of deaths has no known perpetrator? | About a quarter (25.8%) | Who |
| 8 | Name one thing the data cannot tell you. | Any caveat on the Notes page | Notes |

## Measures

- **Task success:** correct, correct with a hint, or failed.
- **Time on task**, in seconds.
- **Errors:** wrong page, wrong control, misread chart.
- **System Usability Scale** (SUS): the standard ten-item questionnaire after the tasks, scored 0 to 100.
- **Two open questions:** what was hardest to find, and what would you change first.

## Results

| Participant | Role | Tableau experience | Tasks correct (of 8) | Total time | SUS |
|---|---|---|---|---|---|
| P1 | | | | | |
| P2 | | | | | |
| P3 | | | | | |
| P4 | | | | | |
| P5 | | | | | |

| Task | Success rate | Median time | Main problem seen |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |
| 4 | | | |
| 5 | | | |
| 6 | | | |
| 7 | | | |
| 8 | | | |

## After the study

List each problem with how many participants hit it, fix the ones that stopped a task first, and record the changes in `CHANGELOG.md` with a link back to this page.

## Adoption and impact

This is a portfolio project with no organisation using it, so there is no evidence of adoption or of decisions it changed. Two honest ways to gather some: Tableau Public shows view and favourite counts for a published viz, and the study above can ask each participant whether they would use it, and for what. Report those numbers as they are, small or not.
