# Global terrorism, 2000 to 2020: a Tableau dashboard

A five-page Tableau dashboard on who dies in terrorist attacks, where and how they died, built from 139,872 events in the Global Terrorism Database. It began as an individual project for a second-year data visualization course in March 2026 and was rebuilt in December 2026. **[View it live on Tableau Public](https://public.tableau.com/app/profile/welch.allyn.vocal/viz/GlobalTerrorismDashboard2000-2020/Overview).**

This repository holds the rebuilt workbook, the code that generates it, the processing notebook, the course paper with corrections, and the full version history.

![Overview page](docs/screenshots/overview.png)

| | |
|---|---|
| Question | How did deaths from terrorism change from 2000 to 2020, where did they happen, how, and who was responsible? |
| Data | Global Terrorism Database (START, University of Maryland), June 2022 release: 139,872 events, 339,137 deaths |
| Tools | Python (pandas) for cleaning, profiling and checks; Tableau for the dashboard; workbook XML generated in Python and validated against Tableau's 2026.1 schema |
| Output | Five linked dashboard pages in dark and light themes, a notebook that asserts every quoted figure, a revised paper |

## Findings

1. **Deaths peaked in 2014.** They averaged about 7,400 a year from 2000 to 2011, then rose more than fivefold to 44,648 in 2014. ISIL (10,392) and Boko Haram (7,112) caused 39% of that year's deaths.
2. **Then the toll moved south.** The Middle East and North Africa held 56% of deaths in 2016 and 12% in 2020. By 2020, South Asia (46.5%) and Sub-Saharan Africa (39%) together carried 86%.
3. **A few countries carry most of it.** Iraq and Afghanistan account for 44% of all deaths, and the ten deadliest countries for 78.5%.
4. **Frequent and deadly are different things.** Bombings were 49% of attacks and 43% of deaths, at 2.10 deaths per attack. Hijackings (7.91) and barricade sieges (7.76) kill the most per attack but are rare.
5. **A quarter of deaths have no known perpetrator.** That is 25.8% of deaths and 48.3% of attacks. Among named groups, the Taliban, ISIL, Boko Haram and Al-Shabaab caused 40% of all deaths, each peaking in a different year.

Every number here is asserted in [`notebooks/gtd_processing_and_eda.ipynb`](notebooks/gtd_processing_and_eda.ipynb).

## The dashboard

| Page | What it answers | Charts |
|---|---|---|
| Overview | When were attacks deadliest, and where did the toll move? | Deaths per year (the main chart), share of deaths by region, four totals, three finding cards |
| Where | Which countries and regions? | Proportional-symbol map, top 10 countries, 2016 against 2020 change table, totals |
| How | Which attack types, weapons and targets? | Frequency against lethality scatter (log scale), weapon mix, target bullet chart (share of deaths, with a tick for share of attacks), totals |
| Who | Which groups, and how much is unattributed? | Group profile, heatmap of group by year, unattributed share over time, deaths per attack |
| Notes | How was it made, and what can't it tell you? | About, questions, how to use, data dictionary, data at a glance, method, caveats, version |

| Where | How |
|---|---|
| ![Where page](docs/screenshots/where.png) | ![How page](docs/screenshots/how.png) |
| **Who** | **Notes** |
| ![Who page](docs/screenshots/who.png) | ![Notes page](docs/screenshots/notes.png) |
| **Overview, light** | **Where, light** |
| ![Overview page, light theme](docs/screenshots/overview-light.png) | ![Where page, light theme](docs/screenshots/where-light.png) |

### Interactivity

- **Region and years.** On Where, How and Who, a control bar sets the region and the year range for all three pages. On Overview, clicking a region in the share chart sets the same region. Rankings, totals and headlines are recomputed inside the selection.
- **Cross-filtering.** Clicking a country, attack type, weapon, target or group filters the other charts or the totals on that page.
- **Dynamic text.** Each page's headline is computed from the selection, for example "Nigeria leads this selection with 7,775 deaths, 58.3% of the total" for Sub-Saharan Africa in 2014.
- **Dynamic markers.** A pointer marks the deadliest country on the map, ▲ marks each group's deadliest year, and a ▼ marks the picked year on Overview.
- **Peek charts.** Each Overview total and each Data at a glance item has a mini chart. A click opens the page with the full chart, and the hover text says which one.
- **Measure switch.** Deaths, Attacks or Wounded: on Overview it sets what the yearly bars, the peak, the average band and the note show; on Where it ranks countries and sizes the map circles.
- **Per person.** A Total / Per million switch on the Where ranking divides each country's count by its World Bank population over the selected years. Ranked by deaths per million people a year, Somalia moves up to 3rd and Nigeria drops out of the top ten. Countries under 1 million people stay out of that view, since a few deaths would swing their rate.
- **Clean clicks.** Each segmented control clears its own selection right after a click (a filter action on a constant field), so after a click only the chosen option stays filled and the other options keep full colour.
- **Dark or light.** A sun or moon at the bottom of the rail opens the same page in the other theme. Each theme is a full set of pages built from one palette, because Tableau cannot restyle backgrounds and text from a setting.
- **Trend tooltips.** Hovering a country or a group shows its own deaths per year.
- **Navigation.** A floating icon rail switches pages, and its download icon saves the current page as a PDF.

Several of these reproduce Power BI features (tooltip pages, drillthrough, field parameters, sync slicers); [`docs/powerbi-in-tableau.md`](docs/powerbi-in-tableau.md) maps each one.

How the parameters, context filter and actions fit together is in [`docs/data-model.md`](docs/data-model.md).

## Design decisions

- **One story per page.** Each page title states a finding ("Iraq and Afghanistan: 44% of all deaths since 2000"), and the headline under it updates with the filters.
- **Chart types.** Each chart type matches its question:

  | Question | Chart |
  |---|---|
  | A yearly count | Columns |
  | Shares over time | Normalised area |
  | Before against after | Change table |
  | Frequency against lethality | Scatter sized by deaths |
  | Part of a whole | One stacked bar |
  | When each of eight groups was active | Heatmap |
  | A ranking | Sorted bars |

  Neighbouring charts always differ in type, and every chart keeps one axis per measure.
- **One signal colour.** Crimson marks what the reader should look at (the 2014 and 2015 peak, bombings, private citizens, Sub-Saharan Africa). Salmon is the second accent. Everything else is grey on a near-black background. Red against grey stays readable for colour-blind viewers.
- **A fixed grid.** The page has a 40 px outer margin, 24 px gutters and 20 px of padding inside every card. Legends sit 8 px from their charts, and controls keep the same place and size on every page. `build/check_layout.py` fails the build on any deviation.
- **Rounded cards.** Cards have 12 px corners and a soft bottom shadow. Tableau Public cannot round dashboard objects, so each card is a solid body (a full-height centre column plus side strips) under two thin rounded image bands. Earlier attempts drew whole cards as images, which drifted by up to 12 px when Tableau scaled the page, and borders inside the bands showed as stray lines.
- **Honest numbers.** Totals are labelled as lower bounds, doubtful events are disclosed, and the Notes page lists what the data cannot show.

## Data and processing

- **Source.** The GTD June 2022 release, 209,706 events from 1970 to 2020, with 135 columns.
- **Kept.** Events from 2000 to 2020 and the 15 columns the dashboard uses.
- **Missing values.** Missing deaths (4.6% of events) and wounded (8.3%) are counted as 0, so totals are lower bounds.
- **Doubtful events.** The 17.2% of events the GTD codes as doubtful terrorism stay in.
- **Cardinality.**

  | Field | Distinct values |
  |---|---|
  | Region | 12 |
  | Attack type | 9 |
  | Weapon | 12 |
  | Target | 22 |
  | Country | 171 |
  | Perpetrator group | 1,686 |

  Group is the only high-cardinality field, so the charts show the eight deadliest named groups.

The raw data is not included. The GTD terms of use do not allow redistribution; [`data/README.md`](data/README.md) explains how to get it.

## Verification

The notebook ends with one assertion per figure that appears on the dashboard or in the paper: totals, peaks, shares, ranks and rates. If the data or the cleaning changes, the notebook fails before a wrong number can reach a page.

The workbook XML is validated against Tableau's official 2026.1 schema on every build (`build/xsdcheck.py`). Each version was also opened in Tableau Public 2026.1 and clicked through page by page, and the published viz was checked the same way online, in both themes.

## What changed from the course version

The course version was one dashboard with a filled map, a pie chart, unsorted bars and a two-page paper. Checking the paper against the data found four errors:

- **Bombings' share:** 42.62% is their share of deaths, not of attacks.
- **The 2021 claim:** deaths did not decline "until 2021", because the data ends in 2020 and 2020 rose.
- **Regions:** "Middle East and South Asia" is two GTD regions, not one.
- **Scope:** the years were stated as 2002 to 2020, but the data covers 2000 to 2020.

[`paper/revised-paper.md`](paper/revised-paper.md) keeps the paper's structure, corrects the figures and lists every correction. [`CHANGELOG.md`](CHANGELOG.md) covers every version in order.

## Limitations

- **Lower bounds.** Death and wounded totals undercount, because missing values are treated as 0. Filling the 4.6% of missing death counts from similar attacks adds 1.8% to 9.2%; the 2014 peak and the shift to South Asia and Sub-Saharan Africa hold (notebook section 6). Missing counts are commoner after 2014, which makes the post-peak fall look slightly steeper than it was.
- **Counts and rates.** The map and headlines use counts. The per-million ranking uses World Bank population (CC BY 4.0), and five GTD entries with no World Bank match (International, Serbia-Montenegro, Taiwan, Western Sahara, Yugoslavia, 19 deaths) appear only in counts.
- **Coverage.** The GTD is built from news reports, so coverage varies by country and year.
- **Attribution.** Attribution improved over time: unattributed deaths fell from 67% in 2006 to 12% in 2020. Comparing named groups across years partly reflects that.
- **Perpetrators counted.** Deaths include perpetrators, as the GTD records them.
- **No causes.** The dashboard describes patterns. It does not model why they happen.
- **User testing.** [`docs/usability-test-plan.md`](docs/usability-test-plan.md) sets out a study with five to eight people, eight scored tasks and the System Usability Scale. Its results tables stay empty until the sessions are run, and adoption evidence will come from the same study and from Tableau Public's view counts.

## Reproducing it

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
# 5. layout audit: margins, gaps, insets and spacing inside every card (exits 1 on any deviation)
python build/check_layout.py dashboard/gtd_dashboard.twb
```

Open `dashboard/gtd_dashboard.twb` in Tableau, point the connection at `data/gtd_cleaned_for_tableau.csv`, and create an extract. After publishing to Tableau Public, open the viz settings and turn off Allow Access so the GTD rows cannot be downloaded. Tableau Public switches it on for a new viz.

## Repository layout

```
dashboard/   gtd_dashboard.twb (no data) and the navigation images it uses
build/       build_twb.py (writes the workbook), make_icons.py, xsdcheck.py, check_layout.py, check_overlaps.py
notebooks/   make_notebook.py and the executed processing and EDA notebook
paper/       the course paper (PDF) and the revised paper
original/    the course workbook and notebook, as submitted
reference/   World Bank population, 2000 to 2020 (CC BY 4.0), for the per-million ranking
docs/        data model, design brief, Power BI mapping, usability test plan, screenshots
data/        empty: instructions for getting the GTD
```

## Credits

- **Data.** National Consortium for the Study of Terrorism and Responses to Terrorism (START). (2022). *Global Terrorism Database 1970 to 2020* [data file]. <https://www.start.umd.edu/gtd>
- **Schema.** The workbook schema used for validation is Tableau's, published in [tableau/tableau-document-schemas](https://github.com/tableau/tableau-document-schemas) under Apache 2.0.
- **Population.** World Bank, World Development Indicators, SP.POP.TOTL, under CC BY 4.0.
- **Author.** Welch Allyn Vocal (individual project): the March 2026 course version, the December 2026 rebuild, the code and the documentation.
