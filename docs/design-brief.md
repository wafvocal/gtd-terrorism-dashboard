# GTD dashboard rebuild brief

Scope: Global Terrorism Database (GTD 0522), events from 2000 to 2020. That is 139,872 attacks and 339,137 recorded deaths. Every figure here comes from `verify.py` run on the original GTD spreadsheet. Missing death counts are treated as 0, which matches the current workbook.

## 1. What the paper claims, checked against the data

| Paper claim | Data | Verdict |
|---|---|---|
| Deaths peaked in 2014 | 44,648 in 2014, the highest year | Correct |
| 2015 was second | 38,993 | Correct |
| Deaths decreased "until 2021" | Fell to 20,412 in 2019, then **rose** to 22,847 in 2020. The data has no 2021 | Wrong, so fix the text |
| Bombings were "42.62% of all recorded attacks" | Bombings were 42.62% of **deaths**. They were 49.19% of attacks | Mislabelled metric |
| Private citizens were most affected | 34.04% of deaths, 27.94% of attacks | Correct |
| "Middle East and South Asia" region | These are two GTD regions: Middle East & North Africa (38.18% of deaths) and South Asia (31.13%) | Name both regions |
| Iraq and Afghanistan lead | Iraq 80,997 deaths (23.88%), Afghanistan 67,120 (19.79%) | Correct |
| Scope "2002 to 2020" | The notebook keeps 2000 onward | Pick one. 2000 to 2020 matches the data |

## 2. What the data says that the paper misses (the story to highlight)

1. **2014 was driven by a few groups.** In 2014, ISIL caused 10,392 deaths and Boko Haram 7,112. Iraq (14,095) and Nigeria (7,775) were the two deadliest countries that year.
2. **The centre of terrorism moved.** Middle East & North Africa deaths went from 20,243 (2014) to 2,643 (2020). South Asia rose to 10,619 and Sub-Saharan Africa to 8,948 in 2020. By 2020, Sub-Saharan Africa had more deaths than MENA. This is the strongest finding for a "temporal dynamics" title.
3. **Frequency and lethality are different.** Bombings are the most common attack type, at 2.10 deaths per attack. Armed assaults kill more per attack (3.15). Hostage barricades (7.76) and hijackings (7.91) are rare but the deadliest per event.
4. **Attribution is weak.** 48.32% of attacks have an unknown perpetrator. That deserves a note, not a chart.

## 3. Data caveats to disclose on the dashboard

- 4.56% of events have no death count. They are counted as 0, so totals are lower bounds.
- 17.25% of events are flagged as doubtful terrorism (`doubtterr = 1`). Either exclude them or label them as included.
- The GTD terms of use restrict sharing the raw data. Publish the dashboard and the notebook, not the xlsx or the extract.

## 4. Design principles for the rebuild (with sources)

- **One question per view, chosen by the message.** Use the FT Visual Vocabulary: change over time, ranking, part to whole, spatial.
- **Position and length over angle.** Cleveland and McGill rank position and length above angle and area. Replace the nine-slice pie with sorted bars.
- **Maps show rates or sized symbols, never raw totals as fill.** Use proportional circles for death counts, or deaths per million people as the colour fill.
- **Declutter, then focus** (Knaflic; tested by Ajani et al. 2021). Remove borders, gridlines and repeated labels. Use one accent colour on the bars the text talks about, with grey for everything else.
- **Every colour needs a reason** (Cotgreave). Use a neutral base, one accent, and one colour-blind-safe sequential ramp for the map.
- **Big numbers as anchors and a top-down reading order** (Tableau Blueprint). Put headline numbers at the top, the trend in the middle and breakdowns below, all on one grid with equal gutters.
- **Titles state the finding**, for example "Deaths peaked in 2014, then the centre moved to Africa and South Asia." Use one typeface with no more than three sizes.

## 5. Layout plan

```
+--------------------------------------------------------------+
| Title (finding)                                 Filters: year |
| 339,137 deaths | 139,872 attacks | 2014 peak: 44,648 | 2.42/attack |
+--------------------------------------------------------------+
| Deaths per year, 2000-2020: bars, 2014-15 in accent, rest grey|
| one annotation on 2014 (ISIL + Boko Haram), no trend line     |
+-------------------------------+------------------------------+
| Deaths by region over time    | Map: proportional circles    |
| (small multiples or lines,    | by country, sized by deaths  |
|  MENA vs South Asia vs SSA)   |                              |
+-------------------------------+------------------------------+
| Attack type: attacks vs deaths per attack (sorted bars, top 6)|
| Target: top 6 groups, sorted, "Other" collapsed               |
+--------------------------------------------------------------+
| Notes: source, 2000-2020, missing deaths counted as 0, doubtful flag |
+--------------------------------------------------------------+
```

The current dashboard's elements map to the new layout like this:

- **Remove** the linear trend line, the empty years (1999, 2021, 2022), the pie chart, the ten tiny target bars, the overlapping callout boxes and the pink applied everywhere.
- **Keep** the two numbers, the yearly bars, the map and the year and region filters.
- **Add** a region-over-time view, a deaths-per-attack measure and a footnote with the caveats.

Colours follow the portfolio palette: paper #fcfcfa, ink #191919, accent #1b64be, highlight #f47230 for the single emphasis.

## Sources

Tableau Blueprint, Visual Best Practices: https://help.tableau.com/current/blueprint/en-us/bp_visual_best_practices.htm
Tableau, 7 tips from dashboard experts: https://www.tableau.com/blog/7-tips-and-tricks-dashboard-experts
Cotgreave, Is the juice worth the squeeze?: https://www.tableau.com/blog/design-choices-juice-worth-squeeze-50666
Knaflic, Storytelling with Data, ch. 4: https://www.oreilly.com/library/view/storytelling-with-data/9781119002253/c04.xhtml
Ajani et al. 2021, Declutter and Focus: https://visualcognition.psych.northwestern.edu/publications/Ajani_Declutter_2021.pdf
FT Visual Vocabulary: https://github.com/Financial-Times/chart-doctor/blob/main/visual-vocabulary/README.md
Axis Maps, Standardizing data: https://www.axismaps.com/guide/standardizing-data
GTD codebook: https://www.start.umd.edu/gtd/downloads/codebook.pdf
