# Global terrorism, 2000 to 2020: a Tableau dashboard

A five-page Tableau dashboard on who dies in terrorist attacks, where and how they died, built from the 139,872 events and 339,137 deaths recorded in the Global Terrorism Database (GTD) from 2000 to 2020. I made it for a second-year data visualization course in March 2026 and rebuilt it in December 2026.

[View it on Tableau Public](https://public.tableau.com/app/profile/welch.allyn.vocal/viz/GlobalTerrorismDashboard2000-2020/Overview)

![Overview page](docs/screenshots/overview.png)

This repository has the workbook, the Python code that generates it, the notebook that cleans the data and checks every figure, the course paper with corrections, and the version history.

## What the data shows

1. Deaths peaked in 2014. They averaged about 7,400 a year from 2000 to 2011, then rose more than fivefold to 44,648 in 2014. ISIL (10,392) and Boko Haram (7,112) caused 39% of that year's deaths.
2. After the peak, deaths shifted away from the Middle East and North Africa, which held 56% of deaths in 2016 and 12% in 2020. By 2020, South Asia (46.5%) and Sub-Saharan Africa (39%) together had 86%.
3. Iraq and Afghanistan account for 44% of all deaths, and the ten deadliest countries for 78.5%.
4. Bombings were 49% of attacks and 43% of deaths, at 2.10 deaths per attack. Hijackings (7.91) and barricade sieges (7.76) killed more people per attack but were rare.
5. A quarter of deaths (25.8%) and almost half of attacks (48.3%) have no known perpetrator. Among named groups, the Taliban, ISIL, Boko Haram and Al-Shabaab caused 40% of all deaths, each peaking in a different year.

The notebook [`notebooks/gtd_processing_and_eda.ipynb`](notebooks/gtd_processing_and_eda.ipynb) checks each of these numbers against the data.

## The pages

| Page | Question | Main charts |
|---|---|---|
| Overview | When were attacks deadliest, and where did deaths move? | Deaths per year, share of deaths by region, four totals |
| Where | Which countries and regions? | Map, top 10 countries, 2016 against 2020 by region |
| How | Which attack types, weapons and targets? | Attacks against deaths per attack, weapon mix, who was hit |
| Who | Which groups, and how much is unattributed? | Group profile, deaths by group and year, unattributed share |
| Notes | How was it made, and what are its limits? | Data dictionary, method, caveats |

| Where | How |
|---|---|
| ![Where page](docs/screenshots/where.png) | ![How page](docs/screenshots/how.png) |
| **Who** | **Notes** |
| ![Who page](docs/screenshots/who.png) | ![Notes page](docs/screenshots/notes.png) |
| **Overview, light theme** | **Where, light theme** |
| ![Overview page, light theme](docs/screenshots/overview-light.png) | ![Where page, light theme](docs/screenshots/where-light.png) |

## Using it

- On Where, How and Who, the bar at the top sets the region and years for all three pages. On Overview, clicking a region in the share chart does the same.
- Clicking a country, attack type, weapon, target or group filters the rest of that page.
- Page headlines update with the selection, for example "Nigeria leads this selection with 7,775 deaths, 58.3% of the total" for Sub-Saharan Africa in 2014.
- The Deaths, Attacks and Wounded tabs change what the Overview chart and the Where ranking measure.
- On Where, the Per million tab ranks countries by deaths per million people a year, using World Bank population. Somalia then moves up to 3rd and Nigeria drops out of the top ten. Countries under 1 million people are left out of this view.
- Hovering a country or group shows its deaths per year.
- The icons on the left switch pages, switch between the dark and light theme, and save the page as a PDF.

[`docs/data-model.md`](docs/data-model.md) explains how the filters and actions connect, and [`docs/powerbi-in-tableau.md`](docs/powerbi-in-tableau.md) shows how several Power BI features were rebuilt in Tableau.

## How it was designed

Each page title states a finding, such as "Iraq and Afghanistan: 44% of all deaths since 2000", and the line under it updates with the filters. Each chart type fits its question: columns for yearly counts, a stacked area for shares over time, a scatter for frequency against deadliness, a heatmap for when each group was active, and sorted bars for rankings.

Red marks what the reader should look at, such as the 2014 peak or bombings. Everything else is gray, which stays readable for color-blind viewers. The layout follows one spacing grid, and a script ([`build/check_layout.py`](build/check_layout.py)) checks every page against it. [`CHANGELOG.md`](CHANGELOG.md) records each design change and why it was made.

## Data and processing

The GTD June 2022 release has 209,706 events from 1970 to 2020 and 135 columns. The dashboard keeps events from 2000 to 2020 and the 15 columns it uses. Missing death counts (4.6% of events) and wounded counts (8.3%) are counted as 0, so totals are lower bounds. Events the GTD marks as doubtful terrorism (17.2%) stay in.

| Field | Distinct values |
|---|---|
| Region | 12 |
| Attack type | 9 |
| Weapon | 12 |
| Target | 22 |
| Country | 171 |
| Perpetrator group | 1,686 |

With 1,686 groups, the charts show the eight deadliest named groups and keep the rest in the totals.

The raw data is not in this repository because the GTD terms of use do not allow redistribution. [`data/README.md`](data/README.md) explains how to get it.

## How the numbers are checked

The notebook ends with one check per figure that appears on the dashboard or in the paper. If the data or the cleaning changes, the notebook fails before a wrong number reaches a page. Each build of the workbook is also validated against Tableau's 2026.1 file schema, and each version was opened and clicked through in Tableau, online as well once published.

## Changes from the course version

The course version was one dashboard with a filled map, a pie chart, unsorted bars and a two-page paper. Checking the paper against the data found four errors:

- 42.62% is bombings' share of deaths, not of attacks.
- Deaths did not decline "until 2021": the data ends in 2020, and deaths rose that year.
- "Middle East and South Asia" is two GTD regions, not one.
- The years covered are 2000 to 2020, not 2002 to 2020.

[`paper/revised-paper.md`](paper/revised-paper.md) corrects the figures and lists each correction.

## Limitations

- Totals undercount because missing values count as 0. Filling the missing death counts from similar attacks adds 1.8% to 9.2%, and the 2014 peak and the shift to South Asia and Sub-Saharan Africa still hold (notebook section 6). Missing counts are more common after 2014, so the fall after the peak looks slightly steeper than it was.
- The map and headlines use counts. The per-million ranking uses World Bank population (CC BY 4.0); five GTD entries with no World Bank match (International, Serbia-Montenegro, Taiwan, Western Sahara, Yugoslavia, 19 deaths) appear only in counts.
- The GTD is built from news reports, so coverage varies by country and year.
- Attribution improved over time: unattributed deaths fell from 67% in 2006 to 12% in 2020. Comparing named groups across years partly reflects that.
- Deaths include perpetrators, as the GTD records them.
- The dashboard describes patterns; it does not explain their causes.
- It has not been tested with users yet. [`docs/usability-test-plan.md`](docs/usability-test-plan.md) sets out a study with five to eight people, eight tasks and the System Usability Scale.

## Rebuilding it

```bash
# 1. get the data (see data/README.md) and put globalterrorismdb_0522dist.xlsx in data/
# 2. clean, profile and check every figure
python notebooks/make_notebook.py
jupyter nbconvert --to notebook --execute --inplace notebooks/gtd_processing_and_eda.ipynb
# 3. regenerate the workbook and its navigation art
python build/make_icons.py dashboard/Image
GTD_THEME=light GTD_IMAGE_DIR=dashboard/Image python build/build_twb.py original/GTD_v2_course.twb light.twb
GTD_MERGE_LIGHT=light.twb python build/build_twb.py original/GTD_v2_course.twb dashboard/gtd_dashboard.twb
# 4. optional: validate against Tableau's schema (download it from tableau/tableau-document-schemas)
python build/xsdcheck.py dashboard/gtd_dashboard.twb path/to/schemas
# 5. check the layout: margins, gaps and spacing on every page (exits 1 on any deviation)
python build/check_layout.py dashboard/gtd_dashboard.twb
```

Open `dashboard/gtd_dashboard.twb` in Tableau, point the connection at `data/gtd_cleaned_for_tableau.csv`, and create an extract. If you publish it to Tableau Public, turn off Allow Access in the viz settings afterward so the data cannot be downloaded; Tableau Public turns it on for new vizzes.

## Repository layout

```
dashboard/   gtd_dashboard.twb (no data) and the images it uses
build/       build_twb.py (writes the workbook), make_icons.py, xsdcheck.py, check_layout.py, check_overlaps.py
notebooks/   make_notebook.py and the executed processing and EDA notebook
paper/       the course paper (PDF) and the revised paper
original/    the course workbook and notebook, as submitted
reference/   World Bank population, 2000 to 2020 (CC BY 4.0), for the per-million ranking
docs/        data model, design brief, Power BI mapping, usability test plan, screenshots
data/        empty: instructions for getting the GTD
```

## Credits

- Data: National Consortium for the Study of Terrorism and Responses to Terrorism (START). (2022). *Global Terrorism Database 1970 to 2020* [data file]. <https://www.start.umd.edu/gtd>
- Population: World Bank, World Development Indicators, SP.POP.TOTL, under CC BY 4.0.
- Schema: Tableau's workbook schema, from [tableau/tableau-document-schemas](https://github.com/tableau/tableau-document-schemas), under Apache 2.0.
- Author: Welch Allyn Vocal, as an individual project: the March 2026 course version, the December 2026 rebuild, the code and the documentation.
