# Power BI features, rebuilt in Tableau

Several Power BI report features have no button of the same name in Tableau. This page lists the ones this dashboard reproduces, how each was built, and the ones left out.

| Power BI feature | What it does there | Tableau version in this dashboard |
|---|---|---|
| Report page tooltips | A small report page appears on hover | **Viz in Tooltip.** Hovering a country (map or ranking) shows that country's deaths per year; hovering a group in the dot plot shows the group's own trend. The tooltip text holds `<Sheet name="Country Trend" maxwidth="320" maxheight="160" filter="<All Fields>">`, so the mini chart is filtered to the hovered mark and to the current region and years. |
| Drillthrough | Right-click a value to open a detail page filtered to it | **Peek charts that open their full chart.** Each Overview KPI and each Data at a glance item has a mini chart. A transparent navigation button lies over it, and its hover text names the destination ("See where these deaths happened"). A Go to Sheet action written in XML loaded but had no target in Tableau 2026.1, so the button is the reliable route. |
| Field parameters | Let the viewer swap the measure a visual uses | **A Rank by switch.** A parameter (`Rank by`) holds Deaths, Attacks or Wounded. A tab-style control sets it with a parameter action, and one calculated measure (`CASE [Rank by] ...`) drives the bar length, the sort, the Top N and the map's circle size. |
| Sync slicers | One slicer filters several pages | **Shared parameters.** Region and year range are parameters, so a choice on Where also applies on How and Who. They reach the charts through one context filter (`In scope`), which also keeps every Top N ranking inside the selection. |
| Smart narrative | Generated text that describes the visual | **Calculated headlines and notes.** Each page's headline, the Overview year note and the peak note are string calculations that rebuild the sentence from the current selection. |
| Conditional formatting | Colour a value by a rule | **Change badges and rule-based colour.** KPI badges show ▲ in red when a picked year rose on the year before and ▼ in pale grey when it fell. The deadliest year in view is always the red bar. |
| Small multiples | One chart repeated per category | **The region strip.** One mini area chart per region, which doubles as the region filter. |
| Bookmarks | Save and restore a report state | **All chips** reset region and years in one click. Tableau Public viewers can also use the toolbar's Revert. Saving a custom view needs Tableau Server or Cloud, so it is not offered. |

## Not reproduced

- **Decomposition tree and key influencers.** Tableau has no equivalent visual. A drill path (region, then country, then group) would come closest, but it would repeat what the Where and Who pages already show.
- **Q&A (natural-language questions).** Tableau's Ask Data has been retired, and Tableau Public has no replacement.

## Sources

- Microsoft Learn, [Show more with tooltips](https://learn.microsoft.com/en-us/training/modules/power-bi-tableau-visuals/4-tooltips) and [Visual tooltips in Power BI](https://learn.microsoft.com/en-us/power-bi/desktop-custom-tooltips)
- Microsoft Learn, [Drillthrough in Power BI reports](https://learn.microsoft.com/en-us/power-bi/create-reports/desktop-drillthrough)
- The Data School, [Why Tableau parameters don't translate directly to Power BI](https://www.thedataschool.co.uk/zainul-abedin-natha/power-bi-migration-part-3-why-tableau-parameters-dont-translate-directly-to-power-bi/)
- Tabular Editor, [KPI card best practices](https://tabulareditor.com/blog/kpi-card-best-practices-dashboard-design)
- Domo, [Sparkline charts](https://www.domo.com/learn/charts/sparkline-chart)
