# Temporal Dynamics of Terrorism Casualties: Regional Concentration and Attack-Type Profiles

*Revised version of the course paper, December 2026. The original is [`Dashboard Project.pdf`](Dashboard%20Project.pdf). Every figure below is computed in [`notebooks/gtd_processing_and_eda.ipynb`](../notebooks/gtd_processing_and_eda.ipynb), and the corrections are listed at the end.*

## I. Dataset source

The Global Terrorism Database (GTD) is an open-source database of terrorist events worldwide from 1970 to 2020, maintained by the National Consortium for the Study of Terrorism and Responses to Terrorism (START) at the University of Maryland. This project uses the June 2022 release. From its 135 columns we keep 15: date (year, month, day), country, region, province, city, latitude, longitude, attack type, target type, perpetrator group, weapon type, deaths and wounded.

A Python script prepares the data for Tableau. It keeps events from 2000 onward (139,872 events) and counts missing death and wounded figures as 0, so the totals are lower bounds. Deaths are missing for 4.6% of events and wounded for 8.3%. No other rows are removed. Events the GTD codes as doubtful terrorism (17.3%) are kept.

## II. Central research question

How did deaths from terrorist attacks change between 2000 and 2020, and where did they occur? To answer this, the dashboard also asks which attack types, weapons and targets account for the deaths, and which groups were responsible.

## III. Intended audience

The dashboard is written for readers who need the main patterns quickly: policy and security analysts, NGO staff planning humanitarian work, and businesses assessing country risk. It shows which regions and countries carry the most deaths, how that changed over time, and which kinds of attacks cause them. Region and year controls let a reader narrow every page to the part of the world and the period they work on.

## IV. Key insights and findings

**Deaths peaked in 2014.** The dataset records 339,137 deaths from 2000 to 2020. Deaths averaged about 7,400 a year from 2000 to 2011, then rose more than fivefold to 44,648 in 2014. Two groups caused 39% of the 2014 deaths: the Islamic State of Iraq and the Levant (10,392) and Boko Haram (7,112).

**The toll then fell and shifted south.** Deaths declined each year to 20,412 in 2019, then rose 12% to 22,847 in 2020; the data end in 2020. The Middle East and North Africa held 56% of deaths in 2016 but 12% in 2020. Over the same period South Asia rose to 46.5% and Sub-Saharan Africa to 39%, so the two regions carried 86% of all deaths in 2020.

**Deaths are concentrated in a few countries.** Iraq (80,997) and Afghanistan (67,120) account for 44% of all deaths, and the ten deadliest countries for 78.5%.

**Bombings kill the most people in total; rarer attack types kill more per attack.** Bombings were 49% of attacks and 43% of deaths, at 2.10 deaths per attack. Armed assaults killed 3.15 per attack, and hijackings (7.91) and barricade incidents (7.76) killed the most per attack but were rare, with 414 and 526 events. Explosives and firearms together account for 82% of deaths. The pattern differs by region: in Sub-Saharan Africa, firearms account for more deaths than explosives.

**Private citizens are the largest group of victims.** Attacks on private citizens and property account for 34% of deaths, more than military (26%) or police (15%) targets.

**A quarter of deaths have no known perpetrator.** The GTD could not attribute 48.3% of attacks and 25.8% of deaths. Among named groups, the Taliban, ISIL, Boko Haram and Al-Shabaab caused 40% of all deaths, each with its own peak: Boko Haram in 2014, ISIL in 2016 and the Taliban in 2020.

## V. Limitations

Counting missing deaths as 0 understates totals. The GTD's death counts include perpetrators. Coverage depends on news reporting, which varies by country and year, and the unattributed share fell from 67% of deaths in 2006 to 12% in 2020, so comparisons of named groups across years partly reflect better attribution.

---

## Corrections to the original paper

| Original text | Correction | Basis |
|---|---|---|
| Null values "were filtered" | Missing deaths and wounded were set to 0; only the year filter removes rows | Original notebook: `fillna(0)`, then `iyear >= 2000` |
| Scope "from 2002 to 2020" | 2000 to 2020 | Same filter |
| Deaths decreased "until 2021" | Deaths fell to 2019 and rose 12% in 2020; the data end in 2020 | 20,412 in 2019, 22,847 in 2020 |
| Bombings "make up 42.62% of all recorded attacks" | 42.62% is bombings' share of deaths; bombings are 49.19% of attacks | Notebook, attack-type table |
| The 2014 peak was "linked to the preceding conflicts in Iraq and Afghanistan" | Iraq (14,095) and Nigeria (7,775) were the deadliest countries in 2014, ahead of Afghanistan (5,414); ISIL and Boko Haram caused 39% of that year's deaths | Country and group deaths in 2014 |
| Fatalities "more likely to come from private citizens" | Private citizens are the largest single target group, at 34% of deaths | Notebook, target table |
| "Middle East and South Asia regions" | These are two separate GTD regions | GTD region codes |
| "Highest number of attacks" | The ranking in the paper is by deaths, not attacks | Dashboard measures |
