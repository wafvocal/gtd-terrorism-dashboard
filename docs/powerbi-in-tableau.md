# Power BI features, rebuilt in Tableau

Several Power BI report features have no button of the same name in Tableau. This page lists the ones this dashboard reproduces, how each was built, and the ones left out.

| Power BI feature | What it does there | Tableau version in this dashboard |
|---|---|---|
| Report page tooltips | A small report page appears on hover | **Viz in Tooltip.** Hovering a country (map or ranking) shows that country's deaths per year; hovering a group in the dot plot shows the group's own trend. The tooltip text holds `<Sheet name="Country Trend" maxwidth="320" maxheight="160" filter="<All Fields>">`, so the mini chart is filtered to the hovered mark and to the current region and years. |
| Drillthrough | Right-click a value to open a detail page filtered to it | **Peek charts that open their full chart.** Each Overview KPI and each Data at a glance item has a mini chart. A transparent navigation button lies over it, and its hover text names the destination ("See where these deaths happened"). A Go to Sheet action written in XML loaded but had no target in Tableau 2026.1, so the button is the reliable route. |
| Field parameters | Let the viewer swap the measure a visual uses | **A Rank by switch.** A parameter (`Rank by`) holds Deaths, Attacks or Wounded. A row of buttons sets it with a parameter action, and one calculated measure (`CASE [Rank by] ...`) drives the bar length, the sort, the Top N and the map's circle size. |
| Sync slicers | One slicer filters several pages | **Shared parameters.** Region and year range are parameters, so a choice on Where also applies on How and Who. They reach the charts through one context filter (`In scope`), which also keeps every Top N ranking inside the selection. |
| Smart narrative | Generated text that describes the visual | **Calculated headlines and notes.** Each page's headline, the Overview year note and the peak note are string calculations that rebuild the sentence from the current selection. |
| Conditional formatting | Colour a value by a rule | **Change badges and rule-based colour.** KPI badges show ▲ in red when a picked year rose on the year before and ▼ in pale grey when it fell. The deadliest year in view is always the red bar. |
| Button slicer | A slicer drawn as a row of buttons | **Segmented track.** The options sit on one dark track. Each is a bar labelled with its name. Inactive bars are the track's colour and the active bar is red. Clicking it sets a parameter. The label is a fixed field: a label that changed with the selection made the clicked bar a new mark, and Tableau then dropped its label. |
| Constant line | A labelled horizontal line at a set value | **Reference band.** The deaths-per-year chart shades everything below the 2000 to 2011 average, and the note above it states the value. A line with a label crossed the bar labels. The value is a calculation (`{ FIXED : SUM(IF [iyear] <= 2011 ...) } / 12`), so it follows the region filter. |
| Conditional titles (fx) | A visual title computed from the current filters | **Dynamic chart titles.** The deaths-per-year, map and scatter titles end with the selected region, read from the `Region pick` parameter. |
| Interactive legend | Click a legend entry to filter | **Legend as a control.** The Overview share chart's legend is its own sheet; clicking an entry sets the region for every page. |
| Analytics pane trend line | A fitted line with its equation in the tooltip | **Fitted lines on a second axis.** Tableau's own trend line extended past its segment, so the fit is computed as data (closed-form least squares in an LOD calculation) and drawn on a folded, synchronized axis. |
| Small multiples | One chart repeated per category | **Mini charts in KPI tiles.** Each KPI tile on Where and How carries its own yearly chart for the current selection. |
| Bookmarks | Save and restore a report state | **The All buttons** reset region and years in one click. Tableau Public viewers can also use the toolbar's Revert. Saving a custom view needs Tableau Server or Cloud, so it is not offered. |

## Not reproduced

- **Decomposition tree and key influencers.** Tableau has no equivalent visual. A drill path (region, then country, then group) would come closest, but it would repeat what the Where and Who pages already show.
- **Q&A (natural-language questions).** Tableau's Ask Data has been retired, and Tableau Public has no replacement.

## Sources

- Microsoft Learn, [Show more with tooltips](https://learn.microsoft.com/en-us/training/modules/power-bi-tableau-visuals/4-tooltips) and [Visual tooltips in Power BI](https://learn.microsoft.com/en-us/power-bi/desktop-custom-tooltips)
- Microsoft Learn, [Drillthrough in Power BI reports](https://learn.microsoft.com/en-us/power-bi/create-reports/desktop-drillthrough)
- The Data School, [Why Tableau parameters don't translate directly to Power BI](https://www.thedataschool.co.uk/zainul-abedin-natha/power-bi-migration-part-3-why-tableau-parameters-dont-translate-directly-to-power-bi/)
- Tabular Editor, [KPI card best practices](https://tabulareditor.com/blog/kpi-card-best-practices-dashboard-design)
- Domo, [Sparkline charts](https://www.domo.com/learn/charts/sparkline-chart)
