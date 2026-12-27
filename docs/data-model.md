# Data model and interactivity

The dashboard reads one event-level table: 139,872 rows, one per attack, from 2000 to 2020. There are no joins. Everything interactive is built from five parameters, a context filter and a set of dashboard actions.

## Grain and cardinality

| Field | Role | Distinct values | Missing | Used on |
|---|---|---|---|---|
| `iyear` | dimension | 21 | 0% | every time axis, year range |
| `region_txt` | dimension | 12 | 0% | region control, share chart, change table |
| `country_txt` | dimension | 171 | 0% | map, country ranking |
| `attacktype1_txt` | dimension | 9 | 0% | scatter |
| `weaptype1_txt` | dimension | 12 | 0% | weapon mix |
| `targtype1_txt` | dimension | 22 | 0% | target ranking |
| `gname` | dimension | 1,686 | 0% | heatmap, dot plot, group profile |
| `nkill` | measure | 186 | 4.56% (set to 0) | every death figure |
| `nwound` | measure | 216 | 8.30% (set to 0) | wounded total |

Low-cardinality fields (9 to 22 values) are used as colour or as short ranked lists. Country is shown on a map and as a Top 10. Perpetrator group has a long tail, so each chart shows the eight deadliest named groups and leaves the rest in the totals.

## Parameters

| Parameter | Type | Default | Set by |
|---|---|---|---|
| Region pick | string | All regions | clicking a region in the control bar, or All |
| Start year | integer | 2000 | clicking or dragging years in the year strip (minimum of the selection), or All |
| End year | integer | 2020 | the same selection (maximum), or All |
| Year pick | integer | 0 (all years) | clicking a bar on Overview |
| Year shown | string | 2000 to 2020 | the same click, as text for the "Totals for" label |
| Rank by | string | Deaths | the Deaths, Attacks or Wounded tabs on Overview and Where |
| Scale | string | Total | the Total or Per million tabs on the Where ranking |

## The scope filter

`In scope = In selected region AND In selected years`, where

```
In selected region = [Region pick] = "All regions" OR [Region group] = [Region pick]
In selected years  = [iyear] >= [Start year] AND [iyear] <= [End year]
```

`In scope = TRUE` is a **context filter** on every chart of the Where, How and Who pages. Tableau applies context filters before Top N filters and before `FIXED` expressions, so:

- the Top 10 countries, Top 8 targets and Top 8 groups are ranked inside the chosen region and years, not globally;
- `{ FIXED : SUM([nkill]) }` returns the total for the selection, which the dynamic headlines use as their denominator.

An earlier version used ordinary filter actions for the region control. Tableau ran the Top N before those filters, so picking Sub-Saharan Africa showed only the four global top-8 groups that happen to be active there, and ISIL appeared with 0.0 deaths per attack. The context filter fixed that.

## Actions

| Page | Click on | Effect |
|---|---|---|
| Overview | a year bar | sets Year pick; the four totals, the bar colour, the ▼ marker and the year note follow |
| Overview | a region in the share chart or its legend, or All regions | sets Region pick; the totals, bars and notes on Overview follow, and the choice carries to Where, How and Who |
| Where, How, Who | a region, or All | sets Region pick for all three pages |
| Where, How, Who | one or more years in the year strip, or All | sets Start year and End year for all three pages |
| Where | a country on the map or in the ranking | filters the three totals; a click in the ranking highlights the country on the map |
| How | an attack type, weapon or target | filters the other two charts and the three totals |
| Who | a group in the heatmap or dot plot | filters the group profile |

| Overview, Where | Deaths, Attacks or Wounded in the Rank by tabs | sets Rank by; the Overview year bars, peak, average band and note, and the Where ranking, its Top N and the map circles follow |
| Where | Total or Per million in the Scale tabs | sets Scale; the ranking divides each country's Rank by measure by its population over the selected years and drops countries under 1 million people |
| Overview, Notes | a peek chart | opens the page with its full chart (a transparent navigation button over the chart) |

Selections in a control never reset another control. Clearing a selection keeps the current value, and the All chips reset region and years explicitly. Resetting on clear did not work: clicking any other chart clears the control's selection, which reset the region every time the years changed.

## Dynamic text

| Text | Formula idea |
|---|---|
| Page headlines (Where, How, Who) | a Top 1 filter inside the scope, then `MIN([country])` (or attack type, or group) + deaths + share of `{ FIXED : SUM([nkill]) }` |
| Overview year note | deaths in the picked year, change on the year before, and share of the view's 2000 to 2020 total |
| Overview peak note | the deadliest year in the current region and its deaths, plus the 2000 to 2011 yearly average |
| Map pointer | `◀ country` on the country whose deaths equal the scope's maximum |
| Heatmap ▲ | the cell where a group's yearly deaths equal its own maximum |
| Group profile | `All perpetrators` or the selected group's name, with its deaths, attacks, deaths per attack and years with attacks |

Numbers inside text formulas are formatted with a small helper that adds the thousands comma, because `STR()` does not.

## Population

Tableau cannot blend the population file onto the GTD extract without a second data source, so the build writes each country's World Bank population into one calculated field (`Population running total`). It holds a running total in thousands for 2000 to 2020, eight digits a year. Person-years for the selected years are the running total at the end year minus the total for the year before the start year, so the rate is the measure times 1,000 divided by person-years, in events per million people a year. The source is `reference/worldbank_population_2000_2020.csv`; 24 GTD spellings are mapped to World Bank names in `build/build_twb.py`.
