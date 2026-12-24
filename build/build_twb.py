"""Build the GTD dashboard workbook (v6) from the original course workbook's data source.

Keeps the original datasource block (the packaged extract) and writes every
parameter, calculation, worksheet, dashboard, action and window from scratch.

Data model (one event-level table, 139,872 rows, 2000 to 2020):
  Parameters  Region pick, Start year, End year   -> context filter "In scope"
              Year pick, Year shown                -> Overview totals and year note
  The context filter runs before every Top N, so rankings are computed inside
  the chosen region and years. Filter and highlight actions let one chart on a
  page filter or highlight the others and the page's totals.

Usage: python build_twb.py <original.twb> <output.twb>
"""
import re
import sys
import uuid
from xml.sax.saxutils import escape

SRC, OUT = sys.argv[1], sys.argv[2]
DS = "federated.0la7ii01rlavdj1fmoptl110mgde"
OBJ = "gtd_cleaned_for_tableau.csv_9A8CBEF6E2D849B2A48290845157AF74"
CNT = f"[__tableau_internal_object_id__].[cnt:{OBJ}:qk]"

# ---------- palette and type ----------
PAPER, CARD, INK, MUTED, GREY = "#121212", "#1b1b1a", "#f2efe9", "#8c8a85", "#55534f"
ACCENT, HIGH, PALE, MID, RULE, DIM = "#d7263d", "#f2a07b", "#d8d4cc", "#6e6c68", "#2a2a28", "#34332f"
TT_INK, TT_MUTED = "#1a1a1a", "#6b6966"
FONT, FONT_B, FONT_X = "Tableau Book", "Tableau Semibold", "Tableau Bold"
W_PX, H_PX = 1400, 960
ISIL = "Islamic State of Iraq and the Levant (ISIL)"
DOWN, UP, LEFT = "\u25bc", "\u25b2", "\u25c0 "

# ---------- grid: one outer margin, one gutter, one card padding ----------
M, G, P = 40, 24, 20
RAIL_X, RAIL_W, RAIL_H, SLOT, TOP = M, 68, 440, 64, 16
RAIL_Y = (H_PX - RAIL_H) // 2
X0 = RAIL_X + RAIL_W + G
X1 = W_PX - M
CW = X1 - X0
Y_TITLE, Y_DEK, Y_BAR, Y_BODY = M - 6, 100, 146, 226
Y_END = H_PX - M - 40
Y_FOOT = H_PX - M - 16


def f(name):
    return f"[{DS}].[{name}]"


def uid():
    return "{" + str(uuid.uuid4()).upper() + "}"


def q(s):
    return f"&quot;{s}&quot;"


def fmt_int(e):
    """Tableau formula that writes a whole number below 1,000,000 with a thousands comma."""
    return (f"(IF ({e}) >= 1000 THEN STR(INT(({e}) / 1000)) + {q(',')} + RIGHT({q('00')} + STR(INT({e}) % 1000), 3) "
            f"ELSE STR(INT({e})) END)")


# ---------- parameters ----------
PARAMS = {
    "Region pick": ("string", "nominal", q("All regions")),
    "Start year": ("integer", "quantitative", "2000"),
    "End year": ("integer", "quantitative", "2020"),
    "Year pick": ("integer", "quantitative", "0"),
    "Year shown": ("string", "nominal", q("2000 to 2020")),
    "Rank by": ("string", "nominal", q("Deaths")),
}
PR = {k: f"[Parameters].[{k}]" for k in PARAMS}


def param_col(name):
    dt, ty, val = PARAMS[name]
    return (f"<column caption='{name}' datatype='{dt}' name='[{name}]' param-domain-type='any' role='measure' "
            f"type='{ty}' value='{val}'><calculation class='tableau' formula='{val}' /></column>")


# ---------- columns ----------
COLS = {
    "iyear": "<column caption='Year' datatype='integer' name='[iyear]' role='dimension' type='ordinal' />",
    "nkill": "<column caption='Deaths' datatype='real' name='[nkill]' role='measure' type='quantitative' />",
    "nwound": "<column caption='Wounded' datatype='real' name='[nwound]' role='measure' type='quantitative' />",
    "region": "<column caption='Region' datatype='string' name='[region_txt]' role='dimension' type='nominal' />",
    "country": "<column caption='Country' datatype='string' name='[country_txt]' role='dimension' semantic-role='[Country].[ISO3166_2]' type='nominal' />",
    "attack": "<column caption='Attack type' datatype='string' name='[attacktype1_txt]' role='dimension' type='nominal' />",
    "target": "<column caption='Target' datatype='string' name='[targtype1_txt]' role='dimension' type='nominal' />",
    "gname": "<column caption='Perpetrator group' datatype='string' name='[gname]' role='dimension' type='nominal' />",
    "weapon": "<column caption='Weapon' datatype='string' name='[weaptype1_txt]' role='dimension' type='nominal' />",
    "obj": f"<column caption='Attacks' datatype='table' name='[__tableau_internal_object_id__].[{OBJ}]' role='measure' type='quantitative' />",
}
INST = {
    "year": "<column-instance column='[iyear]' derivation='None' name='[none:iyear:ok]' pivot='key' type='ordinal' />",
    "yearq": "<column-instance column='[iyear]' derivation='None' name='[none:iyear:qk]' pivot='key' type='quantitative' />",
    "sumk": "<column-instance column='[nkill]' derivation='Sum' name='[sum:nkill:qk]' pivot='key' type='quantitative' />",
    "sumw": "<column-instance column='[nwound]' derivation='Sum' name='[sum:nwound:qk]' pivot='key' type='quantitative' />",
    "region": "<column-instance column='[region_txt]' derivation='None' name='[none:region_txt:nk]' pivot='key' type='nominal' />",
    "country": "<column-instance column='[country_txt]' derivation='None' name='[none:country_txt:nk]' pivot='key' type='nominal' />",
    "attack": "<column-instance column='[attacktype1_txt]' derivation='None' name='[none:attacktype1_txt:nk]' pivot='key' type='nominal' />",
    "target": "<column-instance column='[targtype1_txt]' derivation='None' name='[none:targtype1_txt:nk]' pivot='key' type='nominal' />",
    "gname": "<column-instance column='[gname]' derivation='None' name='[none:gname:nk]' pivot='key' type='nominal' />",
    "weapon": "<column-instance column='[weaptype1_txt]' derivation='None' name='[none:weaptype1_txt:nk]' pivot='key' type='nominal' />",
    "cnt": f"<column-instance column='[__tableau_internal_object_id__].[{OBJ}]' derivation='Count' name='{CNT}' pivot='key' type='quantitative' />",
}

# ---------- calculations ----------
C = {}


def calc(key, caption, dt, role, formula, fmt=None, needs=(), uses=()):
    C[key] = dict(caption=caption, dt=dt, role=role, formula=formula, fmt=fmt, needs=list(needs), uses=list(uses))


cid = lambda k: f"Calculation_rb_{k}"
cref = lambda k: f"[{cid(k)}]"
ALLR = q("All regions")
TOTAL = "MIN({ FIXED : SUM([nkill]) })"      # total inside the context filter (region and years)
YP = PR["Year pick"]

calc("rgroup", "Region group", "string", "dimension",
     f"IF [region_txt] = {q('Middle East &amp; North Africa')} OR [region_txt] = {q('South Asia')} "
     f"OR [region_txt] = {q('Sub-Saharan Africa')} THEN [region_txt] ELSE {q('Other regions')} END", needs=["region"])
calc("inregion", "In selected region", "boolean", "dimension",
     f"{PR['Region pick']} = {ALLR} OR {cref('rgroup')} = {PR['Region pick']}", uses=["rgroup"])
calc("inyears", "In selected years", "boolean", "dimension",
     f"[iyear] >= {PR['Start year']} AND [iyear] <= {PR['End year']}", needs=["iyear"])
calc("inscope", "In scope", "boolean", "dimension", f"{cref('inregion')} AND {cref('inyears')}", uses=["inregion", "inyears"])
calc("rshort", "Region", "string", "dimension",
     f"CASE {cref('rgroup')} WHEN {q('Middle East &amp; North Africa')} THEN {q('Middle East')} ELSE {cref('rgroup')} END", uses=["rgroup"])
calc("pickstate", "Region pill state", "boolean", "dimension",
     f"{PR['Region pick']} != {ALLR} AND {cref('rgroup')} = {PR['Region pick']}", uses=["rgroup"])
calc("pickc", "Region picker colour", "string", "dimension",
     f"IF {PR['Region pick']} = {ALLR} OR {cref('rgroup')} = {PR['Region pick']} THEN {cref('rgroup')} ELSE {q('Not selected')} END",
     uses=["rgroup"])
calc("dpa", "Deaths per attack", "real", "measure", "SUM([nkill]) / COUNT([iyear])", "n#,##0.00", needs=["nkill", "iyear"])
calc("civ", "Private citizens", "boolean", "dimension", f"[targtype1_txt] = {q('Private Citizens &amp; Property')}", needs=["target"])
calc("bomb", "Bombing", "boolean", "dimension", f"[attacktype1_txt] = {q('Bombing/Explosion')}", needs=["attack"])
calc("wgroup", "Weapon group", "string", "dimension",
     f"IF [weaptype1_txt] = {q('Explosives')} OR [weaptype1_txt] = {q('Firearms')} OR [weaptype1_txt] = {q('Unknown')} "
     f"THEN [weaptype1_txt] ELSE {q('Other')} END", needs=["weapon"])
calc("wshare", "Share of deaths", "real", "measure",
     f"SUM([nkill]) / MIN({{ EXCLUDE {cref('wgroup')} : SUM([nkill]) }})", "p0%", needs=["nkill"], uses=["wgroup"])
calc("share", "Share of the year's deaths", "real", "measure", "SUM([nkill]) / MIN({ FIXED [iyear] : SUM([nkill]) })", "p0%",
     needs=["nkill", "iyear"])
calc("top4", "Four deadliest groups", "boolean", "dimension",
     f"[gname] = {q('Taliban')} OR [gname] = {q(ISIL)} OR [gname] = {q('Boko Haram')} OR [gname] = {q('Al-Shabaab')}", needs=["gname"])
calc("unk", "Unattributed deaths", "real", "measure",
     f"SUM(IF [gname] = {q('Unknown')} THEN [nkill] ELSE 0 END) / SUM([nkill])", "p0%", needs=["nkill", "gname"])
calc("unka", "Unattributed attacks", "real", "measure",
     f"SUM(IF [gname] = {q('Unknown')} THEN 1 ELSE 0 END) / COUNT([iyear])", "p0.0%", needs=["gname", "iyear"])
calc("alabel", "Attack label", "string", "dimension",
     f"CASE [attacktype1_txt] WHEN {q('Bombing/Explosion')} THEN {q('Bombing')} WHEN {q('Armed Assault')} THEN {q('Armed assault')} "
     f"WHEN {q('Hostage Taking (Kidnapping)')} THEN {q('Kidnapping')} WHEN {q('Facility/Infrastructure Attack')} THEN {q('Facility attack')} "
     f"WHEN {q('Unarmed Assault')} THEN {q('Unarmed assault')} WHEN {q('Hijacking')} THEN {q('Hijacking')} "
     f"WHEN {q('Hostage Taking (Barricade Incident)')} THEN {q('Barricade')} ELSE [attacktype1_txt] END", needs=["attack"])
calc("kd", "Deaths (picked year)", "real", "measure", f"SUM(IF {YP} = 0 OR [iyear] = {YP} THEN [nkill] END)", "n#,##0", needs=["nkill", "iyear"])
calc("ka", "Attacks (picked year)", "integer", "measure", f"SUM(IF {YP} = 0 OR [iyear] = {YP} THEN 1 END)", "n#,##0", needs=["iyear"])
calc("kw", "Wounded (picked year)", "real", "measure", f"SUM(IF {YP} = 0 OR [iyear] = {YP} THEN [nwound] END)", "n#,##0", needs=["nwound", "iyear"])
calc("kdpa", "Deaths per attack (picked year)", "real", "measure", f"{cref('kd')} / {cref('ka')}", "n#,##0.00", uses=["kd", "ka"])
YEARMAX = "{ FIXED : MAX({ FIXED [iyear] : SUM([nkill]) }) }"
calc("pnote", "Peak note", "string", "measure",
     f"{q('Deadliest year in this view: ')} + STR(MAX(IF {{ FIXED [iyear] : SUM([nkill]) }} = {YEARMAX} THEN [iyear] END)) + {q(', with ')} + "
     f"{fmt_int('MAX({ FIXED [iyear] : SUM([nkill]) })')} + {q(' deaths. From 2000 to 2011 the average was ')} + "
     f"{fmt_int('SUM(IF [iyear] <= 2011 THEN [nkill] END) / 12')} + {q(' a year.')}", needs=["iyear", "nkill"])
PREVK = {"kd": f"SUM(IF [iyear] = {YP} - 1 THEN [nkill] END)", "ka": f"SUM(IF [iyear] = {YP} - 1 THEN 1 END)",
         "kw": f"SUM(IF [iyear] = {YP} - 1 THEN [nwound] END)"}
for k_, pv in list(PREVK.items()) + [("kdpa", None)]:
    prev_expr = pv if pv else f"(({PREVK['kd']}) / ({PREVK['ka']}))"
    calc(f"{k_}_prev", f"{k_} previous year", "real", "measure", prev_expr, needs=["iyear", "nkill", "nwound"])
    cur, prv = cref(k_), cref(f"{k_}_prev")
    calc(f"{k_}_up", f"{k_} rise", "string", "measure",
         f"IF {YP} > 2000 AND {cur} >= {prv} THEN {q('\u25b2 ')} + STR(INT(ROUND(({cur} / {prv} - 1) * 100))) + {q('% vs ')} + STR({YP} - 1) END",
         uses=[k_, f"{k_}_prev"])
    calc(f"{k_}_dn", f"{k_} fall", "string", "measure",
         f"IF {YP} > 2000 AND {cur} < {prv} THEN {q('\u25bc ')} + STR(INT(ROUND((1 - {cur} / {prv}) * 100))) + {q('% vs ')} + STR({YP} - 1) END",
         uses=[k_, f"{k_}_prev"])
    calc(f"{k_}_nt", f"{k_} note", "string", "measure",
         f"IF COUNT([iyear]) > 0 AND {YP} = 0 THEN {q('2000 to 2020')} ELSEIF COUNT([iyear]) > 0 AND {YP} = 2000 THEN {q('first year in the data')} END", needs=["iyear"])

PEAKYR = f"{{ FIXED : MAX(IF {{ FIXED [iyear] : SUM([nkill]) }} = {YEARMAX} THEN [iyear] END) }}"
YMIN, YMAXX = "{ FIXED : MIN([iyear]) }", "{ FIXED : MAX([iyear]) }"


def ols_slope(a, b, cond, ysum_xy, ysum_y):
    """Slope of y on year over the years a..b (aggregate expressions), from row sums: n*Sxy - Sx*Sy over n*Sxx - Sx^2."""
    n = f"(MIN({b}) - MIN({a}) + 1)"
    sx = f"({n} * (MIN({a}) + MIN({b})) / 2)"
    sxx = f"((MIN({b}) * (MIN({b}) + 1) * (2 * MIN({b}) + 1) - (MIN({a}) - 1) * MIN({a}) * (2 * MIN({a}) - 1)) / 6)"
    return (f"(({n} * SUM(IF {cond} THEN {ysum_xy} END) - {sx} * SUM(IF {cond} THEN {ysum_y} END)) / ({n} * {sxx} - {sx} * {sx}))")


def signed(e, dec=0, unit=""):
    v = f"({e})"
    num = fmt_int(f"ABS({v})") if dec == 0 else f"STR(ROUND(ABS({v}), {dec}))"
    return f"(IF {v} >= 0 THEN {q('+')} ELSE {q('\u2212')} END) + {num}"


def ols_fit(a, b, cond, yxy, yy):
    """Fitted value at [iyear] for the segment a..b (row-level LOD expressions); NULL outside the segment."""
    n = f"(({b}) - ({a}) + 1)"
    sx = f"({n} * (({a}) + ({b})) / 2)"
    sxx = f"((({b}) * (({b}) + 1) * (2 * ({b}) + 1) - (({a}) - 1) * ({a}) * (2 * ({a}) - 1)) / 6)"
    sxy, sy = f"{{ FIXED : SUM(IF {cond} THEN {yxy} END) }}", f"{{ FIXED : SUM(IF {cond} THEN {yy} END) }}"
    slope = f"(({n} * {sxy} - {sx} * {sy}) / ({n} * {sxx} - {sx} * {sx}))"
    return f"(IF {cond} THEN {sy} / {n} + {slope} * ([iyear] - {sx} / {n}) END)"


calc("barc", "Bar colour", "string", "dimension",
     f"IF {YP} != 0 AND [iyear] = {YP} THEN {q('Picked')} "
     f"ELSEIF {YP} = 0 AND {{ FIXED [iyear] : SUM([nkill]) }} = {YEARMAX} THEN {q('Peak')} "
     f"ELSEIF [iyear] <= {PEAKYR} THEN {q('Rising')} ELSE {q('Falling')} END", needs=["iyear"])
USH = f"({{ FIXED [iyear] : SUM(IF [gname] = {q('Unknown')} THEN [nkill] ELSE 0 END) / SUM([nkill]) }} * 100)"
UPK = f"{{ FIXED : MAX(IF {USH} = {{ FIXED : MAX({USH}) }} THEN [iyear] END) }}"
UW = "{ FIXED [iyear] : COUNT([iyear]) }"
calc("uper", "Unattributed trend side", "string", "dimension",
     f"IF [iyear] <= {UPK} THEN {q('Rising')} ELSE {q('Falling')} END", needs=["iyear", "nkill", "gname"])
calc("unote", "Unattributed trend note", "string", "measure",
     f"{q('Fit: ')} + {signed(ols_slope(YMIN, UPK, '[iyear] <= ' + UPK, '[iyear] * ' + USH + ' / ' + UW, USH + ' / ' + UW), 1)} + "
     f"{q(' points a year to ')} + STR(MIN({UPK})) + {q(', ')} + "
     f"{signed(ols_slope(UPK + ' + 1', YMAXX, '[iyear] > ' + UPK, '[iyear] * ' + USH + ' / ' + UW, USH + ' / ' + UW), 1)} + {q(' after (lines).')}",
     needs=["iyear", "nkill", "gname"])
calc("blab", "Bar label", "real", "measure",
     f"IF ATTR({cref('barc')}) = {q('Peak')} OR ATTR({cref('barc')}) = {q('Picked')} OR MIN([iyear]) = MIN({YMAXX}) THEN SUM([nkill]) END",
     "n#,##0", needs=["iyear", "nkill"], uses=["barc"])
calc("fitc", "Fit line colour", "string", "dimension", q("Fit"), needs=["iyear"])
calc("datac", "Data colour", "string", "dimension", q("Data"), needs=["iyear"])
calc("dside", "Side of the deaths peak", "string", "dimension",
     f"IF [iyear] < {PEAKYR} THEN {q('Before')} ELSEIF [iyear] > {PEAKYR} THEN {q('After')} ELSE {q('Peak')} END", needs=["iyear", "nkill"])
calc("dfit", "Fitted deaths", "real", "measure",
     "MIN(IFNULL(" + ols_fit(YMIN, PEAKYR + " - 1", "[iyear] < " + PEAKYR, "[iyear] * [nkill]", "[nkill]") + ", "
     + ols_fit(PEAKYR + " + 1", YMAXX, "[iyear] > " + PEAKYR, "[iyear] * [nkill]", "[nkill]") + "))", "n#,##0", needs=["iyear", "nkill"])
calc("ufit", "Fitted unattributed share", "real", "measure",
     "MIN(IFNULL(" + ols_fit(YMIN, UPK, "[iyear] <= " + UPK, f"[iyear] * {USH} / {UW}", f"{USH} / {UW}") + ", "
     + ols_fit(UPK + " + 1", YMAXX, "[iyear] > " + UPK, f"[iyear] * {USH} / {UW}", f"{USH} / {UW}") + ")) / 100", "p0%",
     needs=["iyear", "nkill", "gname"])
calc("arrow", "Picked marker", "string", "dimension", f"IF [iyear] = {YP} THEN {q(DOWN)} ELSE {q('')} END", needs=["iyear"])
calc("allr", "All regions value", "string", "dimension", ALLR, needs=["iyear"])
calc("allsel", "All regions shown", "boolean", "dimension", f"{PR['Region pick']} = {ALLR}", needs=["iyear"])
calc("ovsel", "A region is focused", "boolean", "dimension", f"{PR['Region pick']} != {ALLR}", needs=["iyear"])
calc("ymin", "First year in data", "integer", "measure", "MIN([iyear])", needs=["iyear"])
calc("ymax", "Last year in data", "integer", "measure", "MAX([iyear])", needs=["iyear"])
calc("ally", "All years value", "string", "dimension", q("All years"), needs=["iyear"])
calc("allysel", "All years shown", "boolean", "dimension", f"{PR['Start year']} = 2000 AND {PR['End year']} = 2020", needs=["iyear"])
calc("ystr", "Year text", "string", "dimension", "STR([iyear])", needs=["iyear"])
calc("yrange", "Year range", "string", "measure",
     f"IF MIN(1) = 1 THEN STR({PR['Start year']}) + {q(' to ')} + STR({PR['End year']}) END", needs=["iyear"])
CUR = f"SUM(IF [iyear] = {YP} THEN [nkill] END)"
PREV = f"SUM(IF [iyear] = {YP} - 1 THEN [nkill] END)"
AVG0011 = "MIN({ FIXED : SUM(IF [iyear] <= 2011 THEN [nkill] END) }) / 12"
PEAKV = "MAX({ FIXED [iyear] : SUM([nkill]) })"
calc("avg0011", "2000 to 2011 average", "real", "measure", AVG0011, "n#,##0", needs=["iyear", "nkill"])
calc("rcall", "Region deaths callout", "string", "measure", f"{fmt_int('SUM([nkill])')} + {q(' deaths')}", needs=["nkill"])
calc("yshown", "Years shown callout", "string", "measure",
     f"IF MIN(1) = 1 THEN STR({PR['End year']} - {PR['Start year']} + 1) + {q(' of 21 years')} END", needs=["iyear"])
calc("lx", "Legend position", "real", "measure",
     f"MIN(CASE [region_txt] WHEN {q('Middle East &amp; North Africa')} THEN 0 WHEN {q('South Asia')} THEN 1.35 "
     f"WHEN {q('Sub-Saharan Africa')} THEN 2.65 ELSE 4.55 END)", needs=["region"])
calc("lshort", "Legend label", "string", "dimension",
     f"CASE {cref('rgroup')} WHEN {q('Middle East &amp; North Africa')} THEN {q('Middle East')} WHEN {q('Other regions')} THEN {q('Other')} ELSE {cref('rgroup')} END", uses=["rgroup"])
calc("d16", "Deaths in 2016", "real", "measure", "SUM(IF [iyear] = 2016 THEN [nkill] END)", "n#,##0", needs=["iyear", "nkill"])
calc("d20", "Deaths in 2020", "real", "measure", "SUM(IF [iyear] = 2020 THEN [nkill] END)", "n#,##0", needs=["iyear", "nkill"])
calc("chg_up", "Change up", "string", "measure",
     f"IF {cref('d20')} >= {cref('d16')} THEN {q(UP + ' ')} + STR(INT(ROUND(({cref('d20')} / {cref('d16')} - 1) * 100))) + {q('%')} END", uses=["d16", "d20"])
calc("chg_dn", "Change down", "string", "measure",
     f"IF {cref('d20')} < {cref('d16')} THEN {q('\u25bc ')} + STR(INT(ROUND((1 - {cref('d20')} / {cref('d16')}) * 100))) + {q('%')} END", uses=["d16", "d20"])
calc("ynote", "Year note", "string", "measure",
     f"IF {YP} = 0 THEN {q('Peak: ')} + STR(MAX(IF {{ FIXED [iyear] : SUM([nkill]) }} = {YEARMAX} THEN [iyear] END)) + {q(', ')} + "
     f"{fmt_int(PEAKV)} + {q(' deaths, ')} + STR(ROUND({PEAKV} / ({AVG0011}), 1)) + {q('x the 2000 to 2011 average of ')} + {fmt_int(AVG0011)} + {q(' (shaded). Fit: ')} + "
     f"{signed(ols_slope(YMIN, PEAKYR + ' - 1', '[iyear] < ' + PEAKYR, '[iyear] * [nkill]', '[nkill]'))} + {q(' a year before, ')} + "
     f"{signed(ols_slope(PEAKYR + ' + 1', YMAXX, '[iyear] > ' + PEAKYR, '[iyear] * [nkill]', '[nkill]'))} + {q(' after (lines).')} "
     f"ELSE STR({YP}) + {q(': ')} + {fmt_int(CUR)} + {q(' deaths, ')} + "
     f"(IF {YP} = 2000 THEN {q('the first year in this data')} ELSE "
     f"(IF {CUR} >= {PREV} THEN {q('up ')} ELSE {q('down ')} END) + STR(INT(ROUND(ABS({CUR} / {PREV} - 1) * 100))) + {q('% on ')} + STR({YP} - 1) END) "
     f"+ {q(', and ')} + STR(ROUND({CUR} / SUM([nkill]) * 100, 1)) + {q('% of all deaths from 2000 to 2020.')} END",
     needs=["nkill", "iyear"])
PCT = f"STR(ROUND(SUM([nkill]) / {TOTAL} * 100, 1))"
calc("hl_where", "Where headline", "string", "measure",
     f"MIN([country_txt]) + {q(' leads this selection with ')} + {fmt_int('SUM([nkill])')} + "
     f"{q(' deaths, ')} + {PCT} + {q('% of the total.')}", needs=["country", "nkill"])
calc("hl_how", "How headline", "string", "measure",
     f"MIN([attacktype1_txt]) + {q(' leads this selection with ')} + {fmt_int('SUM([nkill])')} + "
     f"{q(' deaths (')} + {PCT} + {q('%), ')} + STR(ROUND(SUM([nkill]) / COUNT([iyear]), 1)) + {q(' per attack.')}",
     needs=["attack", "nkill", "iyear"])
calc("hl_who", "Who headline", "string", "measure",
     f"MIN([gname]) + {q(' leads this selection with ')} + {fmt_int('SUM([nkill])')} + "
     f"{q(' deaths, ')} + {PCT} + {q('% of the total.')}", needs=["gname", "nkill"])
calc("gsel", "Group shown", "string", "measure",
     f"IF COUNTD([gname]) > 1 THEN {q('All perpetrators')} ELSE MIN([gname]) END", needs=["gname"])
calc("yrs", "Years active", "integer", "measure", "COUNTD([iyear])", "n#,##0", needs=["iyear"])
calc("ctry", "Countries", "integer", "measure", "COUNTD([country_txt])", "n#,##0", needs=["country"])
calc("grp", "Active groups", "integer", "measure", f"COUNTD(IF [gname] != {q('Unknown')} THEN [gname] END)", "n#,##0", needs=["gname"])
calc("unkw", "Weapon unknown", "real", "measure", f"SUM(IF [weaptype1_txt] = {q('Unknown')} THEN 1 ELSE 0 END) / COUNT([iyear])", "p0%", needs=["weapon", "iyear"])
calc("unkat", "Attack type unknown", "real", "measure", f"SUM(IF [attacktype1_txt] = {q('Unknown')} THEN 1 ELSE 0 END) / COUNT([iyear])", "p0%", needs=["attack", "iyear"])
RB = PR["Rank by"]
calc("metric", "Ranked measure", "real", "measure",
     f"CASE {RB} WHEN {q('Attacks')} THEN COUNT([iyear]) WHEN {q('Wounded')} THEN SUM([nwound]) ELSE SUM([nkill]) END", "n#,##0",
     needs=["iyear", "nkill", "nwound"])
METRIC_EXPR = f"CASE {RB} WHEN {q('Attacks')} THEN COUNT([iyear]) WHEN {q('Wounded')} THEN SUM([nwound]) ELSE SUM([nkill]) END"
calc("one", "Pill height", "real", "measure", "MIN(1)", needs=["iyear"])
calc("mtext", "Ranked value text", "string", "measure",
     f"{fmt_int(METRIC_EXPR)} + {q(' ')} + LOWER({RB})", needs=["iyear", "nkill", "nwound"])
calc("gshort", "Group short name", "string", "dimension",
     f"IF LEN([gname]) > 32 AND CONTAINS([gname], {q('(')}) THEN SPLIT(SPLIT([gname], {q('(')}, 2), {q(')')}, 1) ELSE [gname] END", needs=["gname"])
calc("half", "Name column position", "real", "measure", "MIN(0)", needs=["iyear"])
TGROUPS = [("Private Citizens &amp; Property", "Private citizens"), ("Military", "Military"), ("Police", "Police"),
           ("Government (General)", "Government"), ("Business", "Business"), ("Religious Figures/Institutions", "Religious"),
           ("Terrorists/Non-State Militia", "Militias"), ("Transportation", "Transport"), ("Educational Institution", "Education")]
calc("tgroup", "Target group", "string", "dimension",
     "CASE [targtype1_txt] " + " ".join(f"WHEN {q(a)} THEN {q(b)}" for a, b in TGROUPS) + f" ELSE {q('Other targets')} END", needs=["target"])
calc("tsh_a", "Share of attacks", "real", "measure", f"COUNT([iyear]) / MIN({{ EXCLUDE {cref('tgroup')} : COUNT([iyear]) }})", "p0%",
     needs=["iyear"], uses=["tgroup"])
calc("tdead", "Deadlier than its share of attacks", "string", "measure",
     f"IF {cref('tsh_d')} > {cref('tsh_a')} THEN {q('Deadlier')} ELSE {q('Less deadly')} END", uses=["tsh_a", "tsh_d"])
calc("tsh_d", "Share of deaths", "real", "measure", f"SUM([nkill]) / MIN({{ EXCLUDE {cref('tgroup')} : SUM([nkill]) }})", "p0%",
     needs=["nkill"], uses=["tgroup"])
calc("rankopt", "Rank option", "string", "dimension",
     f"CASE {cref('rgroup')} WHEN {q('South Asia')} THEN {q('Deaths')} WHEN {q('Sub-Saharan Africa')} THEN {q('Attacks')} "
     f"WHEN {q('Other regions')} THEN {q('Wounded')} END", uses=["rgroup"])
calc("ranksel", "Rank option selected", "boolean", "dimension", f"{cref('rankopt')} = {RB}", uses=["rankopt"])
calc("rankline", "Rank underline", "string", "dimension", f"IF {cref('rankopt')} = {RB} THEN {q('\u2501\u2501\u2501\u2501')} ELSE {q('')} END", uses=["rankopt"])
calc("rlabel", "Region strip label", "string", "dimension",
     f"CASE {cref('rgroup')} WHEN {q('Middle East &amp; North Africa')} THEN {q('Middle East')} ELSE {cref('rgroup')} END", uses=["rgroup"])
calc("peakmark", "Peak year marker", "string", "measure",
     f"IF SUM([nkill]) = MIN({{ FIXED [gname] : MAX({{ FIXED [gname], [iyear] : SUM([nkill]) }}) }}) THEN {q(UP)} ELSE {q('')} END",
     needs=["gname", "iyear", "nkill"])
calc("maplab", "Top country label", "string", "measure",
     f"IF SUM([nkill]) = MIN({{ FIXED : MAX({{ FIXED [country_txt] : SUM([nkill]) }}) }}) THEN {q(LEFT)} + MIN([country_txt]) ELSE {q('')} END",
     needs=["country", "nkill"])


def all_uses(keys):
    out, stack = [], list(keys)
    while stack:
        k = stack.pop()
        if k in out:
            continue
        out.append(k)
        stack += C[k]["uses"]
    return out


def calc_col(k):
    c = C[k]
    df = f" default-format='{c['fmt']}'" if c["fmt"] else ""
    ty = "quantitative" if c["role"] == "measure" and c["dt"] != "string" else "nominal"
    return (f"<column caption=\"{c['caption']}\" datatype='{c['dt']}'{df} name='{cref(k)}' role='{c['role']}' type='{ty}'>"
            f"<calculation class='tableau' formula='{c['formula'].replace('<', '&lt;')}' /></column>")


def ckind(k):
    return "nk" if C[k]["dt"] in ("string", "boolean") else "qk"


def calc_inst(k):
    c = C[k]
    if c["role"] == "measure":
        ty = "nominal" if ckind(k) == "nk" else "quantitative"
        return f"<column-instance column='{cref(k)}' derivation='User' name='[usr:{cid(k)}:{ckind(k)}]' pivot='key' type='{ty}' />"
    return f"<column-instance column='{cref(k)}' derivation='None' name='[none:{cid(k)}:nk]' pivot='key' type='nominal' />"


def R(k):
    return f(f"usr:{cid(k)}:{ckind(k)}") if C[k]["role"] == "measure" else f(f"none:{cid(k)}:nk")


def deps(cols, insts, calcs=()):
    ks = all_uses(calcs)
    cols = list(cols)
    for k in ks:
        for n in C[k]["needs"]:
            if n not in cols:
                cols.append(n)
    body = "".join(COLS[c] for c in cols) + "".join(calc_col(k) for k in ks)
    body += "".join(INST[i] for i in insts) + "".join(calc_inst(k) for k in calcs)
    out = f"<datasource-dependencies datasource='{DS}'>{body}</datasource-dependencies>"
    used = [p for p in PARAMS if any(PR[p] in C[k]["formula"] for k in ks)]
    if used:
        out += "<datasource-dependencies datasource='Parameters'>" + "".join(param_col(p) for p in used) + "</datasource-dependencies>"
    return out


def bool_filter(k, context=True):
    ctx = " context='true'" if context else ""
    return (f"<filter class='categorical' column='{R(k)}'{ctx}>"
            f"<groupfilter function='member' level='[none:{cid(k)}:nk]' member='true' "
            f"user:ui-domain='database' user:ui-enumeration='inclusive' user:ui-marker='enumerate' /></filter>")


SCOPE, REGION, YEARS = bool_filter("inscope"), bool_filter("inregion"), bool_filter("inyears")


def years_filter(*years):
    m = "".join(f"<groupfilter function='member' level='[none:iyear:ok]' member='{y}' />" for y in years)
    return (f"<filter class='categorical' column='{f('none:iyear:ok')}'><groupfilter function='union' user:ui-domain='database' "
            f"user:ui-enumeration='inclusive' user:ui-marker='enumerate'>{m}</groupfilter></filter>")


def topn(field_inst, level, n, expr="SUM([nkill])"):
    return (f"<filter class='categorical' column='{field_inst}'>"
            f"<groupfilter count='{n}' end='top' function='end' units='records' user:ui-marker='end' user:ui-top-by-field='true'>"
            f"<groupfilter direction='DESC' expression='{expr}' function='order' user:ui-marker='order'>"
            f"<groupfilter function='level-members' level='[{level}]' user:ui-enumeration='all' user:ui-marker='enumerate' />"
            f"</groupfilter></groupfilter></filter>")


BASE_STYLE = f"""
<style-rule element='worksheet'>
  <format attr='font-family' value='{FONT}' /><format attr='color' value='{MUTED}' /><format attr='font-size' value='9' />
  <format attr='display-field-labels' scope='cols' value='false' /><format attr='display-field-labels' scope='rows' value='false' />
</style-rule>
<style-rule element='header'><format attr='border-style' value='none' /></style-rule>
<style-rule element='table'><format attr='background-color' value='{CARD}' /></style-rule>
<style-rule element='gridline'><format attr='line-visibility' scope='cols' value='off' /><format attr='line-visibility' scope='rows' value='off' /></style-rule>
<style-rule element='zeroline'><format attr='line-visibility' value='off' /></style-rule>
<style-rule element='axis'><format attr='stroke-color' value='{CARD}' /><format attr='tick-color' value='{CARD}' /></style-rule>
<style-rule element='table-div'><format attr='line-visibility' scope='cols' value='off' /><format attr='line-visibility' scope='rows' value='off' /></style-rule>
<style-rule element='pane'><format attr='border-color' value='{CARD}' /></style-rule>
<style-rule element='refline'><format attr='line-visibility' value='off' /></style-rule>
"""


def run_(text, color=INK, size=12, font=FONT_B, align=None):
    a = f" fontalignment='{align}'" if align is not None else ""
    return f"<run{a} fontcolor='{color}' fontname='{font}' fontsize='{size}'>{text}</run>"


NL = "<run>Æ&#10;</run>"


def worksheet(name, view, style, pane, rows="", cols="", bg=CARD):
    base = BASE_STYLE if bg == CARD else BASE_STYLE.replace(CARD, bg)
    if "element='refline'" in style:
        base = base.replace("<style-rule element='refline'><format attr='line-visibility' value='off' /></style-rule>", "")
    pds = "<datasource name='Parameters' />" if "datasource='Parameters'" in view else ""
    return (f"<worksheet name='{name}'><table><view>"
            f"<datasources><datasource caption='gtd_cleaned_for_tableau' name='{DS}' />{pds}</datasources>"
            f"{view}<aggregation value='true' /></view>"
            f"<style>{base}{style}</style><panes>{pane}</panes>"
            f"<rows>{rows}</rows><cols>{cols}</cols></table>"
            f"<simple-id uuid='{uid()}' /></worksheet>")


def colormap(field, pairs):
    maps = "".join(f"<map to='{c}'><bucket>{b}</bucket></map>" for b, c in pairs)
    return f"<style-rule element='mark'><encoding attr='color' field='{field}' type='palette'>{maps}</encoding></style-rule>"


def tt_run(text, bold=False, muted=False, size=10):
    b = " bold='true'" if bold else ""
    return f"<run{b} fontcolor='{TT_MUTED if muted else TT_INK}' fontname='{FONT_B if bold else FONT}' fontsize='{size}'>{text}</run>"


def tt_field(ref, bold=True, muted=False, size=10):
    return tt_run(f"<![CDATA[<{ref}>]]>", bold, muted, size)


TT_VAL = "#b3172b"
TB_BG = PAPER          # the filter toolbar sits on the page colour, outlined, so it reads as a control strip, not a card


def tooltip(*lines):
    """Line 1 names the mark; the bold fields on line 2 are its value, set larger and in red so they read first."""
    ls = [list(l) for l in lines]
    if len(ls) > 1:
        ls[1] = [r.replace(f"fontcolor='{TT_INK}'", f"fontcolor='{TT_VAL}'").replace("fontsize='10'", "fontsize='13'")
                 if "bold='true'" in r else r for r in ls[1]]
    return "<customized-tooltip show-buttons='false'><formatted-text>" + NL.join("".join(l) for l in ls) + "</formatted-text></customized-tooltip>"


def label_runs(runs):
    return f"<customized-label><formatted-text>{runs}</formatted-text></customized-label>"


def label(ref, color=MUTED, size=8):
    c = f" fontcolor='{color}'" if color else ""
    return label_runs(f"<run{c} fontsize='{size}'><![CDATA[<{ref}>]]></run>")


BOOL = [("true", ACCENT), ("false", GREY)]
REG = [(q("Middle East &amp; North Africa"), PALE), (q("Sub-Saharan Africa"), ACCENT), (q("South Asia"), HIGH), (q("Other regions"), GREY)]
WPN = [(q("Explosives"), ACCENT), (q("Firearms"), HIGH), (q("Unknown"), GREY), (q("Other"), MID)]
BARC = [(q("Peak"), ACCENT), (q("Picked"), ACCENT), (q("Other"), GREY), (q("Rising"), GREY), (q("Falling"), GREY)]
BARC_FIT = [(q("Peak"), PALE), (q("Picked"), PALE), (q("Other"), PALE), (q("Rising"), PALE), (q("Falling"), PALE)]
YRS = [("true", PALE), ("false", DIM)]


def ds_palette():
    enc = lambda k, pairs: (f"<encoding attr='color' field='[none:{cid(k)}:nk]' type='palette'>"
                            + "".join(f"<map to='{c}'><bucket>{b}</bucket></map>" for b, c in pairs) + "</encoding>")
    return ("<style><style-rule element='mark'>" + enc("civ", BOOL) + enc("bomb", BOOL) + enc("top4", BOOL)
            + enc("rgroup", REG) + enc("wgroup", WPN) + enc("pickc", REG + [(q("Not selected"), DIM)])
            + enc("barc", BARC) + enc("inyears", YRS)
            + "".join(enc(k_, [("true", ACCENT), ("false", "#262624")]) for k_ in ("allsel", "allysel", "pickstate", "ranksel", "ovsel"))
            + enc("uper", [(q("Rising"), PALE), (q("Falling"), PALE)])
            + enc("fitc", [(q("Fit"), PALE)]) + enc("datac", [(q("Data"), GREY)])
            + enc("dside", [(q("Before"), PALE), (q("After"), PALE), (q("Peak"), PALE)])

            + "<encoding attr='color' field='[:Measure Names]' type='palette'>"
            + "".join(f"<map to='{col}'><bucket>&quot;{R(c)}&quot;</bucket></map>" for c, col in (("unka100", MUTED), ("unkw100", PALE), ("unkat100", HIGH))) + "</encoding>"
            + f"<encoding attr='color' field='[usr:{cid('tdead')}:nk]' type='palette'><map to='{ACCENT}'><bucket>{q('Deadlier')}</bucket></map><map to='{GREY}'><bucket>{q('Less deadly')}</bucket></map></encoding>"
            + "</style-rule></style>")


def pane(mark, enc, extra="", size=None, labels=False, color=None, pid=None, xaxis=None, cull=True, fmt=""):
    a = (f" id='{pid}'" if pid is not None else "") + (f" x-axis-name='{xaxis}'" if xaxis else "")
    st = f"<format attr='mark-labels-show' value='{'true' if labels else 'false'}' />"
    st += "<format attr='mark-labels-cull' value='true' />" if labels and cull else ""
    st += f"<format attr='size' value='{size}' />" if size else ""
    st += f"<format attr='mark-color' value='{color}' />" if color else ""
    return (f"<pane{a} selection-relaxation-option='selection-relaxation-allow'><view><breakdown value='auto' /></view>"
            f"<mark class='{mark}' /><encodings>{enc}</encodings>{extra}<style><style-rule element='mark'>{st}{fmt}</style-rule></style></pane>")


def hide_axis(*fs):
    return "<style-rule element='axis'>" + "".join(f"<format attr='display' field='{a}' scope='{s}' value='false' />" for a, s in fs) + "</style-rule>"


def ink_header(field, width=None, size=None):
    s = f"<style-rule element='label'><format attr='color' field='{field}' value='{INK}' />"
    s += f"<format attr='font-size' field='{field}' value='{size}' />" if size else ""
    s += "</style-rule>"
    if width:
        s += f"<style-rule element='header'><format attr='width' field='{field}' value='{width}' /></style-rule>"
    return s


def year_axis(field, spacing=5, lo="1999.5", hi="2020.5"):
    return (f"<encoding attr='space' class='0' field='{field}' field-type='quantitative' major-origin='2000' "
            f"major-spacing='{spacing}' range-type='fixed' min='{lo}' max='{hi}' scope='cols' type='space' />"
            f"<format attr='title' field='{field}' scope='cols' value='' /><format attr='text-format' field='{field}' value='0' />")


ROWGRID = "<style-rule element='gridline'><format attr='line-visibility' scope='rows' value='on' /><format attr='stroke-color' scope='rows' value='#262624' /></style-rule>"

sheets = {}
Y, K, YQ, W_ = f("none:iyear:ok"), f("sum:nkill:qk"), f("none:iyear:qk"), f("sum:nwound:qk")
A, T, CT = f("none:attacktype1_txt:nk"), f("none:targtype1_txt:nk"), f("none:country_txt:nk")
GN, CNTREF = f("none:gname:nk"), f"[{DS}].{CNT}"
NAMED = f"SUM(IF [gname] != {q('Unknown')} THEN [nkill] END)"
HINT_ROW = lambda s: [tt_run(s, muted=True, size=9)]


def deaths_tt(dim, *extra):
    return tooltip([tt_field(dim)], [tt_field(K), tt_run(" deaths", muted=True)], *extra)


def text_sheet(name, ref, view_extra, calcs, cols=(), insts=(), size=11, color=PALE, bg=PAPER):
    p = pane("Text", f"<text column='{ref}' />",
             label_runs(f"<run fontcolor='{color}' fontname='{FONT}' fontsize='{size}'><![CDATA[<{ref}>]]></run>"), labels=True, cull=False)
    st = "<style-rule element='cell'><format attr='text-align' value='left' /><format attr='vertical-align' value='center' /></style-rule>"
    sheets[name] = worksheet(name, deps(cols, insts, calcs) + view_extra, st, p, bg=bg)


def kpi(name, ref, label_parts, fmt, calcs=(), cols=(), insts=(), view_extra="", big=22, badge=None):
    """KPI tile; label_parts is [(text, emphasised)]: the emphasised words are what differs between tiles.
    badge: a KPI calc key whose _up, _dn and _nt calcs add a change line under the number."""
    lab = "".join(run_(escape(t), INK if e else MUTED, 10, FONT_B if e else FONT) for t, e in label_parts)
    plain = "".join(t for t, _ in label_parts)
    extra_enc, badge_runs = "", ""
    if badge:
        calcs = list(calcs) + [f"{badge}_up", f"{badge}_dn", f"{badge}_nt"]
        extra_enc = "".join(f"<text column='{R(badge + s_)}' />" for s_ in ("_up", "_dn", "_nt"))
        badge_runs = (NL + f"<run fontcolor='{ACCENT}' fontname='{FONT_B}' fontsize='8'><![CDATA[<{R(badge + '_up')}>]]></run>"
                      f"<run fontcolor='{PALE}' fontname='{FONT_B}' fontsize='8'><![CDATA[<{R(badge + '_dn')}>]]></run>"
                      f"<run fontcolor='{MUTED}' fontsize='8'><![CDATA[<{R(badge + '_nt')}>]]></run>")
    p = pane("Text", f"<text column='{ref}' />" + extra_enc,
             tooltip([tt_run(escape(plain), muted=True)], [tt_field(ref)])
             + label_runs(f"{lab}{NL}<run fontcolor='{INK}' fontname='{FONT_B}' fontsize='{big}'><![CDATA[<{ref}>]]></run>{badge_runs}"),
             labels=True, cull=False)
    st = (f"<style-rule element='cell'><format attr='text-align' value='left' /><format attr='vertical-align' value='center' />"
          f"<format attr='text-format' field='{ref}' value='{fmt}' /></style-rule>")
    sheets[name] = worksheet(name, deps(cols, insts, calcs) + view_extra, st, p)


# ===================== Overview =====================
TRENDLINE = ("<trendline enable-confidence-bands='false' enable-instant-analytics='false' enable-tooltips='true' enabled='true' "
             "exclude-color='false' exclude-intercept='false' fit='linear' />")
TREND_STYLE = (f"<style-rule element='trendline'><format attr='stroke-color' value='{PALE}' /><format attr='stroke-size' value='2' />"
               "<format attr='line-pattern-only' value='dashed' /></style-rule>")
sheets["Deaths by Year"] = worksheet(
    "Deaths by Year",
    deps(["iyear", "nkill"], ["yearq", "sumk"], ["barc", "arrow", "ystr", "inregion", "avg0011", "dfit", "dside", "blab"]) + REGION,
    hide_axis((K, "rows"), (R("dfit"), "rows")) + colormap(R("barc"), BARC)
    + "<style-rule element='table'><format attr='show-null-value-warning' value='false' /></style-rule>"
    + colormap(R("dside"), [(q("Before"), PALE), (q("After"), PALE), (q("Peak"), PALE)])
    + f"<style-rule element='axis'><encoding attr='space' class='0' field='{R('dfit')}' field-type='quantitative' fold='true' synchronized='true' scope='rows' type='space' /></style-rule>"
    + f"<style-rule element='axis'>{year_axis(YQ, 2)}</style-rule>"
    + f"<style-rule element='refline'><format attr='fill-below' id='refline0' value='#2a2a28' /><format attr='line-visibility' value='off' /></style-rule>",
    pane("Bar", f"<color column='{R('barc')}' /><text column='{R('arrow')}' /><text column='{R('blab')}' /><lod column='{R('ystr')}' /><lod column='{R('avg0011')}' />",
         f"<reference-line axis-column='{K}' enable-instant-analytics='false' formula='average' id='refline0' "
         f"fill-below='true' label-type='none' scope='per-table' value-column='{R('avg0011')}' z-order='0' />"
         + tooltip([tt_field(YQ)], [tt_field(K), tt_run(" deaths", muted=True)], HINT_ROW("Click to show this year in the totals"))
         + label_runs(f"<run fontcolor='{ACCENT}' fontname='{FONT_B}' fontsize='11'><![CDATA[<{R('arrow')}>]]></run>{NL}"
                      f"<run fontcolor='{MUTED}' fontsize='8'><![CDATA[<{R('blab')}>]]></run>"),
         size="1.5", labels=True, cull=False, pid=1, fmt="").replace("<pane id='1'", f"<pane id='1' y-axis-name='{K}'")
    + pane("Line", f"<color column='{R('dside')}' />",
           tooltip([tt_run("Straight-line fit", muted=True)], [tt_field(R("dfit")), tt_run(" deaths in ", muted=True), tt_field(YQ, False, True)]),
           size="0.5", pid=2, color=PALE).replace("<pane id='2'", f"<pane id='2' y-axis-name='{R('dfit')}' y-index='1'"),
    f"({K} + {R('dfit')})", YQ)

sheets["Regional Share"] = worksheet(
    "Regional Share",
    deps(["iyear", "nkill", "region"], ["yearq", "sumk"], ["rgroup", "share", "pickc"]),
    colormap(R("pickc"), REG + [(q("Not selected"), DIM)]) + hide_axis((R("share"), "rows"))
    + f"<style-rule element='axis'><format attr='title' field='{R('share')}' scope='rows' value='' />"
      f"<format attr='text-format' field='{R('share')}' scope='rows' value='p0%' />{year_axis(YQ, 10, '2000', '2020')}</style-rule>",
    pane("Area", f"<color column='{R('pickc')}' /><lod column='{R('rgroup')}' />",
         tooltip([tt_field(R("rgroup"))], [tt_field(YQ, False, True), tt_run(": ", muted=True), tt_field(R("share")), tt_run(" of that year's deaths", muted=True)],
                 HINT_ROW("Click to show this region in the totals and bars, and on Where, How and Who"))),
    R("share"), YQ)

sheets["Region Legend"] = worksheet(
    "Region Legend",
    deps(["iyear", "region"], [], ["rgroup", "lshort", "lx", "pickc"]),
    colormap(R("pickc"), REG + [(q("Not selected"), DIM)]) + hide_axis((R("lx"), "cols"))
    + f"<style-rule element='axis'><encoding attr='space' class='0' field='{R('lx')}' field-type='quantitative' range-type='fixed' min='-0.15' max='5.4' scope='cols' type='space' /></style-rule>",
    pane("Circle", f"<color column='{R('pickc')}' /><text column='{R('lshort')}' /><lod column='{R('rgroup')}' />",
         tooltip([tt_field(R("rgroup"))], HINT_ROW("Click to focus the page on this region"))
         + label_runs(f"<run fontcolor='{PALE}' fontname='{FONT}' fontsize='8'><![CDATA[<{R('lshort')}>]]></run>"),
         size="0.5", labels=True, cull=False),
    "", R("lx"), bg=CARD)
text_sheet("Year Range", R("yrange"), "", ["yrange"], size=10, color=INK, bg=TB_BG)
text_sheet("Year Note", R("ynote"), REGION, ["ynote", "inregion"], size=10, bg=CARD)
text_sheet("Peak Note", R("pnote"), REGION, ["pnote", "inregion"], size=10, color=MUTED, bg=CARD)
kpi("KPI Deaths", R("kd"), [("Deaths", True)], "n#,##0", ["kd", "inregion"], view_extra=REGION, big=20, badge="kd")
kpi("KPI Attacks", R("ka"), [("Attacks", True)], "n#,##0", ["ka", "inregion"], view_extra=REGION, big=20, badge="ka")
kpi("KPI Wounded", R("kw"), [("Wounded", True)], "n#,##0", ["kw", "inregion"], view_extra=REGION, big=20, badge="kw")
kpi("KPI Per Attack", R("kdpa"), [("Deaths", False), (" per attack", True)], "n#,##0.00", ["kdpa", "inregion"], view_extra=REGION, big=20, badge="kdpa")

def spark(name, mark, ref, view_extra, calcs, cols, insts, tip_label, hint, color=None, colorby=None, size=None, bg=CARD, fmt="n#,##0"):
    """A peek chart: no axes, one measure by year, a tooltip that says where a click goes."""
    enc = f"<color column='{R(colorby)}' />" if colorby else ""
    st = (hide_axis((ref, "rows"), (YQ, "cols")) + f"<style-rule element='axis'>{year_axis(YQ, 5)}</style-rule>"
          + (colormap(R(colorby), BARC) if colorby else "")
          + f"<style-rule element='cell'><format attr='text-format' field='{ref}' value='{fmt}' /></style-rule>")
    p = pane(mark, enc, tooltip([tt_field(YQ, True)], [tt_field(ref), tt_run(" " + tip_label, muted=True)], HINT_ROW(hint)),
             size=size, color=color)
    sheets[name] = worksheet(name, deps(cols, insts, calcs) + view_extra, st, p, ref, YQ, bg=bg)


spark("Spark Deaths", "Area", K, REGION, ["inregion"], ["iyear", "nkill"], ["yearq", "sumk"], "deaths", "Click to see where these deaths happened", color=ACCENT)
spark("Spark Attacks", "Bar", CNTREF, REGION, ["inregion", "barc"], ["iyear", "obj"], ["yearq", "cnt"], "attacks", "Click to see attack types", colorby="barc", size="0.6")
spark("Spark Wounded", "Line", W_, REGION, ["inregion"], ["iyear", "nwound"], ["yearq", "sumw"], "wounded", "Click to see who was hit", color=PALE, size="0.6")
spark("Spark Per Attack", "Circle", R("dpa"), REGION, ["inregion", "barc", "dpa"], ["iyear", "nkill"], ["yearq"], "deaths per attack", "Click to see deaths per attack by group", colorby="barc", size="0.35", fmt="n#,##0.00")
spark("Glance Events", "Bar", CNTREF, "", [], ["iyear", "obj"], ["yearq", "cnt"], "events", "Click to see the Overview", color=GREY, size="0.6")
spark("Glance Years", "Area", K, "", [], ["iyear", "nkill"], ["yearq", "sumk"], "deaths", "Click to see deaths per year on Overview", color=ACCENT)
spark("Glance Countries", "Line", R("ctry"), "", ["ctry"], ["iyear"], ["yearq"], "countries with attacks", "Click to see the map", color=PALE, size="0.6")
spark("Glance Groups", "Line", R("grp"), "", ["grp"], ["iyear"], ["yearq"], "named groups active", "Click to see the groups", color=HIGH, size="0.6")

spark("Spark Where Deaths", "Area", K, SCOPE, ["inscope"], ["iyear", "nkill"], ["yearq", "sumk"], "deaths", "Deaths per year in this selection", color=GREY)
spark("Spark Where Attacks", "Bar", CNTREF, SCOPE, ["inscope"], ["iyear", "obj"], ["yearq", "cnt"], "attacks", "Attacks per year in this selection", color=GREY, size="0.6")
spark("Spark Where Countries", "Line", R("ctry"), SCOPE, ["inscope", "ctry"], ["iyear"], ["yearq"], "countries with attacks", "Countries with attacks each year", color=GREY, size="0.6")
spark("Spark How Deaths", "Area", K, SCOPE, ["inscope"], ["iyear", "nkill"], ["yearq", "sumk"], "deaths", "Deaths per year in this selection", color=GREY)
spark("Spark How Attacks", "Bar", CNTREF, SCOPE, ["inscope"], ["iyear", "obj"], ["yearq", "cnt"], "attacks", "Attacks per year in this selection", color=GREY, size="0.6")
spark("Spark How Per Attack", "Circle", R("dpa"), SCOPE, ["inscope", "dpa"], ["iyear", "nkill"], ["yearq"], "deaths per attack", "Deaths per attack each year", color=GREY, size="0.35", fmt="n#,##0.00")
sheets["Glance Regions"] = worksheet(
    "Glance Regions", deps(["iyear", "nkill", "region"], ["sumk"], ["rgroup"]),
    colormap(R("rgroup"), REG) + hide_axis((K, "cols")),
    pane("Bar", f"<color column='{R('rgroup')}' />", tooltip([tt_field(R("rgroup"))], [tt_field(K), tt_run(" deaths", muted=True)]), size="1.0"),
    "", K)
sheets["Glance Map"] = worksheet(
    "Glance Map", "<mapsources><mapsource name='Tableau' /></mapsources>" + deps(["iyear", "nkill", "country"], ["sumk", "country"]),
    "<style-rule element='map'><format attr='washout' value='0' /><format attr='map-style' value='dark' /></style-rule>"
    "<style-rule element='map-layer'><format attr='enabled' id='tab_coastline' value='false' /></style-rule>"
    "<style-rule element='table'><format attr='show-null-value-warning' value='false' /></style-rule>",
    f"""<pane selection-relaxation-option='selection-relaxation-allow'><view><breakdown value='off' /></view>
<mark class='Circle' /><encodings><size column='{K}' /><lod column='{CT}' /></encodings>{deaths_tt(CT)}
<style><style-rule element='mark'><format attr='mark-color' value='{ACCENT}' /><format attr='mark-transparency' value='190' /><format attr='size' value='0.8' /></style-rule></style></pane>""",
    f("Latitude (generated)"), f("Longitude (generated)"))
GS = R("gshort")
sheets["Glance Top Groups"] = worksheet(
    "Glance Top Groups",
    deps(["iyear", "nkill", "gname"], ["sumk", "gname"], ["gshort", "top4"]) + topn(GN, "none:gname:nk", 4, NAMED)
    + f"<computed-sort column='{GS}' direction='DESC' using='{K}' />",
    hide_axis((K, "cols")) + ink_header(GS, 70, 8) + colormap(R("top4"), BOOL),
    pane("Bar", f"<color column='{R('top4')}' /><lod column='{GN}' />", tooltip([tt_field(GN)], [tt_field(K), tt_run(" deaths", muted=True)]), size="0.7"),
    GS, K)

# viz in tooltip: a country's or group's own trend, shown on hover (white tooltip card)
for nm_, dim_ in (("Country Trend", "country"), ("Group Trend", "gname")):
    sheets[nm_] = worksheet(
        nm_, deps(["iyear", "nkill", dim_], ["yearq", "sumk", dim_], ["inscope"]) + SCOPE,
        hide_axis((K, "rows")) + f"<style-rule element='axis'>{year_axis(YQ, 10, '2000', '2020')}</style-rule>",
        pane("Area", "", "", color=ACCENT), K, YQ, bg="#ffffff")
VIT = lambda sheet: (f"<run>Æ&#10;&lt;Sheet name=&quot;{sheet}&quot; maxwidth=&quot;320&quot; maxheight=&quot;160&quot; "
                     f"filter=&quot;&lt;All Fields&gt;&quot;&gt;</run>")

PILL_ON, PILL_OFF = ACCENT, "#262624"
TRACK = PILL_OFF        # segmented control: inactive options blend into one track


def hide_header(field, scope="cols"):
    return f"<style-rule element='header'><format attr='display' field='{field}' scope='{scope}' value='false' /></style-rule>"


def pill_sheet(name, dim_key, sel_calc, calcs, lod, tip, view_extra="", bg=TB_BG, callout=None):
    """A segmented button row: each option is a filled bar with its label inside, red when active."""
    ONE, dim = R("one"), R(dim_key)
    # one fixed label field: a label that changes with the selection would make the clicked mark a new mark and drop its label
    co = R(callout) if callout else None
    p = pane("Bar", f"<color column='{R(sel_calc)}' /><text column='{dim}' />" + (f"<text column='{co}' />" if co else "")
             + "".join(f"<{'tooltip' if ':qk]' in x else 'lod'} column='{x}' />" for x in lod),
             tip + label_runs(f"<run fontcolor='{INK}' fontname='{FONT}' fontsize='9'><![CDATA[<{dim}>]]></run>"
                              + (f"{NL}<run fontcolor='{PALE}' fontname='{FONT}' fontsize='8'><![CDATA[<{co}>]]></run>" if co else "")),
             size="1.75", labels=True, cull=False,
             fmt="<format attr='text-align' value='center' /><format attr='vertical-align' value='center' />")
    st = (colormap(R(sel_calc), [("true", PILL_ON), ("false", PILL_OFF)]) + hide_axis((ONE, "rows"))
          + f"<style-rule element='label'><format attr='color' field='{dim}' value='{bg}' /><format attr='font-size' field='{dim}' value='1' /></style-rule>"
          + f"<style-rule element='header'><format attr='height' field='{dim}' value='1' /></style-rule>"
          + f"<style-rule element='axis'><encoding attr='space' class='0' field='{ONE}' field-type='quantitative' range-type='fixed' min='0' max='1' scope='rows' type='space' /></style-rule>")
    sheets[name] = worksheet(name, deps(["iyear"], [], list(calcs) + ["one"] + ([callout] if callout else [])) + view_extra, st, p, ONE, dim, bg=bg)


# ===================== shared controls =====================
REG_ORDER = ("Middle East", "South Asia", "Sub-Saharan Africa", "Other regions")
pill_sheet("Region Picker", "rshort", "pickstate", ["rgroup", "rshort", "pickstate", "inyears"], [R("rgroup")],
           tooltip([tt_run("Show ", muted=True), tt_field(R("rgroup")), tt_run(" on Where, How and Who", muted=True)], HINT_ROW("Use All to show every region again")),
           view_extra=YEARS + f"<manual-sort column='{R('rshort')}' direction='ASC'><dictionary>" + "".join(f"<bucket>{q(v)}</bucket>" for v in REG_ORDER) + "</dictionary></manual-sort>",
           bg=TRACK)


def chip(name, label_calc, sel_calc, extra_calcs, tip, bg=TB_BG, callout=None, view_extra=""):
    pill_sheet(name, label_calc, sel_calc, [label_calc, sel_calc] + list(extra_calcs), [R(c) for c in extra_calcs],
               tooltip([tt_run(tip, muted=True)]), bg=bg, callout=callout, view_extra=view_extra)


chip("Region Reset", "allr", "allsel", [], "Show all regions", bg=TRACK)
chip("Overview Reset", "allr", "ovsel", [], "Show all regions again", bg=TRACK)
chip("Year Reset", "ally", "allysel", ["ymin", "ymax"], "Show all years, 2000 to 2020", bg=TRACK)

RANK_VALUES = ("Deaths", "Attacks", "Wounded")
pill_sheet("Rank By", "rankopt", "ranksel", ["rankopt", "ranksel"], [],
           tooltip([tt_run("Rank by ", muted=True), tt_field(R("rankopt"))]),
           view_extra=(f"<filter class='categorical' column='{R('rankopt')}'><groupfilter function='union' user:ui-domain='database' user:ui-enumeration='inclusive' user:ui-marker='enumerate'>"
                       + "".join(f"<groupfilter function='member' level='[none:{cid('rankopt')}:nk]' member='{q(v)}' />" for v in RANK_VALUES) + "</groupfilter></filter>"
                       + f"<manual-sort column='{R('rankopt')}' direction='ASC'><dictionary>" + "".join(f"<bucket>{q(v)}</bucket>" for v in RANK_VALUES) + "</dictionary></manual-sort>"),
           bg=TRACK)

sheets["Year Brush"] = worksheet(
    "Year Brush",
    deps(["iyear", "nkill"], ["yearq", "sumk"], ["inyears"]),
    hide_axis((K, "rows"), (YQ, "cols")) + colormap(R("inyears"), YRS)
    + f"<style-rule element='axis'>{year_axis(YQ, 5)}</style-rule>",
    pane("Bar", f"<color column='{R('inyears')}' />",
         tooltip([tt_field(YQ, True)], [tt_field(K), tt_run(" deaths", muted=True)], HINT_ROW("Click one year, or drag across several. Use All to reset.")),
         size="0.75"),
    K, YQ, bg=TB_BG)

# ===================== Where =====================
FILTER_HINT = HINT_ROW("Click to filter the totals on this page")
sheets["Deaths by Country"] = worksheet(
    "Deaths by Country",
    "<mapsources><mapsource name='Tableau' /></mapsources>" + deps(["iyear", "nkill", "country"], ["sumk", "country"], ["inscope", "maplab", "metric", "mtext"]) + SCOPE,
    "<style-rule element='map'><format attr='washout' value='0' /><format attr='map-style' value='dark' /></style-rule>"
    "<style-rule element='map-layer'><format attr='enabled' id='tab_coastline' value='false' /></style-rule>"
    "<style-rule element='table'><format attr='show-null-value-warning' value='false' /></style-rule>",
    f"""<pane selection-relaxation-option='selection-relaxation-allow'><view><breakdown value='off' /></view>
<mark class='Circle' /><encodings><size column='{R('metric')}' /><lod column='{CT}' /><text column='{R('maplab')}' /></encodings>
{tooltip([tt_field(CT)], [tt_field(R('mtext'))], FILTER_HINT).replace('</formatted-text>', VIT('Country Trend') + '</formatted-text>')}
{label_runs(f"<run fontcolor='{INK}' fontname='{FONT_B}' fontsize='9'><![CDATA[<{R('maplab')}>]]></run>")}
<style><style-rule element='mark'><format attr='mark-color' value='{ACCENT}' /><format attr='mark-transparency' value='170' />
<format attr='size' value='2.4' /><format attr='has-stroke' value='true' /><format attr='stroke-color' value='{PAPER}' />
<format attr='mark-labels-show' value='true' /></style-rule></style></pane>""",
    f("Latitude (generated)"), f("Longitude (generated)"))

sheets["Top Countries"] = worksheet(
    "Top Countries",
    deps(["iyear", "nkill", "country"], ["sumk", "country"], ["inscope", "metric", "mtext"]) + SCOPE + topn(CT, "none:country_txt:nk", 10, METRIC_EXPR)
    + f"<computed-sort column='{CT}' direction='DESC' using='{R('metric')}' />",
    hide_axis((R("metric"), "cols")) + ink_header(CT, 160),
    pane("Bar", f"<text column='{R('metric')}' />",
         tooltip([tt_field(CT)], [tt_field(R("metric")), tt_run(" ", muted=True), tt_field(f"[Parameters].[Rank by]", False, True)],
                 HINT_ROW("Click to filter the totals")).replace("</formatted-text>", VIT("Country Trend") + "</formatted-text>")
         + f"<customized-tooltip show-buttons='false'><formatted-text></formatted-text></customized-tooltip>"[0:0]
         + label(R("metric")), size="0.55", labels=True, color=ACCENT),
    CT, R("metric"))

sheets["Region Slope"] = worksheet(
    "Region Slope",
    deps(["iyear", "nkill", "region"], [], ["rgroup", "d16", "d20", "chg_up", "chg_dn"])
    + (f"<filter class='categorical' column='{R('rgroup')}'><groupfilter function='union' user:ui-domain='database' user:ui-enumeration='inclusive' user:ui-marker='enumerate'>"
       + "".join(f"<groupfilter function='member' level='[none:{cid('rgroup')}:nk]' member='{q(r)}' />"
                 for r in ("Middle East &amp; North Africa", "South Asia", "Sub-Saharan Africa")) + "</groupfilter></filter>")
    + f"<computed-sort column='{R('rgroup')}' direction='DESC' using='{R('d16')}' />",
    ink_header(R("rgroup"), 170, 9)
    + "<style-rule element='cell'><format attr='text-align' value='left' /><format attr='vertical-align' value='center' /></style-rule>"
    + f"<style-rule element='table'><format attr='band-color' scope='rows' value='{CARD}' /><format attr='band-size' scope='rows' value='0' /></style-rule>",
    pane("Text", "".join(f"<text column='{R(k)}' />" for k in ("d16", "d20", "chg_up", "chg_dn")),
         tooltip([tt_field(R("rgroup"))], [tt_field(R("d16")), tt_run(" deaths in 2016, ", muted=True), tt_field(R("d20")), tt_run(" in 2020", muted=True)])
         + label_runs(f"<run fontcolor='{MUTED}' fontname='{FONT}' fontsize='10'><![CDATA[<{R('d16')}>]]></run>"
                      f"<run fontcolor='{MUTED}' fontsize='10'>   \u2192   </run>"
                      f"<run fontcolor='{INK}' fontname='{FONT_B}' fontsize='10'><![CDATA[<{R('d20')}>]]></run>"
                      f"<run fontcolor='{ACCENT}' fontname='{FONT_B}' fontsize='10'>      <![CDATA[<{R('chg_up')}>]]></run>"
                      f"<run fontcolor='{PALE}' fontname='{FONT_B}' fontsize='10'><![CDATA[<{R('chg_dn')}>]]></run>"),
         labels=True, cull=False),
    R("rgroup"), "")

text_sheet("Where Headline", R("hl_where"), SCOPE + topn(CT, "none:country_txt:nk", 1), ["hl_where", "inscope"], ["country"], ["country"])
kpi("KPI Where Deaths", K, [("Deaths", True)], "n#,##0", ["inscope"], ["iyear", "nkill"], ["sumk"], SCOPE, big=18)
kpi("KPI Where Attacks", CNTREF, [("Attacks", True)], "n#,##0", ["inscope"], ["iyear", "obj"], ["cnt"], SCOPE, big=18)
kpi("KPI Where Countries", R("ctry"), [("Countries", True)], "n#,##0", ["inscope", "ctry"], ["iyear"], [], SCOPE, big=18)

# ===================== How =====================
DPA = R("dpa")
sheets["Attack Lethality"] = worksheet(
    "Attack Lethality",
    deps(["iyear", "nkill", "attack", "obj"], ["sumk", "attack", "cnt"], ["dpa", "bomb", "alabel", "inscope"]) + SCOPE,
    colormap(R("bomb"), BOOL)
    + f"<style-rule element='axis'><encoding attr='space' class='0' field='{CNTREF}' field-type='quantitative' range-type='fixedmin' min='10' scale='log' scope='cols' type='space' />"
      f"<format attr='title' field='{CNTREF}' scope='cols' value='Attacks (log scale)' /><format attr='title' field='{DPA}' scope='rows' value='Deaths per attack' />"
      f"<format attr='text-format' field='{CNTREF}' scope='cols' value='n#,##0' /><format attr='text-format' field='{DPA}' scope='rows' value='n#,##0' /></style-rule>" + ROWGRID,
    pane("Circle", f"<color column='{R('bomb')}' /><size column='{K}' /><text column='{R('alabel')}' /><lod column='{A}' />",
         tooltip([tt_field(A)], [tt_field(CNTREF), tt_run(" attacks", muted=True)], [tt_field(K), tt_run(" deaths", muted=True)],
                 [tt_field(DPA), tt_run(" deaths per attack", muted=True)], HINT_ROW("Click to filter targets, weapons and totals"))
         + label(R("alabel"), PALE, 8), size="2.6", labels=True, cull=True,
         fmt=f"<format attr='mark-transparency' value='200' /><format attr='has-stroke' value='true' /><format attr='stroke-color' value='{CARD}' />"),
    DPA, CNTREF)

WS, WG = R("wshare"), R("wgroup")
sheets["Weapon Mix"] = worksheet(
    "Weapon Mix",
    deps(["iyear", "nkill", "weapon"], ["sumk"], ["wgroup", "wshare", "inscope"]) + SCOPE + f"<computed-sort column='{WG}' direction='DESC' using='{K}' />",
    colormap(WG, WPN) + hide_axis((WS, "cols")),
    pane("Bar", f"<color column='{WG}' /><text column='{WG}' /><text column='{WS}' />",
         tooltip([tt_field(WG)], [tt_field(WS), tt_run(" of deaths", muted=True)], [tt_field(K), tt_run(" deaths", muted=True)],
                 HINT_ROW("Click to filter attack types, targets and totals"))
         + label_runs(f"<run fontcolor='{PAPER}' fontname='{FONT_B}' fontsize='9'><![CDATA[<{WG}>]]></run>"
                      f"<run fontcolor='{PAPER}' fontsize='9'>  <![CDATA[<{WS}>]]></run>"),
         size="1.0", labels=True, cull=True),
    "", WS)

TG = R("tgroup")
sheets["Targets"] = worksheet(
    "Targets",
    deps(["iyear", "nkill", "target"], ["sumk"], ["tgroup", "tsh_a", "tsh_d", "tdead", "dpa", "inscope"]) + SCOPE
    + f"<computed-sort column='{TG}' direction='DESC' using='{R('tsh_d')}' />",
    ink_header(TG, 110, 9)
    + f"<style-rule element='axis'><format attr='title' field='{R('tsh_d')}' scope='cols' value='' /><format attr='text-format' field='{R('tsh_d')}' scope='cols' value='p0%' /></style-rule>"
    + f"<style-rule element='cell'><format attr='text-format' field='{R('tsh_d')}' value='p0%' /></style-rule>"
    + f"<style-rule element='refline'><format attr='stroke-color' id='refline1' value='{INK}' /><format attr='stroke-size' id='refline1' value='2' />"
      f"<format attr='line-visibility' value='on' /></style-rule>",
    pane("Bar", f"<text column='{R('tsh_d')}' /><lod column='{R('tsh_a')}' /><tooltip column='{DPA}' />",
         f"<reference-line axis-column='{R('tsh_d')}' enable-instant-analytics='false' formula='average' id='refline1' "
         f"label-type='none' scope='per-cell' value-column='{R('tsh_a')}' z-order='1' />"
         + tooltip([tt_field(TG)], [tt_field(R("tsh_d")), tt_run(" of deaths", muted=True)], [tt_field(R("tsh_a")), tt_run(" of attacks", muted=True)],
                   [tt_field(DPA), tt_run(" deaths per attack", muted=True)], HINT_ROW("Click to filter attack types, weapons and totals"))
         , size="0.55", color=ACCENT),
    TG, R("tsh_d"))

text_sheet("How Headline", R("hl_how"), SCOPE + topn(A, "none:attacktype1_txt:nk", 1), ["hl_how", "inscope"], ["attack"], ["attack"])
kpi("KPI How Deaths", K, [("Deaths", True)], "n#,##0", ["inscope"], ["iyear", "nkill"], ["sumk"], SCOPE, big=18)
kpi("KPI How Attacks", CNTREF, [("Attacks", True)], "n#,##0", ["inscope"], ["iyear", "obj"], ["cnt"], SCOPE, big=18)
kpi("KPI How Per Attack", DPA, [("Deaths", False), (" per attack", True)], "n#,##0.00", ["inscope", "dpa"], [], [], SCOPE, big=18)

# ===================== Who =====================
sheets["Group Heatmap"] = worksheet(
    "Group Heatmap",
    deps(["iyear", "nkill", "gname"], ["year", "sumk", "gname"], ["inscope", "peakmark", "gshort"]) + SCOPE + topn(GN, "none:gname:nk", 8, NAMED)
    + f"<computed-sort column='{GS}' direction='DESC' using='{K}' />",
    ink_header(GS, 220)
    + f"<style-rule element='label'><format attr='color' field='{Y}' value='{MUTED}' /><format attr='font-size' field='{Y}' value='8' /></style-rule>"
      f"<style-rule element='mark'><encoding attr='color' field='{K}' type='custom-interpolated'>"
      f"<color-palette custom='true' name='' type='ordered-sequential'><color>#2b1a1c</color><color>{ACCENT}</color><color>#ffd7c2</color></color-palette>"
      f"</encoding></style-rule>"
      f"<style-rule element='table-div'><format attr='stroke-color' scope='rows' value='{CARD}' /><format attr='stroke-size' scope='rows' value='2' />"
      f"<format attr='line-visibility' scope='rows' value='on' /><format attr='stroke-color' scope='cols' value='{CARD}' />"
      f"<format attr='stroke-size' scope='cols' value='2' /><format attr='line-visibility' scope='cols' value='on' /></style-rule>",
    pane("Square", f"<color column='{K}' /><text column='{R('peakmark')}' /><lod column='{GN}' />",
         tooltip([tt_field(GN)], [tt_field(Y, False, True), tt_run(": ", muted=True), tt_field(K), tt_run(" deaths", muted=True)],
                 HINT_ROW(f"{UP} marks each group's deadliest year. Click a group to profile it."))
         + label_runs(f"<run fontcolor='{PAPER}' fontname='{FONT_B}' fontsize='8'><![CDATA[<{R('peakmark')}>]]></run>"),
         labels=True, cull=False),
    GS, Y)

UF = R("ufit")
sheets["Unattributed Trend"] = worksheet(
    "Unattributed Trend",
    deps(["iyear", "nkill", "gname"], ["yearq"], ["unk", "inscope", "uper", "ufit", "fitc", "datac"]) + SCOPE,
    f"<style-rule element='axis'><format attr='title' field='{R('unk')}' scope='rows' value='' />"
    f"<format attr='text-format' field='{R('unk')}' scope='rows' value='p0%' />{year_axis(YQ)}"
    f"<encoding attr='space' class='0' field='{UF}' field-type='quantitative' fold='true' synchronized='true' scope='rows' type='space' /></style-rule>"
    + hide_axis((UF, "rows")) + ROWGRID + colormap(R("fitc"), [(q("Fit"), PALE)]) + colormap(R("datac"), [(q("Data"), GREY)]) + "<style-rule element='table'><format attr='show-null-value-warning' value='false' /></style-rule>",
    pane("Area", f"<color column='{R('datac')}' />", tooltip([tt_field(YQ, True)], [tt_field(R("unk")), tt_run(" of deaths had no known perpetrator", muted=True)]),
         color=GREY, pid=1).replace("<pane id='1'", f"<pane id='1' y-axis-name='{R('unk')}'")
    + pane("Line", f"<color column='{R('fitc')}' /><lod column='{R('uper')}' />",
           tooltip([tt_run("Straight-line fit", muted=True)], [tt_field(UF), tt_run(" in ", muted=True), tt_field(YQ, False, True)]),
           size="0.5", pid=2, color=PALE).replace("<pane id='2'", f"<pane id='2' y-axis-name='{UF}' y-index='1'"),
    f"({R('unk')} + {UF})", YQ)
HALF = R("half")
sheets["Group Lethality"] = worksheet(
    "Group Lethality",
    deps(["iyear", "nkill", "gname"], ["sumk", "gname"], ["dpa", "top4", "inscope", "half", "gshort"]) + SCOPE + topn(GN, "none:gname:nk", 8, NAMED)
    + f"<computed-sort column='{GN}' direction='DESC' using='{DPA}' />",
    hide_axis((DPA, "cols"), (HALF, "cols")) + colormap(R("top4"), BOOL)
    + f"<style-rule element='label'><format attr='color' field='{GN}' value='{CARD}' /><format attr='font-size' field='{GN}' value='1' /></style-rule>"
    + f"<style-rule element='header'><format attr='width' field='{GN}' value='1' /></style-rule>"
    + f"<style-rule element='axis'><encoding attr='space' class='0' field='{HALF}' field-type='quantitative' range-type='fixed' min='0' max='1' scope='cols' type='space' /></style-rule>"
    + f"<style-rule element='cell'><format attr='text-format' field='{DPA}' value='n#,##0.0' /><format attr='text-align' value='left' /></style-rule>",
    pane("Bar", f"<text column='{GS}' /><lod column='{GN}' />", tooltip([tt_field(GN)], [tt_field(DPA), tt_run(" deaths per attack", muted=True)]).replace("</formatted-text>", VIT("Group Trend") + "</formatted-text>")
         + label_runs(f"<run fontcolor='{PALE}' fontsize='9'><![CDATA[<{GS}>]]></run>"), labels=True, cull=False, pid=1, xaxis=HALF, color=CARD, size="0.1", fmt="<format attr='mark-transparency' value='0' /><format attr='has-stroke' value='false' />")
    + pane("Circle", f"<color column='{R('top4')}' /><text column='{DPA}' />",
           tooltip([tt_field(GN)], [tt_field(DPA), tt_run(" deaths per attack", muted=True)], [tt_field(K), tt_run(" deaths in total", muted=True)],
                   HINT_ROW("Hover a name or a dot to light up the group")).replace("</formatted-text>", VIT("Group Trend") + "</formatted-text>")
           + label(DPA, PALE, 9), size="1.0", labels=True, cull=False, pid=2, xaxis=DPA),
    GN, f"({HALF} + {DPA})")

sheets["Profile Trend"] = worksheet(
    "Profile Trend", deps(["iyear", "nkill", "gname"], ["yearq", "sumk"], ["inscope"]) + SCOPE,
    hide_axis((K, "rows"), (YQ, "cols")) + f"<style-rule element='axis'>{year_axis(YQ, 5)}</style-rule>",
    pane("Area", "", tooltip([tt_field(YQ, True)], [tt_field(K), tt_run(" deaths", muted=True)]), color=ACCENT), K, YQ)
text_sheet("Unattributed Note", R("unote"), SCOPE, ["unote", "inscope"], size=9, color=MUTED, bg=CARD)
text_sheet("Who Headline", R("hl_who"), SCOPE + topn(GN, "none:gname:nk", 1, NAMED), ["hl_who", "inscope"], ["gname"], ["gname"])
GP = [R("gsel"), K, CNTREF, DPA, R("yrs")]
sheets["Group Profile"] = worksheet(
    "Group Profile",
    deps(["iyear", "nkill", "gname", "obj"], ["sumk", "cnt"], ["gsel", "dpa", "yrs", "inscope"]) + SCOPE,
    f"<style-rule element='cell'><format attr='text-align' value='left' /><format attr='vertical-align' value='center' />"
    f"<format attr='text-format' field='{K}' value='n#,##0' /><format attr='text-format' field='{CNTREF}' value='n#,##0' />"
    f"<format attr='text-format' field='{DPA}' value='n#,##0.00' /></style-rule>",
    pane("Text", "".join(f"<text column='{r}' />" for r in GP),
         tooltip([tt_run("Click a group in the heatmap or the dot plot to profile it", muted=True)])
         + label_runs(f"<run fontcolor='{ACCENT}' fontname='{FONT_X}' fontsize='9'>PROFILE    </run>"
                      f"<run fontcolor='{INK}' fontname='{FONT_B}' fontsize='14'><![CDATA[<{GP[0]}>]]></run>"
                      f"<run fontcolor='{MUTED}' fontsize='10'>        Deaths </run><run fontcolor='{INK}' fontname='{FONT_B}' fontsize='14'><![CDATA[<{K}>]]></run>"
                      f"<run fontcolor='{MUTED}' fontsize='10'>        Attacks </run><run fontcolor='{INK}' fontname='{FONT_B}' fontsize='14'><![CDATA[<{CNTREF}>]]></run>"
                      f"<run fontcolor='{MUTED}' fontsize='10'>        Deaths per attack </run><run fontcolor='{INK}' fontname='{FONT_B}' fontsize='14'><![CDATA[<{DPA}>]]></run>"
                      f"<run fontcolor='{MUTED}' fontsize='10'>        Years with attacks </run><run fontcolor='{INK}' fontname='{FONT_B}' fontsize='14'><![CDATA[<{R('yrs')}>]]></run>"),
         labels=True, cull=False))

for k_ in ("unka", "unkw", "unkat"):
    calc(k_ + "100", C[k_]["caption"] + " (points)", "real", "measure", f"{cref(k_)} * 100", "n#,##0", uses=[k_])
CMP = [("unka100", "Perpetrator", MUTED), ("unkw100", "Weapon", PALE), ("unkat100", "Attack type", HIGH)]
MN, MV = f(":Measure Names"), f("Multiple Values")
MNQ = lambda k: f"&quot;{R(k)}&quot;"
sheets["Data Completeness"] = worksheet(
    "Data Completeness",
    deps(["iyear", "gname", "weapon", "attack"], ["yearq"], [c for c, _, _ in CMP])
    + f"<filter class='categorical' column='{MN}'><groupfilter function='union' user:op='manual'>"
    + "".join(f"<groupfilter function='member' level='[:Measure Names]' member='{MNQ(c)}' />" for c, _, _ in CMP) + "</groupfilter></filter>"
    + f"<slices><column>{MN}</column></slices>",
    f"<style-rule element='axis'><format attr='title' field='{MV}' scope='rows' value='' /><format attr='text-format' field='{MV}' value='p0%' />"
    + "".join(f"<format attr='text-format' field='{R(c)}' scope='rows' value='p0%' />" for c, _, _ in CMP)
    + year_axis(YQ, 10, "2000", "2020") + "</style-rule>" + ROWGRID
    + f"<style-rule element='cell'><format attr='text-format' field='{MV}' value='p0%' /></style-rule>",
    pane("Line", f"<color column='{MN}' />",
         tooltip([tt_field(YQ, True)], [tt_field(MV), tt_run("% of events coded unknown", muted=True)], [tt_field(MN, False, True)]), size="0.6"),
    MV, YQ)

kpi("KPI Unattributed Deaths", R("unk"), [("Share of ", False), ("deaths", True)], "p0.0%", ["unk", "inscope"], [], [], SCOPE, 24)
kpi("KPI Unattributed Attacks", R("unka"), [("Share of ", False), ("attacks", True)], "p0.0%", ["unka", "inscope"], [], [], SCOPE, 24)


# ===================== dashboard zones =====================
def U(px, axis):
    return round(px * 100000 / (W_PX if axis == "x" else H_PX))


_zid = [100]


def zone(x, y, w, h, inner):
    _zid[0] += 1
    return f"<zone floating='true' h='{U(h, 'y')}' id='{_zid[0]}' w='{U(w, 'x')}' x='{U(x, 'x')}' y='{U(y, 'y')}' {inner}"


NO_SELECT = ("Unattributed Note", "KPI ", "Group Profile", "Where Headline", "How Headline", "Who Headline", "Year Note", "Peak Note", "Year Range")


def sheet_zone(name, x, y, w, h):
    z_ = zone(x, y, w, h, f"name='{name}' show-title='false'><zone-style><format attr='margin' value='0' /></zone-style></zone>")
    if name.startswith(NO_SELECT):
        z_ += zone(x, y, w, h, "is-scaled='1' param='Image/clear.png' type-v2='bitmap'><zone-style><format attr='margin' value='0' /></zone-style></zone>")
    return z_


def box(x, y, w, h, color):
    return zone(x, y, w, h, f"type-v2='empty'><zone-style><format attr='background-color' value='{color}' /><format attr='margin' value='0' /></zone-style></zone>")


TEXT_IDS = []


def text(x, y, w, h, runs, bg=None):
    b = f"<format attr='background-color' value='{bg}' />" if bg else ""
    TEXT_IDS.append(_zid[0] + 1)
    return zone(x, y, w, h, f"type-v2='text'><formatted-text>{runs}</formatted-text><zone-style><format attr='margin' value='0' />{b}</zone-style></zone>")


def ctext(x, y, w, h, label_, color, font, size=8):
    return text(x, y, w, h, run_(escape(label_), color, size, font, align=1))


def pfield(name, color=INK, size=12, font=FONT_B):
    return f"<run fontcolor='{color}' fontname='{font}' fontsize='{size}'><![CDATA[<{PR[name]}>]]></run>"


def card(z, x, y, w, h, title=None, sub=None, live=False, title_w=None):
    """Card with uniform padding. Returns the inner rectangle (x, y, w, h) for content.
    live=True appends the selected region to the title (a dynamic title, like Power BI's fx titles)."""
    z.append(box(x, y, w, h, CARD))
    if title:
        lv = run_(", ", MUTED, 12, FONT) + pfield("Region pick", MUTED, 12, FONT) if live else ""
        z.append(text(x + P, y + 16, title_w or (w - 2 * P), 22, run_(title, INK, 12) + lv + (run_("   " + sub, MUTED, 9, FONT) if sub else ""), bg=CARD))
        return x + P, y + 46, w - 2 * P, h - 46 - P
    return x + P, y + P, w - 2 * P, h - 2 * P


PAGES = ["Overview", "Where", "How", "Who", "Notes"]
WIN = {p: uid() for p in PAGES}
DASH_ID = {p: uid() for p in PAGES}
HINT = {"Overview": "The story at a glance", "Where": "Countries and regions", "How": "Attack types, weapons, targets",
        "Who": "Perpetrator groups", "Notes": "About, data dictionary, method"}
SLOTS = {"Overview": TOP, "Where": TOP + SLOT, "How": TOP + 2 * SLOT, "Who": TOP + 3 * SLOT,
         "Notes": TOP + 4 * SLOT + 24, "PDF": TOP + 5 * SLOT + 24}


def text_button(x, y, w, h, page, caption, fg, bg, size=10, border=None):
    b = (f"<format attr='border-style' value='solid' /><format attr='border-width' value='1' /><format attr='border-color' value='{border}' />"
         if border else "<format attr='border-style' value='none' />")
    return zone(x, y, w, h,
                f"type-v2='dashboard-object'><button action='tabdoc:goto-sheet window-id=&quot;{WIN[page]}&quot;' button-type='text'>"
                f"<button-visual-state><caption>{escape(caption)}</caption>"
                f"<button-caption-font-style bold='true' fontcolor='{fg}' fontname='{FONT_B}' fontsize='{size}' />"
                f"<format attr='background-color' value='{bg}' />{b}</button-visual-state></button>"
                f"<zone-style><format attr='margin' value='0' /></zone-style></zone>")


def icon_button(x, y, s, page, on):
    return zone(x, y, s, s,
                f"type-v2='dashboard-object'><button action='tabdoc:goto-sheet window-id=&quot;{WIN[page]}&quot;'>"
                f"<button-visual-state><image-path>Image/nav_{page.lower()}_{'on' if on else 'off'}.png</image-path>"
                f"<tooltip-text>{page}: {HINT[page]}</tooltip-text></button-visual-state></button>"
                f"<zone-style><format attr='margin' value='0' /></zone-style></zone>")


def peek_button(x, y, w, h, page, tip):
    """Transparent navigation button over a peek chart: a click opens the page with the full chart."""
    return zone(x, y, w, h,
                f"type-v2='dashboard-object'><button action='tabdoc:goto-sheet window-id=&quot;{WIN[page]}&quot;'>"
                f"<button-visual-state><image-path>Image/clear.png</image-path><tooltip-text>{escape(tip)}</tooltip-text></button-visual-state></button>"
                f"<zone-style><format attr='margin' value='0' /></zone-style></zone>")


def pdf_button(x, y, s, page):
    return zone(x, y, s, s,
                f"type-v2='dashboard-object'><button action='' button-click-action-metadata='pdf'>"
                f"<export-button-action>tabdoc:abstract-dashboard-button-export-wrapper dashboard-button-export-type=&quot;pdf&quot; "
                f"dashboarddoc-id=&quot;{DASH_ID[page]}&quot;</export-button-action>"
                f"<button-visual-state><image-path>Image/nav_pdf_off.png</image-path><tooltip-text>Download this page as a PDF</tooltip-text>"
                f"</button-visual-state></button><zone-style><format attr='margin' value='0' /></zone-style></zone>")


def nav(active):
    z = [ctext(RAIL_X, M, RAIL_W, 18, "GTD", INK, FONT_X, 12), ctext(RAIL_X, M + 18, RAIL_W, 14, "2000 to 2020", MUTED, FONT, 7)]
    z.append(zone(RAIL_X, RAIL_Y, RAIL_W, RAIL_H,
                  f"is-scaled='1' param='Image/rail_{active.lower()}.png' type-v2='bitmap'><zone-style><format attr='margin' value='0' /></zone-style></zone>"))
    for p, off in SLOTS.items():
        y = RAIL_Y + off
        ix = RAIL_X + (RAIL_W - 26) // 2
        z.append(pdf_button(ix, y + 11, 26, active) if p == "PDF" else icon_button(ix, y + 11, 26, p, p == active))
        z.append(ctext(RAIL_X, y + 42, RAIL_W, 14, p, INK if p == active else MUTED, FONT_B if p == active else FONT))
    return z


def header(kicker, title, w=CW):
    return [text(X0, Y_TITLE, w, 62, run_(kicker.upper(), ACCENT, 9, FONT_X) + NL + run_(title, INK, 24, FONT_X))]


def footer(note):
    return [text(X0, Y_FOOT, CW, 16, run_(note, MUTED, 8, FONT))]


SRC_NOTE = ("Source: START, Global Terrorism Database, June 2022 release, events from 2000 to 2020. Missing death counts "
            "(4.6% of events) are counted as 0, so totals are lower bounds. Notes has the full method.")


def outline(x, y, w, h, bg, border):
    return zone(x, y, w, h, f"type-v2='empty'><zone-style><format attr='border-color' value='{border}' /><format attr='border-style' value='solid' />"
                f"<format attr='border-width' value='1' /><format attr='background-color' value='{bg}' /><format attr='margin' value='0' /></zone-style></zone>")


def track(z, x, y, w, h):
    """Background of a segmented control, 2px larger than the sheets on it."""
    z.append(box(x - 2, y - 2, w + 4, h + 4, TRACK))


def control_bar(z):
    """Filter toolbar: same place and size on Where, How and Who. Each control is one segmented track:
    inactive options blend into the track and only the active option is filled red."""
    h, sh, sw = 56, 24, 112
    sy = Y_BAR + (h - sh) // 2
    z.append(outline(X0, Y_BAR, CW, h, TB_BG, "#3a3936"))
    z.append(text(X0 + P, sy + 4, 56, 16, run_("REGION", ACCENT, 8, FONT_X), bg=TB_BG))
    x = X0 + P + 64
    track(z, x, sy, 5 * sw, sh)
    z.append(sheet_zone("Region Reset", x, sy, sw, sh))
    z.append(sheet_zone("Region Picker", x + sw, sy, 4 * sw, sh))
    xd = x + 5 * sw + 22
    z.append(box(xd, Y_BAR + 14, 1, h - 28, RULE))
    z.append(text(xd + 20, sy + 4, 44, 16, run_("YEARS", ACCENT, 8, FONT_X), bg=TB_BG))
    z.append(sheet_zone("Year Range", xd + 68, sy, 84, sh))
    track(z, xd + 160, sy, 84, sh)
    z.append(sheet_zone("Year Reset", xd + 160, sy, 84, sh))
    bx = xd + 160 + 84 + 18
    z.append(sheet_zone("Year Brush", bx, Y_BAR + 8, X1 - P - bx, h - 16))


def kpi_row(z, names, x, y, w, h=76, sparks=None, stack=False):
    n = len(names)
    tw = (w - (n - 1) * G) // n
    for i, nm in enumerate(names):
        cx = x + i * (tw + G)
        card(z, cx, y, tw, h)
        if sparks and stack:
            z.append(sheet_zone(nm, cx + P, y + 6, tw - 2 * P, 56))
            z.append(sheet_zone(sparks[i][0], cx + P, y + 62, tw - 2 * P, h - 62 - 12))
        elif sparks:
            sw = (tw - 2 * P) * 45 // 100
            z.append(sheet_zone(nm, cx + P, y + 8, tw - 2 * P - sw - 12, h - 16))
            z.append(sheet_zone(sparks[i][0], cx + tw - P - sw, y + P, sw, h - 2 * P))
            if sparks[i][1]:
                z.append(peek_button(cx + tw - P - sw, y + P, sw, h - 2 * P, sparks[i][1], sparks[i][2]))
        else:
            z.append(sheet_zone(nm, cx + P, y + 6, tw - 2 * P, h - 12))


dash_zones, dash_sheets = {}, {}

# --- Overview ---
z = nav("Overview")
z += header("Overview", "Deaths peaked in 2014; by 2020, 86% were in South Asia and Sub-Saharan Africa")
z.append(text(X0, Y_DEK, CW - 400, 22,
              run_("Deaths rose fivefold from 2011 to 2014, when the ", MUTED, 11, FONT)
              + run_("Middle East and North Africa", PALE, 11) + run_(" had 45% of them.", MUTED, 11, FONT)))
z.append(text(X1 - 380, Y_DEK, 380, 22,
              run_("Totals for ", MUTED, 10, FONT, align=2)
              + f"<run fontalignment='2' fontcolor='{INK}' fontname='{FONT_B}' fontsize='10'><![CDATA[<{PR['Year shown']}>]]></run>"
              + run_(", ", MUTED, 10, FONT, align=2)
              + f"<run fontalignment='2' fontcolor='{INK}' fontname='{FONT_B}' fontsize='10'><![CDATA[<{PR['Region pick']}>]]></run>"))
OV_PEEKS = [("Spark Deaths", "Where", "See where these deaths happened (Where page)"),
            ("Spark Attacks", "How", "See the attack-type chart (How page)"),
            ("Spark Wounded", "How", "See who was hit (How page)"),
            ("Spark Per Attack", "Who", "See deaths per attack by group (Who page)")]
OV_SPARKS = [p_[0] for p_ in OV_PEEKS]
KH = 88
kpi_row(z, ["KPI Deaths", "KPI Attacks", "KPI Wounded", "KPI Per Attack"], X0, Y_BAR, CW, h=KH, sparks=OV_PEEKS)
HW = 800
BY = Y_BAR + KH + G
BH = 408
ix, iy, iw, ih = card(z, X0, BY, HW, BH, "Deaths per year", "red = peak year", live=True)
z.append(sheet_zone("Year Note", ix, iy - 2, iw, 22))
z.append(sheet_zone("Deaths by Year", ix, iy + 28, iw, ih - 28))
RX = X0 + HW + G
ix, iy, iw, ih = card(z, RX, BY, X1 - RX, BH, "Share of deaths", live=True, title_w=X1 - RX - 2 * P - 92)
track(z, ix + iw - 84, BY + 16, 84, 20)
z.append(sheet_zone("Overview Reset", ix + iw - 84, BY + 16, 84, 20))
z.append(sheet_zone("Region Legend", ix, iy - 4, iw, 24))
z.append(sheet_zone("Regional Share", ix, iy + 22, iw, ih - 22 - 46))
z.append(text(ix, iy + ih - 34, iw, 34,
              run_("Middle East and North Africa", PALE, 10) + run_(" fell from 56% of deaths in 2016 to 12% in 2020.", MUTED, 10, FONT), bg=CARD))
cards = [
    ("Where", "44%", "of deaths were in Iraq and Afghanistan. The ten deadliest countries account for 78.5%.", "Open the map"),
    ("How", "43%", "of deaths came from bombings. Hijackings and hostage sieges killed nearly 4x as many people per attack.", "Compare attack types"),
    ("Who", "1 in 4", "deaths has no known perpetrator. Four named groups caused 40%.", "See the groups"),
]
CWD = (CW - 2 * G) // 3
FY = BY + BH + G
for i, (pg, big, body, cta) in enumerate(cards):
    x = X0 + i * (CWD + G)
    ix, iy, iw, ih = card(z, x, FY, CWD, Y_END - FY)
    z.append(text(ix, iy, iw, 58, run_(pg.upper(), ACCENT, 9, FONT_X) + NL + run_(big, INK, 26, FONT_X), bg=CARD))
    z.append(text(ix, iy + 62, iw, ih - 62 - 40, run_(body, MUTED, 10, FONT), bg=CARD))
    z.append(text_button(ix, iy + ih - 30, 188, 30, pg, cta + "  \u2192", ACCENT, CARD, size=10, border=ACCENT))
z += footer(SRC_NOTE)
dash_zones["Overview"] = z
dash_sheets["Overview"] = ["KPI Deaths", "KPI Attacks", "KPI Wounded", "KPI Per Attack", "Year Note", "Deaths by Year",
                           "Regional Share", "Region Legend", "Overview Reset"] + OV_SPARKS

# --- Where ---
z = nav("Where")
z += header("Where", "Iraq and Afghanistan: 44% of all deaths since 2000")
z.append(sheet_zone("Where Headline", X0, Y_DEK, CW, 22))
control_bar(z)
MW = 740
ix, iy, iw, ih = card(z, X0, Y_BODY, MW, Y_END - Y_BODY, "Deaths by country", "circle area = Rank by measure", live=True)
z.append(sheet_zone("Deaths by Country", ix, iy, iw, ih))
RX = X0 + MW + G
RW = X1 - RX
WHERE_SPARKS = [("Spark Where Deaths", None, ""), ("Spark Where Attacks", None, ""), ("Spark Where Countries", None, "")]
kpi_row(z, ["KPI Where Deaths", "KPI Where Attacks", "KPI Where Countries"], RX, Y_BODY, RW, h=104, sparks=WHERE_SPARKS, stack=True)
TY = Y_BODY + 104 + G
ix, iy, iw, ih = card(z, RX, TY, RW, 300, "Top ten countries", title_w=RW - 2 * P - 224)
track(z, ix + iw - 216, TY + 16, 216, 20)
z.append(sheet_zone("Rank By", ix + iw - 216, TY + 16, 216, 20))
z.append(sheet_zone("Top Countries", ix, iy, iw, ih))
SY = TY + 300 + G
ix, iy, iw, ih = card(z, RX, SY, RW, Y_END - SY, "Middle East deaths fell 87% from 2016 to 2020")
z.append(sheet_zone("Region Slope", ix, iy - 4, iw, ih + 4))
z += footer(SRC_NOTE)
dash_zones["Where"] = z
dash_sheets["Where"] = ["Where Headline", "Region Picker", "Year Brush", "Year Range", "Region Reset", "Year Reset", "Deaths by Country", "KPI Where Deaths", "KPI Where Attacks",
                        "KPI Where Countries", "Top Countries", "Region Slope", "Rank By"] + [x[0] for x in WHERE_SPARKS]

# --- How ---
z = nav("How")
z += header("How", "Bombings drive 43% of deaths; hijackings are nearly 4x deadlier per attack")
z.append(sheet_zone("How Headline", X0, Y_DEK, CW, 22))
control_bar(z)
LW = 740
SH = 384
ix, iy, iw, ih = card(z, X0, Y_BODY, LW, SH, "How often vs how deadly", "size = deaths, red = bombings", live=True)
z.append(sheet_zone("Attack Lethality", ix, iy, iw, ih))
KY = Y_BODY + SH + G
HOW_SPARKS = [("Spark How Deaths", None, ""), ("Spark How Attacks", None, ""), ("Spark How Per Attack", None, "")]
kpi_row(z, ["KPI How Deaths", "KPI How Attacks", "KPI How Per Attack"], X0, KY, LW, h=104, sparks=HOW_SPARKS, stack=True)
WY = KY + 104 + G
ix, iy, iw, ih = card(z, X0, WY, LW, Y_END - WY, "Deaths by weapon", "share of deaths")
z.append(sheet_zone("Weapon Mix", ix, iy, iw, ih))
RX = X0 + LW + G
ix, iy, iw, ih = card(z, RX, Y_BODY, X1 - RX, Y_END - Y_BODY, "Who was hit", "share of deaths by target")
z.append(text(ix, iy - 4, iw, 34, run_("bar = share of deaths   ", ACCENT, 9, FONT) + run_("| ", INK, 9) + run_("= share of attacks", MUTED, 9, FONT) + NL
              + run_("bar past the tick = deadlier than its share of attacks", MUTED, 9, FONT), bg=CARD))
z.append(sheet_zone("Targets", ix, iy + 34, iw, ih - 34 - 48))
z.append(text(ix, iy + ih - 40, iw, 40, run_("All regions, 2000 to 2020: the military drew 18% of attacks but 26% of deaths, the widest gap of any target.", MUTED, 9, FONT), bg=CARD))
z += footer(SRC_NOTE)
dash_zones["How"] = z
dash_sheets["How"] = ["How Headline", "Region Picker", "Year Brush", "Year Range", "Region Reset", "Year Reset", "Attack Lethality", "KPI How Deaths", "KPI How Attacks",
                      "KPI How Per Attack", "Weapon Mix", "Targets"] + [x[0] for x in HOW_SPARKS]

# --- Who ---
z = nav("Who")
z += header("Who", "Four groups behind 40% of deaths, each peaking in a different year")
z.append(sheet_zone("Who Headline", X0, Y_DEK, CW, 22))
control_bar(z)
ix, iy, iw, ih = card(z, X0, Y_BODY, CW, 56)
z.append(sheet_zone("Group Profile", ix, iy - 8, iw - 320, ih + 16))
z.append(text(ix + iw - 300, iy, 90, 16, run_("Deaths per year", MUTED, 8, FONT), bg=CARD))
z.append(sheet_zone("Profile Trend", ix + iw - 200, iy - 6, 200, ih + 12))
HY = Y_BODY + 56 + G
HH = 300
ix, iy, iw, ih = card(z, X0, HY, CW, HH, "Deaths per year, eight deadliest named groups",
                      f"brighter = more deaths, {UP} = each group's deadliest year")
z.append(sheet_zone("Group Heatmap", ix, iy, iw, ih))
BY2 = HY + HH + G
HW2 = (CW - G) // 2
ix, iy, iw, ih = card(z, X0, BY2, HW2, Y_END - BY2, "No known perpetrator", "share of deaths by year")
half = (iw - G) // 2
z.append(sheet_zone("KPI Unattributed Deaths", ix, iy - 6, half, 60))
z.append(sheet_zone("KPI Unattributed Attacks", ix + half + G, iy - 6, half, 60))
z.append(sheet_zone("Unattributed Note", ix, iy + 56, iw, 20))
z.append(sheet_zone("Unattributed Trend", ix, iy + 80, iw, ih - 80))
ix, iy, iw, ih = card(z, X0 + HW2 + G, BY2, HW2, Y_END - BY2, "Deaths per attack", "same eight groups; red = four deadliest overall")
z.append(sheet_zone("Group Lethality", ix, iy, iw, ih))
z += footer(SRC_NOTE)
dash_zones["Who"] = z
dash_sheets["Who"] = ["Who Headline", "Region Picker", "Year Brush", "Year Range", "Region Reset", "Year Reset", "Group Profile", "Group Heatmap", "Profile Trend", "KPI Unattributed Deaths",
                      "KPI Unattributed Attacks", "Unattributed Trend", "Unattributed Note", "Group Lethality"]


# --- Notes ---
def para(head, lines, size=10):
    out = run_(head.upper(), ACCENT, 9, FONT_X)
    for ln in lines:
        out += NL + NL + run_(escape(ln), PALE, size, FONT)
    return out


z = nav("Notes")
C3 = (CW - 2 * G) // 3
z += header("Notes", "About this dashboard", CW - C3 - G)
z.append(text(X0, Y_DEK, CW - C3 - G, 22, run_("What it covers, where the data comes from, how each number was made, and what it cannot tell you.", MUTED, 11, FONT)))
C3 = (CW - 2 * G) // 3
# version card in the header's empty right side
ix, iy, iw, ih = card(z, X0 + 2 * (C3 + G), Y_TITLE, C3, Y_BAR - G - Y_TITLE)
z.append(text(ix, iy - 4, iw, ih + 8, run_("VERSION 11, DECEMBER 2026", ACCENT, 8, FONT_X) + NL
              + run_("Individual project by Welch Allyn Vocal", INK, 10, FONT_B) + NL
              + run_("github.com/wafvocal/gtd-terrorism-dashboard", MUTED, 9, FONT), bg=CARD))
R1H = 196
rows = [
    ("About", ["Who dies in terrorist attacks, where and how, from 2000 to 2020, using 139,872 events from the Global Terrorism Database.",
               "Written for students, analysts and NGO staff who need the main patterns at a glance and the detail one click away."]),
    ("Questions it answers", ["When were attacks deadliest, and where did the toll move?",
                              "Which countries, attack types, weapons and targets account for the deaths?",
                              "Which groups were responsible, and how many deaths are unattributed?"]),
    ("How to use", ["The icons on the left switch pages; the download icon saves a PDF.",
                    "Region and year controls apply to Where, How and Who; All resets them. Click a chart to filter the rest of its page.",
                    "Small charts open the page with the full chart."]),
]
for i, (h_, ls) in enumerate(rows):
    ix, iy, iw, ih = card(z, X0 + i * (C3 + G), Y_BAR, C3, R1H)
    z.append(text(ix, iy, iw, ih, para(h_, ls), bg=CARD))
R2 = Y_BAR + R1H + G
R2H = 268
DW = 2 * C3 + G
ix, iy, iw, ih = card(z, X0, R2, DW, R2H, "Data dictionary", "fields used, 2000 to 2020")
dict_rows = [("Field", "Type", "Distinct values", "Example", "Used for"),
             ("Year", "whole number", "21", "2014", "Time axis, year range"),
             ("Region", "text", "12", "South Asia", "Region filter, share chart"),
             ("Country", "text", "171", "Iraq", "Map, country ranking"),
             ("Attack type", "text", "9", "Bombing/Explosion", "Scatter"),
             ("Weapon", "text", "12", "Explosives", "Weapon mix"),
             ("Target", "text", "22", "Military", "Who was hit (bullet bars)"),
             ("Perpetrator group", "text", "1,686", "Taliban", "Heatmap, group profile"),
             ("Deaths", "number", "4.6% missing", "0 to 1,700 per event", "Every death total"),
             ("Wounded", "number", "8.3% missing", "0 to 10,878 per event", "Wounded total")]
colx = [0, 150, 260, 370, 560]
colw_ = [150, 110, 110, 190, iw - 560]
for c in range(5):
    runs_ = ""
    for r, row in enumerate(dict_rows):
        head_ = r == 0
        runs_ += (NL if r else "") + run_(escape(row[c]), INK if head_ else (PALE if c == 0 else MUTED), 10, FONT_B if head_ or c == 0 else FONT)
    z.append(text(ix + colx[c], iy, colw_[c], ih, runs_, bg=CARD))
ix, iy, iw, ih = card(z, X0 + DW + G, R2, C3, R2H, "Data at a glance")
glance = [("139,872", "events per year", "Glance Events", "Overview", "See the yearly totals (Overview page)"),
          ("339,137", "deaths by region", "Glance Regions", "Overview", "See the regional share (Overview page)"),
          ("171", "countries", "Glance Map", "Where", "See the map (Where page)"),
          ("1,686", "groups; top four", "Glance Top Groups", "Who", "See the groups (Who page)")]
GW, GH = (iw - 16) // 2, (ih - 16) // 2
for j, (n_, l_, sh_, pg_, tip_) in enumerate(glance):
    gx, gy = ix + (j % 2) * (GW + 16), iy + (j // 2) * (GH + 16)
    z.append(text(gx, gy, GW, 22, run_(n_, INK, 13, FONT_X) + run_("  " + l_, MUTED, 8, FONT), bg=CARD))
    z.append(sheet_zone(sh_, gx, gy + 26, GW, GH - 26))
    z.append(peek_button(gx, gy + 26, GW, GH - 26, pg_, tip_))
R3 = R2 + R2H + G
for i, (h_, ls) in enumerate([
        ("Method", ["Events before 2000 are left out. Missing death and wounded counts are counted as 0, so totals are lower bounds. The light trend lines are straight-line fits on each side of a peak: they describe, they do not forecast.",
                    "Every number in a title, note or card was recomputed in Python before it went on a page.",
                    "Region groups keep the three regions with the most deaths and combine the other nine."]),
        ("Caveats", ["17.2% of events are coded as doubtful terrorism and stay in. Deaths include perpetrators.",
                     "Unknown perpetrator means the GTD could not attribute the attack. Counts follow news coverage, which varies by country and year.",
                     "49.1% of events record no deaths, so deaths per attack averages over many attacks that killed no one."])]):
    ix, iy, iw, ih = card(z, X0 + i * (C3 + G), R3, C3, Y_END - R3)
    z.append(text(ix, iy, iw, ih, para(h_, ls, 9), bg=CARD))
ix, iy, iw, ih = card(z, X0 + 2 * (C3 + G), R3, C3, Y_END - R3, "How complete is the data?", "% of events coded unknown")
z.append(text(ix, iy - 4, iw, 16, run_("\u25a0 perpetrator  ", MUTED, 8, FONT) + run_("\u25a0 weapon  ", PALE, 8, FONT) + run_("\u25a0 attack type", HIGH, 8, FONT), bg=CARD))
iy, ih = iy + 16, ih - 16
z.append(sheet_zone("Data Completeness", ix, iy, iw, ih))
z += footer("Data: National Consortium for the Study of Terrorism and Responses to Terrorism (START), Global Terrorism Database, June 2022 release.")
dash_zones["Notes"] = z
dash_sheets["Notes"] = ["Glance Events", "Glance Regions", "Glance Map", "Glance Top Groups", "Data Completeness"]


def dashboard(name, zs):
    ids = [int(i) for i in re.findall(r"id='(\d+)' [^>]*type-v2='text'", "".join(zs))]
    va = "".join(f"<format attr='vertical-align' id='dash-text_{i}' value='top' />" for i in ids)
    return (f"<dashboard name='{name}'>"
            f"<style><style-rule element='table'><format attr='background-color' value='{PAPER}' /></style-rule>"
            f"<style-rule element='dash-text'>{va}</style-rule></style>"
            f"<size maxheight='{H_PX}' maxwidth='{W_PX}' minheight='{H_PX}' minwidth='{W_PX}' sizing-mode='fixed' />"
            f"<zones><zone h='100000' id='4' type-v2='layout-basic' w='100000' x='0' y='0'>{''.join(zs)}</zone></zones>"
            f"<simple-id uuid='{DASH_ID[name]}' /></dashboard>")


dash = "<dashboards>" + "".join(dashboard(p, dash_zones[p]) for p in PAGES) + "</dashboards>"


# ===================== actions =====================
def filter_action(aid, caption, dashb, source, targets):
    excl = [s for s in dash_sheets[dashb] if s not in targets]
    return (f"<action caption='{caption}' name='[Action_rb_{aid}]'><activation auto-clear='true' type='on-select' />"
            f"<source dashboard='{dashb}' type='sheet' worksheet='{source}' />"
            f"<command command='tsc:tsl-filter'><param name='special-fields' value='all' /><param name='target' value='{dashb}' />"
            f"<param name='exclude' value='{','.join(excl)}' /></command></action>")


def highlight_action(aid, caption, dashb, field, keep, on="on-select"):
    excl = [x for x in dash_sheets[dashb] if x not in keep]
    return (f"<action caption='{caption}' name='[Action_rb_{aid}]'><activation type='{on}' />"
            f"<source dashboard='{dashb}' type='sheet' /><command command='tsc:brush'>"
            f"<param name='exclude' value='{','.join(excl)}' />"
            f"<param name='field-captions' value='{field}' /><param name='target' value='{dashb}' /></command></action>")


KEEP = {"Rank by": "s:LROOT:Deaths", "Region pick": "s:LROOT:All regions", "Start year": "i:2000", "End year": "i:2020", "Year pick": "i:0",
        "Year shown": "s:LROOT:2000 to 2020"}


def param_action(aid, caption, dashb, source, field, param, agg, clear):
    return (f"<edit-parameter-action caption='{caption}' name='[Action_rb_{aid}]'><activation type='on-select' />"
            f"<source dashboard='{dashb}' type='sheet' worksheet='{source}' /><agg-type type='{agg}' />"
            + (f"<clear-option type='assign-fixed-value' value='{clear}' />" if clear else f"<clear-option type='do-nothing' value='{KEEP[param]}' />") +
            f"<params><param name='source-field' value='{field}' /><param name='target-parameter' value='{PR[param]}' /></params>"
            "</edit-parameter-action>")


WK = ["KPI Where Deaths", "KPI Where Attacks", "KPI Where Countries"] + [x[0] for x in WHERE_SPARKS]
HK = ["KPI How Deaths", "KPI How Attacks", "KPI How Per Attack"] + [x[0] for x in HOW_SPARKS]
acts = [
    filter_action("w_map", "Where: country on the map filters the totals", "Where", "Deaths by Country", WK),
    filter_action("w_bar", "Where: country bar filters the totals", "Where", "Top Countries", WK),
    highlight_action("w_hl", "Where: highlight the country", "Where", "Country", ["Deaths by Country", "Top Countries"]),
    filter_action("h_att", "How: attack type filters the page", "How", "Attack Lethality", ["Weapon Mix", "Targets"] + HK),
    filter_action("h_wpn", "How: weapon filters the page", "How", "Weapon Mix", ["Attack Lethality", "Targets"] + HK),
    filter_action("h_tgt", "How: target filters the page", "How", "Targets", ["Attack Lethality", "Weapon Mix"] + HK),
    filter_action("y_hm", "Who: heatmap group sets the profile", "Who", "Group Heatmap", ["Group Profile", "Profile Trend"]),
    filter_action("y_dot", "Who: dot plot group sets the profile", "Who", "Group Lethality", ["Group Profile", "Profile Trend"]),
    highlight_action("y_hl", "Who: highlight the group", "Who", "Perpetrator group", ["Group Heatmap", "Group Lethality"], "on-hover"),
]
def goto_action(aid, caption, dashb, source, target):
    return (f"<action caption='{caption}' name='[Action_rb_{aid}]'><activation type='on-select' />"
            f"<source dashboard='{dashb}' type='sheet' worksheet='{source}' />"
            f"<command command='tabdoc:goto-sheet'><param name='target' value='{target}' /></command></action>")


pacts = [param_action("o_year", "Overview: pick a year", "Overview", "Deaths by Year", YQ, "Year pick", "max", "i:0"),
         param_action("o_ylab", "Overview: year label", "Overview", "Deaths by Year", R("ystr"), "Year shown", "attr", "s:LROOT:2000 to 2020"),
         param_action("o_reg", "Overview: region from the share chart", "Overview", "Regional Share", R("rgroup"), "Region pick", "attr", None),
         param_action("o_leg", "Overview: region from the legend", "Overview", "Region Legend", R("rgroup"), "Region pick", "attr", None),
         param_action("o_rr", "Overview: all regions", "Overview", "Overview Reset", R("allr"), "Region pick", "attr", None)]
for pg in ("Where",):
    pacts.append(param_action(f"{pg}_rank", f"{pg}: rank by", pg, "Rank By", R("rankopt"), "Rank by", "attr", None))
for pg in ("Where", "How", "Who"):
    pacts += [param_action(f"{pg}_reg", f"{pg}: pick a region", pg, "Region Picker", R("rgroup"), "Region pick", "attr", None),
              param_action(f"{pg}_y0", f"{pg}: first year", pg, "Year Brush", YQ, "Start year", "min", None),
              param_action(f"{pg}_y1", f"{pg}: last year", pg, "Year Brush", YQ, "End year", "max", None),
              param_action(f"{pg}_rr", f"{pg}: all regions", pg, "Region Reset", R("allr"), "Region pick", "attr", None),
              param_action(f"{pg}_yr0", f"{pg}: all years (start)", pg, "Year Reset", R("ymin"), "Start year", "min", None),
              param_action(f"{pg}_yr1", f"{pg}: all years (end)", pg, "Year Reset", R("ymax"), "End year", "max", None)]
actions = "<actions>" + "".join(acts) + "".join(pacts) + "</actions>"

CARDS = ("<cards><edge name='left'><strip size='160'><card type='pages' /><card type='filters' /><card type='marks' /></strip></edge>"
         "<edge name='top'><strip size='2147483647'><card type='columns' /></strip><strip size='2147483647'><card type='rows' /></strip>"
         "<strip size='31'><card type='title' /></strip></edge></cards>")


def dwin(p):
    vps = "".join(f"<viewpoint name='{n}'><zoom type='entire-view' /></viewpoint>" for n in dash_sheets[p])
    vps = f"<viewpoints>{vps}</viewpoints>" if vps else "<viewpoints />"
    return f"<window class='dashboard' maximized='true' name='{p}'>{vps}<active id='-1' /><simple-id uuid='{WIN[p]}' /></window>"


windows = ("<windows source-height='30'>" + "".join(dwin(p) for p in PAGES[1:] + PAGES[:1])
           + "".join(f"<window class='worksheet' hidden='true' maximized='true' name='{n}'>{CARDS}<simple-id uuid='{uid()}' /></window>" for n in sheets)
           + "</windows>")

# ===================== assemble =====================
src = open(SRC, encoding="utf-8").read()
head = src[: src.index("<datasources>")]
head = re.sub(r"<color-palette custom='true'.*?</color-palette>", "", head, flags=re.S)
head = head.replace("<AutoCreateAndUpdateDSDPhoneLayouts />",
                    "<AutoCreateAndUpdateDSDPhoneLayouts />\n    <BasicButtonObject />\n"
                    "    <BasicButtonObjectTextSupport ignorable='true' predowngraded='true' />\n    <DashboardExportButton />\n    <NavigationAction />", 1)
head += "<style><style-rule element='animation'><format attr='animation-on' value='ao-on' /></style-rule></style>"
ds = src[src.index("<datasources>"): src.index("</datasources>") + len("</datasources>")]
ds = re.sub(r"directory='[^']*'", "directory='data'", ds)   # no local machine paths in the published workbook
ds = re.sub(r"<datasource hasconnection='false' inline='true' name='Parameters'.*?</datasource>",
            "<datasource hasconnection='false' inline='true' name='Parameters' version='18.1'><aliases enabled='yes' />"
            + "".join(param_col(p) for p in PARAMS) + "</datasource>", ds, count=1, flags=re.S)
ds = re.sub(r"<style>\s*<style-rule element='mark'>.*?</style>", ds_palette(), ds, count=1, flags=re.S)
for old, new in [
    ("<column caption='Year' datatype='integer' name='[iyear]' role='measure' type='quantitative' />", COLS["iyear"]),
    ("<column caption='Number of Fatalities' datatype='real' name='[nkill]' role='measure' type='quantitative' />", COLS["nkill"]),
    ("<column caption='Nwound' datatype='real' name='[nwound]' role='measure' type='quantitative' />", COLS["nwound"]),
    ("<column caption='Region Txt' datatype='string' name='[region_txt]' role='dimension' type='nominal' />", COLS["region"]),
    ("<column caption='Target Groups' datatype='string' name='[targtype1_txt]' role='dimension' type='nominal' />", COLS["target"]),
    ("<column caption='Attack Type' datatype='string' name='[attacktype1_txt]' role='dimension' type='nominal' />", COLS["attack"]),
    ("<column caption='Gname' datatype='string' name='[gname]' role='dimension' type='nominal' />", COLS["gname"]),
    ("<column caption='Terrorism Attacks' datatype='table'", "<column caption='Attacks' datatype='table'"),
]:
    assert old in ds, old
    ds = ds.replace(old, new, 1)
anchor = "<column caption='Weapon Type' datatype='string' name='[weaptype1_txt]' role='dimension' type='nominal' />"
assert anchor in ds
ds = ds.replace(anchor, COLS["weapon"] + "".join(calc_col(k) for k in C)
                + "".join(calc_inst(k) for k in C if C[k]["role"] == "dimension") + INST["gname"], 1)
mapsrc = "<mapsources><mapsource name='Tableau' /></mapsources>"

out = head + ds + mapsrc + actions + "<worksheets>" + "".join(sheets.values()) + "</worksheets>" + dash + windows + "</workbook>\n"
open(OUT, "w", encoding="utf-8").write(out)
print("wrote", OUT, len(out), "sheets", len(sheets), "calcs", len(C))
