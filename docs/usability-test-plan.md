# Usability test plan

Testing the dashboard with its intended readers is the next step, and this plan sets out a small study that fits in a week. The results tables below stay empty until the sessions take place, so every entry in them will come from a real session.

## Goal

Find out whether the dashboard's intended readers can answer its four questions (when, where, how, who) quickly and correctly, and which parts slow them down or mislead them.

## Participants

Five to eight people, which is enough to surface most usability problems in a small product:

- two or three students from statistics, social science or international studies;
- two or three people who work with data or policy (an analyst, an NGO staffer, a researcher);
- one or two people who have never used Tableau.

Record each participant's role and Tableau experience and keep names out of the notes. Ask for consent before taking notes and timing tasks.

## Setup

- The published Tableau Public link, opened in a desktop browser at full screen.
- One session per person, 20 to 25 minutes, in person or on a video call with screen sharing.
- The facilitator reads each task aloud, stays silent while the participant works, and notes the time, the path taken and anything said.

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

As a portfolio project, the dashboard has yet to be adopted by an organisation, so evidence of use has to be collected from scratch. Tableau Public records view and favourite counts for a published viz, and the study above can ask each participant whether they would use the dashboard and for what purpose. Both numbers should be reported as they come out, however small.
