"""Write notebooks/gtd_processing_and_eda.ipynb from the cells below.

Keeping the notebook as code makes its history readable in git. Run:
    python notebooks/make_notebook.py
    jupyter nbconvert --to notebook --execute --inplace notebooks/gtd_processing_and_eda.ipynb
"""
from pathlib import Path

import nbformat as nbf

md = nbf.v4.new_markdown_cell
code = nbf.v4.new_code_cell

cells = [
    md("""# Global Terrorism Database, 2000 to 2020: processing, profiling and checks

This notebook prepares the data behind the Tableau dashboard and checks every figure the dashboard quotes.

1. Load the June 2022 GTD release and keep the fields the dashboard uses.
2. Profile data quality: missing values, cardinality, coded zeros and doubtful events.
3. Clean: keep events from 2000 on, count missing deaths and wounded as 0, export for Tableau.
4. Explore the patterns each dashboard page shows.
5. Fit the trend lines the dashboard draws, before and after each peak.
6. Test how much the missing death counts could change the totals.
7. Compare countries per person, using World Bank population.
8. Assert every number used in a title, card, callout or note.

The raw file is not in this repository because the GTD terms of use do not allow redistribution. Request it from START (see `data/README.md`) and put it in `data/`, or point `GTD_XLSX` at it."""),
    code("""import os
from pathlib import Path

import pandas as pd

pd.set_option("display.width", 120)
pd.set_option("display.max_columns", 20)

DATA = Path(os.environ.get("GTD_XLSX", "../data/globalterrorismdb_0522dist.xlsx"))
OUT = Path(os.environ.get("GTD_OUT", "../data/gtd_cleaned_for_tableau.csv"))
print(DATA.name, DATA.exists())"""),
    md("## 1. Load"),
    code("""raw = pd.read_excel(DATA)
print(f"{len(raw):,} events, {raw.shape[1]} columns, years {raw.iyear.min()} to {raw.iyear.max()}")"""),
    code("""KEEP = ["iyear", "imonth", "iday", "country_txt", "region_txt", "provstate", "city", "latitude", "longitude",
        "attacktype1_txt", "targtype1_txt", "gname", "weaptype1_txt", "nkill", "nwound"]
PROFILE_ONLY = ["eventid", "doubtterr"]
df = raw[KEEP + PROFILE_ONLY].copy()
print(f"kept {len(KEEP)} of {raw.shape[1]} columns for the dashboard, plus {PROFILE_ONLY} for profiling")"""),
    md("""## 2. Data quality profile

Missing values and cardinality are measured on the years the dashboard covers (2000 to 2020). The GTD codes an unknown month or day as 0 rather than leaving it blank, so those are counted separately."""),
    code("""scope = df[df.iyear >= 2000]
profile = pd.DataFrame({
    "dtype": scope[KEEP].dtypes.astype(str),
    "distinct": scope[KEEP].nunique(),
    "missing_pct": (scope[KEEP].isna().mean() * 100).round(2),
}).sort_values("distinct")
profile"""),
    code("""print(f"month coded 0 (unknown): {(scope.imonth == 0).mean():.2%}")
print(f"day coded 0 (unknown):   {(scope.iday == 0).mean():.2%}")
print(f"doubtful terrorism (doubtterr = 1): {(scope.doubtterr == 1).mean():.2%}")
print(f"perpetrator 'Unknown': {(scope.gname == 'Unknown').mean():.2%} of events")
print(f"events with a missing death count: {scope.nkill.isna().mean():.2%}")
print(f"events with a missing wounded count: {scope.nwound.isna().mean():.2%}")"""),
    md("""**Cardinality.** Region (12), attack type (9), weapon (12) and target type (22) are low-cardinality fields that work as colour or as a short ranked list. Country (171) works on a map or as a Top N list. Perpetrator group has 1,686 values with a long tail, so the dashboard shows the eight deadliest named groups and keeps the rest in the totals. City and province have thousands of values and are not used."""),
    code("""groups = scope.gname.value_counts()
print(f"groups: {groups.size:,}; groups with a single attack: {(groups == 1).sum():,}")
print(f"top 8 named groups' share of named-group deaths: "
      f"{scope[scope.gname != 'Unknown'].groupby('gname').nkill.sum().nlargest(8).sum() / scope[scope.gname != 'Unknown'].nkill.sum():.1%}")"""),
    md("""## 3. Cleaning decisions

- **Years.** Keep 2000 to 2020. The dashboard is about the post-2000 pattern, and GTD collection methods changed in the late 1990s, so earlier counts are less comparable.
- **Missing deaths and wounded.** Count them as 0 so Tableau can sum them. Totals are therefore lower bounds; the dashboard footer and Notes page say so.
- **Doubtful events.** Keep them (17.2% of events). Removing them would change totals and rankings, and the GTD's own default includes them.
- **No rows are dropped for missing values.** The course version's write-up said nulls were filtered; in fact only the year filter removes rows."""),
    code("""clean = df[df.iyear >= 2000].copy()
clean["nkill"] = clean.nkill.fillna(0)
clean["nwound"] = clean.nwound.fillna(0)
clean[KEEP].to_csv(OUT, index=False)
print(f"wrote {len(clean):,} rows to {OUT.name}")"""),
    md("## 4. Exploratory analysis, page by page"),
    code("""T = clean.nkill.sum()
year = clean.groupby("iyear").agg(attacks=("eventid", "size"), deaths=("nkill", "sum"), wounded=("nwound", "sum"))
year["deaths_per_attack"] = (year.deaths / year.attacks).round(2)
year.astype({"deaths": int, "wounded": int})"""),
    code("""BIG3 = ["Middle East & North Africa", "South Asia", "Sub-Saharan Africa"]
clean["rgroup"] = clean.region_txt.where(clean.region_txt.isin(BIG3), "Other regions")
share = clean.pivot_table(index="iyear", columns="rgroup", values="nkill", aggfunc="sum")
share = (share.div(share.sum(axis=1), axis=0) * 100).round(1)
share.loc[[2000, 2005, 2010, 2014, 2016, 2020]]"""),
    code("""country = clean.groupby("country_txt").nkill.sum().sort_values(ascending=False)
pd.DataFrame({"deaths": country.head(10).astype(int), "share_pct": (country.head(10) / T * 100).round(2)})"""),
    code("""attack = clean.groupby("attacktype1_txt").agg(attacks=("eventid", "size"), deaths=("nkill", "sum"))
attack["deaths_per_attack"] = (attack.deaths / attack.attacks).round(2)
attack["share_of_deaths_pct"] = (attack.deaths / T * 100).round(2)
attack.sort_values("deaths", ascending=False)"""),
    code("""wgroup = clean.weaptype1_txt.where(clean.weaptype1_txt.isin(["Explosives", "Firearms", "Unknown"]), "Other")
print((clean.groupby(wgroup).nkill.sum() / T * 100).round(1).sort_values(ascending=False))
print((clean.groupby("targtype1_txt").nkill.sum() / T * 100).round(2).sort_values(ascending=False).head(8))"""),
    code("""named = clean[clean.gname != "Unknown"]
g = named.groupby("gname").agg(attacks=("eventid", "size"), deaths=("nkill", "sum"))
g["deaths_per_attack"] = (g.deaths / g.attacks).round(2)
g.sort_values("deaths", ascending=False).head(8)"""),
    code("""unk_year = (clean.assign(u=clean.nkill.where(clean.gname == "Unknown", 0)).groupby("iyear")[["u", "nkill"]].sum())
(unk_year.u / unk_year.nkill * 100).round(1).rename("unattributed_deaths_pct")"""),
    md("""## 5. Trend lines

Two series get straight-line fits, one on each side of their peak. Each fit covers one side of a peak, because one line through a rise and a fall describes neither: an ordinary least squares fit of deaths on year for 2012 to 2020 has R² = 0.02.

- **Deaths per year.** One fit before the 2014 peak (2000 to 2013) and one after (2015 to 2020). The peak year is left out of both, as it is in the chart, where it has its own colour.
- **Share of deaths with no known perpetrator.** One fit up to its 2006 peak (2000 to 2006) and one after (2007 to 2020).

These are descriptive. With 6 to 14 yearly points and autocorrelated years, the intervals are rough guides, and the fits say nothing about causes or about years after 2020."""),
    code("""import statsmodels.api as sm

def trend(series, start, end):
    s = series.loc[start:end]
    m = sm.OLS(s.values, sm.add_constant(s.index.values.astype(float))).fit()
    lo, hi = m.conf_int()[1]
    return pd.Series({"from": start, "to": end, "years": len(s), "slope_per_year": m.params[1],
                      "ci_low": lo, "ci_high": hi, "r2": m.rsquared, "p": m.pvalues[1]})

unk_pct = unk_year.u / unk_year.nkill * 100
fits = pd.DataFrame({
    "deaths, before the 2014 peak": trend(year.deaths, 2000, 2013),
    "deaths, after the 2014 peak": trend(year.deaths, 2015, 2020),
    "deaths, 2012 to 2020 (one line through the peak)": trend(year.deaths, 2012, 2020),
    "unattributed share, to the 2006 peak (points)": trend(unk_pct, 2000, 2006),
    "unattributed share, after 2006 (points)": trend(unk_pct, 2007, 2020),
    "unattributed share, all years (points)": trend(unk_pct, 2000, 2020),
}).T
fits.round({"slope_per_year": 2, "ci_low": 2, "ci_high": 2, "r2": 2, "p": 4})"""),
    md("""The fits on each side of a peak are significant at the 5% level and explain 57% to 86% of the yearly variation. The single lines through a peak explain almost nothing (R² 0.02 and 0.15), which is why the fits are split. The dashboard does not draw these lines: they added clutter without changing what the charts already show, so they stay here as analysis."""),
    md("""## 6. Sensitivity: missing death counts

Death counts are missing for 4.6% of events, and the dashboard counts them as 0, which makes its totals lower bounds. This section fills the gaps with the median or the mean deaths of similar events (same attack type, then also region, then also country and year) to see how far the totals and the main findings could move."""),
    code("""base = scope.nkill.fillna(0)
rows = []
for label, keys in [("attack type", ["attacktype1_txt"]), ("attack type and region", ["attacktype1_txt", "region_txt"]),
                    ("attack type, country and year", ["attacktype1_txt", "country_txt", "iyear"])]:
    for stat in ("median", "mean"):
        filled = scope.nkill.fillna(scope.groupby(keys).nkill.transform(stat)).fillna(getattr(scope.nkill, stat)())
        rows.append({"filled with": f"{stat} by {label}", "total deaths": int(round(filled.sum())),
                     "change vs zero": f"{(filled.sum() / base.sum() - 1) * 100:+.1f}%"})
sens = pd.DataFrame(rows)
sens"""),
    code("""hi = scope.nkill.fillna(scope.groupby(["attacktype1_txt", "region_txt"]).nkill.transform("mean"))
hi_year = hi.groupby(scope.iyear).sum()
y2020 = scope.iyear == 2020
hi_share = hi[y2020 & scope.region_txt.isin(["South Asia", "Sub-Saharan Africa"])].sum() / hi[y2020].sum() * 100
missing_by_year = scope.nkill.isna().groupby(scope.iyear).mean().mul(100).round(1)
print(f"peak year with the mean fill by attack type and region: {hi_year.idxmax()}")
print(f"South Asia + Sub-Saharan Africa share of 2020 deaths with that fill: {hi_share:.1f}%")
print("share of events with no death count, by year (%):")
print(missing_by_year.to_dict())"""),
    md("""Filling the gaps raises total deaths by 1.8% to 9.2%, depending on the method. The 2014 peak and the shift to South Asia and Sub-Saharan Africa hold under every fill. Missing counts are rarer before 2012 (at most 3.1% of events a year) than after 2014 (5.6% to 8.0%), so counting them as 0 makes the decline after the peak look slightly steeper than it was."""),
    md("""## 7. Deaths per person

Large countries rank high on raw counts partly because of their size, so this section divides each country's deaths by its population (World Bank, `reference/worldbank_population_2000_2020.csv`) to give deaths per million people per year, 2000 to 2020. GTD names are matched to World Bank ISO codes. Five GTD entries (International, Serbia-Montenegro, Taiwan, Western Sahara, Yugoslavia) lack a World Bank code and hold 19 deaths between them, and the comparison keeps countries of at least 1 million people, where a handful of deaths cannot swing the rate."""),
    code("""pop = pd.read_csv(Path(os.environ.get("POP_CSV", "../reference/worldbank_population_2000_2020.csv")))
ISO = dict(zip(pop.wb_name, pop.iso3))
ISO.update({"Bahamas": "BHS", "Bosnia-Herzegovina": "BIH", "Czech Republic": "CZE", "Democratic Republic of the Congo": "COD",
            "East Timor": "TLS", "Egypt": "EGY", "Gambia": "GMB", "Hong Kong": "HKG", "Iran": "IRN", "Ivory Coast": "CIV",
            "Kyrgyzstan": "KGZ", "Laos": "LAO", "Macedonia": "MKD", "Republic of the Congo": "COG", "Russia": "RUS",
            "Somalia": "SOM", "South Korea": "KOR", "Swaziland": "SWZ", "Syria": "SYR", "Turkey": "TUR", "Venezuela": "VEN",
            "Vietnam": "VNM", "West Bank and Gaza Strip": "PSE", "Yemen": "YEM"})
clean["iso3"] = clean.country_txt.map(ISO)
unmatched = clean[clean.iso3.isna()]
print(f"unmatched: {sorted(unmatched.country_txt.unique())}, {int(unmatched.nkill.sum())} deaths")
person_years = pop.groupby("iso3").population.sum()
avg_pop = pop.groupby("iso3").population.mean()
by_c = clean.dropna(subset=["iso3"]).groupby("iso3").agg(country=("country_txt", "first"), deaths=("nkill", "sum"))
by_c["per_million_per_year"] = by_c.deaths / person_years.reindex(by_c.index) * 1e6
by_c = by_c[avg_pop.reindex(by_c.index) >= 1e6].dropna()
by_c["rank_by_deaths"] = by_c.deaths.rank(ascending=False, method="min").astype(int)
by_c["rank_per_person"] = by_c.per_million_per_year.rank(ascending=False, method="min").astype(int)
by_c.sort_values("per_million_per_year", ascending=False).head(12).round(1)"""),
    md("""Per person, Iraq and Afghanistan still lead, at about 119 and 110 deaths per million people a year. Somalia moves from 6th to 3rd, the Central African Republic from 24th to 5th and Libya from 20th to 7th. Nigeria falls from 3rd to 11th, and Pakistan and India, 4th and 8th on counts, drop out of the top twelve. The Where page shows both: its Total tab ranks where most deaths happened, and its Per million tab gives this table's risk per person."""),
    md("""## 8. Every figure the dashboard quotes

Each line below asserts one number used in a title, callout, card, headline or note. If the data or the cleaning changes, the cell fails and the text on the dashboard has to be updated."""),
    code("""d = year.deaths
checks = {
    "events": (len(clean), 139_872),
    "deaths": (int(T), 339_137),
    "wounded": (int(clean.nwound.sum()), 449_830),
    "countries": (clean.country_txt.nunique(), 171),
    "groups": (clean.gname.nunique(), 1_686),
    "deaths 2014 (peak)": (int(d[2014]), 44_648),
    "deaths 2013": (int(d[2013]), 22_279),
    "2014 vs 2011, more than fivefold": (d[2014] / d[2011] > 5, True),
    "avg deaths 2000-2011": (round(d.loc[2000:2011].mean(), -2), 7_400),
    "2020 vs 2019, % rise": (round((d[2020] / d[2019] - 1) * 100), 12),
    "ISIL deaths 2014": (int(clean[(clean.iyear == 2014) & (clean.gname.str.startswith("Islamic State of Iraq"))].nkill.sum()), 10_392),
    "Boko Haram deaths 2014": (int(clean[(clean.iyear == 2014) & (clean.gname == "Boko Haram")].nkill.sum()), 7_112),
    "ISIL + Boko Haram share of 2014, %": (round((10_392 + 7_112) / d[2014] * 100), 39),
    "SSA + South Asia share of 2020, %": (round(share.loc[2020, "Sub-Saharan Africa"] + share.loc[2020, "South Asia"]), 86),
    "MENA share 2016, %": (round(share.loc[2016, "Middle East & North Africa"]), 56),
    "MENA share 2020, %": (round(share.loc[2020, "Middle East & North Africa"]), 12),
    "SSA share 2020, %": (round(share.loc[2020, "Sub-Saharan Africa"]), 39),
    "South Asia share 2020, %": (share.loc[2020, "South Asia"], 46.5),
    "Iraq + Afghanistan share, %": (round(country.iloc[:2].sum() / T * 100), 44),
    "Iraq + Afghanistan deaths": (int(country.iloc[:2].sum()), 148_117),
    "top 10 countries share, %": (round(country.head(10).sum() / T * 100, 1), 78.5),
    "bombing share of deaths, %": (round(attack.loc["Bombing/Explosion", "share_of_deaths_pct"]), 43),
    "bombing share of attacks, %": (round(attack.loc["Bombing/Explosion", "attacks"] / len(clean) * 100), 49),
    "hijacking deaths per attack": (attack.loc["Hijacking", "deaths_per_attack"], 7.91),
    "bombing deaths per attack": (attack.loc["Bombing/Explosion", "deaths_per_attack"], 2.10),
    "explosives + firearms share, % (over 80)": ((clean[clean.weaptype1_txt.isin(["Explosives", "Firearms"])].nkill.sum() / T * 100) > 80, True),
    "private citizens share, % (a third)": (round(clean[clean.targtype1_txt == "Private Citizens & Property"].nkill.sum() / T * 100), 34),
    "unattributed deaths, %": (round(clean[clean.gname == "Unknown"].nkill.sum() / T * 100, 1), 25.8),
    "unattributed attacks, %": (round((clean.gname == "Unknown").mean() * 100, 1), 48.3),
    "four named groups' share, %": (round(g.deaths.nlargest(4).sum() / T * 100), 40),
    "ISIL peak year": (int(named[named.gname.str.startswith("Islamic State of Iraq")].groupby("iyear").nkill.sum().idxmax()), 2016),
    "Taliban peak year": (int(named[named.gname == "Taliban"].groupby("iyear").nkill.sum().idxmax()), 2020),
    "Boko Haram peak year": (int(named[named.gname == "Boko Haram"].groupby("iyear").nkill.sum().idxmax()), 2014),
    "unattributed share 2006, %": (round(unk_year.u[2006] / unk_year.nkill[2006] * 100), 67),
    "unattributed share 2020, %": (round(unk_year.u[2020] / unk_year.nkill[2020] * 100), 12),
    "missing deaths, % of events": (round(scope.nkill.isna().mean() * 100, 1), 4.6),
    "missing wounded, % of events": (round(scope.nwound.isna().mean() * 100, 1), 8.3),
    "doubtful events, %": (round((scope.doubtterr == 1).mean() * 100, 1), 17.2),
}
by_region = clean.pivot_table(index="rgroup", columns="iyear", values="nkill", aggfunc="sum")
checks["MENA 2016 to 2020, % fall"] = (round((1 - by_region.loc["Middle East & North Africa", 2020] / by_region.loc["Middle East & North Africa", 2016]) * 100), 87)
checks["South Asia 2016 to 2020, % rise (about a third)"] = (round((by_region.loc["South Asia", 2020] / by_region.loc["South Asia", 2016] - 1) * 100), 36)
checks["SSA 2016 to 2020, % rise (about a third)"] = (round((by_region.loc["Sub-Saharan Africa", 2020] / by_region.loc["Sub-Saharan Africa", 2016] - 1) * 100), 34)

c2014 = clean[clean.iyear == 2014].groupby("country_txt").nkill.sum().sort_values(ascending=False)
ssa = clean[clean.region_txt == "Sub-Saharan Africa"]
tshare = clean.groupby("targtype1_txt").nkill.sum() / T * 100
checks.update({
    "GTD columns in the release": (raw.shape[1], 135),
    "2014 deadliest countries": (list(c2014.index[:3]), ["Iraq", "Nigeria", "Afghanistan"]),
    "2014 Iraq / Nigeria / Afghanistan deaths": ([int(x) for x in c2014.iloc[:3]], [14_095, 7_775, 5_414]),
    "deaths fell every year 2015 to 2019": (bool((d.loc[2014:2019].diff().dropna() < 0).all()), True),
    "deaths 2019 / 2020": ((int(d[2019]), int(d[2020])), (20_412, 22_847)),
    "military / police share of deaths, %": ((round(tshare["Military"]), round(tshare["Police"])), (26, 15)),
    "hijackings / barricade incidents": ((int(attack.loc["Hijacking", "attacks"]), int(attack.loc["Hostage Taking (Barricade Incident)", "attacks"])), (414, 526)),
    "SSA: firearms deaths exceed explosives": (bool(ssa[ssa.weaptype1_txt == "Firearms"].nkill.sum() > ssa[ssa.weaptype1_txt == "Explosives"].nkill.sum()), True),
    "explosives + firearms share, %": (round(clean[clean.weaptype1_txt.isin(["Explosives", "Firearms"])].nkill.sum() / T * 100), 82),
})

checks.update({
    "deaths trend before the 2014 peak, per year": (round(fits.loc["deaths, before the 2014 peak", "slope_per_year"]), 902),
    "deaths trend after the 2014 peak, per year": (round(fits.loc["deaths, after the 2014 peak", "slope_per_year"]), -3_680),
    "unattributed trend to 2006, points per year": (round(fits.loc["unattributed share, to the 2006 peak (points)", "slope_per_year"], 1), 7.2),
    "unattributed trend after 2006, points per year": (round(fits.loc["unattributed share, after 2006 (points)", "slope_per_year"], 1), -3.8),
})

pct = lambda x: round(float(x.strip("%+")), 1)
checks.update({
    "missing-deaths fill, smallest change, %": (min(pct(v) for v in sens["change vs zero"]), 1.8),
    "missing-deaths fill, largest change, %": (max(pct(v) for v in sens["change vs zero"]), 9.2),
    "peak year holds under the mean fill": (int(hi_year.idxmax()), 2014),
    "unmatched deaths in the per-capita join": (int(unmatched.nkill.sum()), 19),
    "per-capita top three": (list(by_c.sort_values("per_million_per_year", ascending=False).country.head(3)), ["Iraq", "Afghanistan", "Somalia"]),
    "Iraq deaths per million a year": (round(by_c.loc["IRQ", "per_million_per_year"]), 119),
    "Central African Republic rank, counts / per person": ((int(by_c.loc["CAF", "rank_by_deaths"]), int(by_c.loc["CAF", "rank_per_person"])), (24, 5)),
})

failed = {k: v for k, v in checks.items() if v[0] != v[1]}
print(f"{len(checks) - len(failed)} of {len(checks)} figures match")
assert not failed, failed"""),
]

nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3"}})
out = Path(__file__).with_name("gtd_processing_and_eda.ipynb")
nbf.write(nb, out)
print("wrote", out)
