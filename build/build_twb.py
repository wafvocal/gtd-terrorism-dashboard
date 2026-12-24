"""Build the rebuilt GTD workbook (multi-page) from the original's data source.

Keeps the original datasource block (the packaged extract) and replaces every
worksheet, dashboard and window with new definitions. Five dashboards share a
left icon rail (image buttons from pkg/Image): Overview, Where, How, Who, Notes.
Each page uses chart types the others do not repeat side by side.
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

PAPER, INK, MUTED, GREY, ACCENT, HIGH = "#121212", "#f2efe9", "#8c8a85", "#55534f", "#d7263d", "#f2a07b"
PALE, MID, CARD, RULE, RAIL = "#d8d4cc", "#6e6c68", "#1b1b1a", "#2a2a28", "#171716"
TT_INK, TT_MUTED = "#1a1a1a", "#6b6966"          # tooltips render on Tableau's white tooltip card
FONT, FONT_B, FONT_X = "Tableau Book", "Tableau Semibold", "Tableau Bold"
W_PX, H_PX = 1400, 960
ISIL = "Islamic State of Iraq and the Levant (ISIL)"


def f(name):
    return f"[{DS}].[{name}]"


def uid():
    return "{" + str(uuid.uuid4()).upper() + "}"


def q(s):
    return f"&quot;{s}&quot;"


# ---------- columns ----------
COLS = {
    "iyear": "<column caption='Year' datatype='integer' name='[iyear]' role='dimension' type='ordinal' />",
    "nkill": "<column caption='Deaths' datatype='real' name='[nkill]' role='measure' type='quantitative' />",
    "region": "<column caption='Region' datatype='string' name='[region_txt]' role='dimension' type='nominal' />",
    "country": "<column caption='Country' datatype='string' name='[country_txt]' role='dimension' semantic-role='[Country].[ISO3166_2]' type='nominal' />",
    "attack": "<column caption='Attack type' datatype='string' name='[attacktype1_txt]' role='dimension' type='nominal' />",
    "target": "<column caption='Target' datatype='string' name='[targtype1_txt]' role='dimension' type='nominal' />",
    "gname": "<column caption='Perpetrator group' datatype='string' name='[gname]' role='dimension' type='nominal' />",
    "weapon": "<column caption='Weapon' datatype='string' name='[weaptype1_txt]' role='dimension' type='nominal' />",
    "nwound": "<column caption='Wounded' datatype='real' name='[nwound]' role='measure' type='quantitative' />",
    "obj": f"<column caption='Attacks' datatype='table' name='[__tableau_internal_object_id__].[{OBJ}]' role='measure' type='quantitative' />",
}
INST = {
    "year": "<column-instance column='[iyear]' derivation='None' name='[none:iyear:ok]' pivot='key' type='ordinal' />",
    "yearq": "<column-instance column='[iyear]' derivation='None' name='[none:iyear:qk]' pivot='key' type='quantitative' />",
    "sumk": "<column-instance column='[nkill]' derivation='Sum' name='[sum:nkill:qk]' pivot='key' type='quantitative' />",
    "region": "<column-instance column='[region_txt]' derivation='None' name='[none:region_txt:nk]' pivot='key' type='nominal' />",
    "country": "<column-instance column='[country_txt]' derivation='None' name='[none:country_txt:nk]' pivot='key' type='nominal' />",
    "attack": "<column-instance column='[attacktype1_txt]' derivation='None' name='[none:attacktype1_txt:nk]' pivot='key' type='nominal' />",
    "target": "<column-instance column='[targtype1_txt]' derivation='None' name='[none:targtype1_txt:nk]' pivot='key' type='nominal' />",
    "gname": "<column-instance column='[gname]' derivation='None' name='[none:gname:nk]' pivot='key' type='nominal' />",
    "weapon": "<column-instance column='[weaptype1_txt]' derivation='None' name='[none:weaptype1_txt:nk]' pivot='key' type='nominal' />",
    "sumw": "<column-instance column='[nwound]' derivation='Sum' name='[sum:nwound:qk]' pivot='key' type='quantitative' />",
    "cnt": f"<column-instance column='[__tableau_internal_object_id__].[{OBJ}]' derivation='Count' name='{CNT}' pivot='key' type='quantitative' />",
}

CALCS = {
    "peak": ("Peak years", "boolean", "dimension", "nominal", "[iyear] = 2014 OR [iyear] = 2015"),
    "rgroup": ("Region group", "string", "dimension", "nominal",
               f"IF [region_txt] = {q('Middle East &amp; North Africa')} OR [region_txt] = {q('South Asia')} "
               f"OR [region_txt] = {q('Sub-Saharan Africa')} THEN [region_txt] ELSE {q('Other regions')} END"),
    "dpa": ("Deaths per attack", "real", "measure", "quantitative", "SUM([nkill]) / COUNT([iyear])"),
    "peakv": ("Peak-year deaths", "real", "measure", "quantitative", "MAX({ FIXED [iyear] : SUM([nkill]) })"),
    "civ": ("Private citizens", "boolean", "dimension", "nominal", f"[targtype1_txt] = {q('Private Citizens &amp; Property')}"),
    "bomb": ("Bombing", "boolean", "dimension", "nominal", f"[attacktype1_txt] = {q('Bombing/Explosion')}"),
    "wgroup": ("Weapon group", "string", "dimension", "nominal",
               f"IF [weaptype1_txt] = {q('Explosives')} OR [weaptype1_txt] = {q('Firearms')} OR [weaptype1_txt] = {q('Unknown')} "
               f"THEN [weaptype1_txt] ELSE {q('Other')} END"),
    "wshare": ("Share of deaths", "real", "measure", "quantitative",
               f"SUM([nkill]) / MIN({{ EXCLUDE [{CALC_ID_W}] : SUM([nkill]) }})" if False else ""),
    "share": ("Share of the year's deaths", "real", "measure", "quantitative",
              "SUM([nkill]) / MIN({ FIXED [iyear] : SUM([nkill]) })"),
    "top4": ("Four deadliest groups", "boolean", "dimension", "nominal",
             f"[gname] = {q('Taliban')} OR [gname] = {q(ISIL)} OR [gname] = {q('Boko Haram')} OR [gname] = {q('Al-Shabaab')}"),
    "unk": ("Unattributed deaths", "real", "measure", "quantitative",
            f"SUM(IF [gname] = {q('Unknown')} THEN [nkill] ELSE 0 END) / SUM([nkill])"),
    "unka": ("Unattributed attacks", "real", "measure", "quantitative",
             f"SUM(IF [gname] = {q('Unknown')} THEN 1 ELSE 0 END) / COUNT([iyear])"),
}
PARAM = "[Parameters].[Region pick]"
ALL = q("All regions")
CALCS["inregion"] = ("In selected region", "boolean", "dimension", "nominal",
                     f"{PARAM} = {ALL} OR [Calculation_rb_rgroup] = {PARAM}")
CALCS["pickc"] = ("Region picker colour", "string", "dimension", "nominal",
                  f"IF {PARAM} = {ALL} OR [Calculation_rb_rgroup] = {PARAM} THEN [Calculation_rb_rgroup] ELSE {q('Not selected')} END")
CALCS["sel"] = ("Years shown", "string", "measure", "nominal",
                f"IF MIN([iyear]) = MAX([iyear]) THEN STR(MIN([iyear])) ELSE STR(MIN([iyear])) + {q(' to ')} + STR(MAX([iyear])) END")
CALCS["alabel"] = ("Attack label", "string", "dimension", "nominal",
                   f"CASE [attacktype1_txt] WHEN {q('Bombing/Explosion')} THEN {q('Bombing')} WHEN {q('Armed Assault')} THEN {q('Armed assault')} "
                   f"WHEN {q('Hostage Taking (Kidnapping)')} THEN {q('Kidnapping')} WHEN {q('Facility/Infrastructure Attack')} THEN {q('Facility attack')} "
                   f"WHEN {q('Unarmed Assault')} THEN {q('Unarmed assault')} WHEN {q('Hijacking')} THEN {q('')} "
                   f"WHEN {q('Hostage Taking (Barricade Incident)')} THEN {q('')} ELSE [attacktype1_txt] END")
CALC_ID = {k: f"Calculation_rb_{k}" for k in CALCS}
# EXCLUDE LODs respect dimension filters, so the share stays right when a region is picked
CALCS["wshare"] = ("Share of deaths", "real", "measure", "quantitative",
                   f"SUM([nkill]) / MIN({{ EXCLUDE [{CALC_ID['wgroup']}] : SUM([nkill]) }})")
DIM_CALCS = [k for k in CALCS if CALCS[k][2] == "dimension"]


def calc_col(k):
    cap, dt, role, typ, formula = CALCS[k]
    fmt = {"share": "p0%", "unk": "p0%", "unka": "p0.0%", "wshare": "p0%", "dpa": "n#,##0.00"}.get(k)
    dfmt = f" default-format='{fmt}'" if fmt else ""
    return (f"<column caption=\"{cap}\" datatype='{dt}'{dfmt} name='[{CALC_ID[k]}]' role='{role}' type='{typ}'>"
            f"<calculation class='tableau' formula='{formula}' /></column>")


def calc_inst(k):
    if CALCS[k][2] == "measure":
        t = "nk" if CALCS[k][1] == "string" else "qk"
        ty = "nominal" if t == "nk" else "quantitative"
        return f"<column-instance column='[{CALC_ID[k]}]' derivation='User' name='[usr:{CALC_ID[k]}:{t}]' pivot='key' type='{ty}' />"
    return f"<column-instance column='[{CALC_ID[k]}]' derivation='None' name='[none:{CALC_ID[k]}:nk]' pivot='key' type='nominal' />"


def calc_ref(k):
    if CALCS[k][2] == "measure":
        return f(f"usr:{CALC_ID[k]}:{'nk' if CALCS[k][1] == 'string' else 'qk'}")
    return f(f"none:{CALC_ID[k]}:nk")


def deps(cols, insts, calcs=()):
    calcs = list(calcs)
    if ("inregion" in calcs or "pickc" in calcs) and "rgroup" not in calcs:
        calcs.insert(0, "rgroup")
    if any(k in calcs for k in ("rgroup", "inregion", "pickc")) and "region" not in cols:
        cols = list(cols) + ["region"]
    body = "".join(COLS[c] for c in cols) + "".join(calc_col(k) for k in calcs)
    body += "".join(INST[i] for i in insts) + "".join(calc_inst(k) for k in calcs)
    out = f"<datasource-dependencies datasource='{DS}'>{body}</datasource-dependencies>"
    if any(PARAM in CALCS[k][4] for k in calcs):
        out = out + f"<datasource-dependencies datasource='Parameters'>{PARAM_COL}</datasource-dependencies>"
    return out


PARAM_COL = ("<column caption='Region pick' datatype='string' name='[Region pick]' param-domain-type='any' role='measure' "
             "type='nominal' value='&quot;All regions&quot;'><calculation class='tableau' formula='&quot;All regions&quot;' /></column>")
REGF = None  # set after CALC_ID


REGF = (f"<filter class='categorical' column='[{DS}].[none:{CALC_ID['inregion']}:nk]' context='true'>"
        f"<groupfilter function='member' level='[none:{CALC_ID['inregion']}:nk]' member='true' "
        f"user:ui-domain='database' user:ui-enumeration='inclusive' user:ui-marker='enumerate' /></filter>")

YEAR_FILTER = (f"<filter class='categorical' column='{f('none:iyear:ok')}'>"
               f"<groupfilter function='level-members' level='[none:iyear:ok]' user:ui-enumeration='all' user:ui-marker='enumerate' />"
               "</filter>")


def years_filter(*years):
    members = "".join(f"<groupfilter function='member' level='[none:iyear:ok]' member='{y}' />" for y in years)
    return (f"<filter class='categorical' column='{f('none:iyear:ok')}'>"
            f"<groupfilter function='union' user:ui-domain='database' user:ui-enumeration='inclusive' user:ui-marker='enumerate'>"
            f"{members}</groupfilter></filter>")


BASE_STYLE = f"""
<style-rule element='worksheet'>
  <format attr='font-family' value='{FONT}' /><format attr='color' value='{MUTED}' /><format attr='font-size' value='9' />
  <format attr='display-field-labels' scope='cols' value='false' /><format attr='display-field-labels' scope='rows' value='false' />
</style-rule>
<style-rule element='header'><format attr='border-style' value='none' /></style-rule>
<style-rule element='table'><format attr='background-color' value='{PAPER}' /></style-rule>
<style-rule element='gridline'>
  <format attr='line-visibility' scope='cols' value='off' /><format attr='line-visibility' scope='rows' value='off' />
</style-rule>
<style-rule element='zeroline'><format attr='line-visibility' value='off' /></style-rule>
<style-rule element='axis'><format attr='stroke-color' value='{PAPER}' /><format attr='tick-color' value='{PAPER}' /></style-rule>
<style-rule element='table-div'>
  <format attr='line-visibility' scope='cols' value='off' /><format attr='line-visibility' scope='rows' value='off' />
</style-rule>
<style-rule element='pane'><format attr='border-color' value='{PAPER}' /></style-rule>
<style-rule element='refline'><format attr='line-visibility' value='off' /></style-rule>
"""


def tr(text, color=INK, size=12, font=FONT_B):
    return f"<run fontcolor='{color}' fontname='{font}' fontsize='{size}'>{text}</run>"


def worksheet(name, view, style, pane, rows, cols):
    return (f"<worksheet name='{name}'><table><view>"
            f"<datasources><datasource caption='gtd_cleaned_for_tableau' name='{DS}' />"
            f"{'<datasource name=' + chr(39) + 'Parameters' + chr(39) + ' />' if '[Parameters]' in view else ''}</datasources>"
            f"{view}<aggregation value='true' /></view>"
            f"<style>{BASE_STYLE}{style}</style><panes>{pane}</panes>"
            f"<rows>{rows}</rows><cols>{cols}</cols></table>"
            f"<simple-id uuid='{uid()}' /></worksheet>")


def colormap(field, pairs):
    maps = "".join(f"<map to='{c}'><bucket>{b}</bucket></map>" for b, c in pairs)
    return f"<style-rule element='mark'><encoding attr='color' field='{field}' type='palette'>{maps}</encoding></style-rule>"


# ---------- tooltips: dark text on the white tooltip card, no command buttons ----------
def tt_run(text, bold=False, muted=False, size=10):
    b = " bold='true'" if bold else ""
    return f"<run{b} fontcolor='{TT_MUTED if muted else TT_INK}' fontname='{FONT_B if bold else FONT}' fontsize='{size}'>{text}</run>"


def tt_field(ref, bold=True, muted=False, size=10):
    return tt_run(f"<![CDATA[<{ref}>]]>", bold, muted, size)


def tooltip(*lines):
    """Each line is a list of runs; lines are joined with breaks."""
    body = NL.join("".join(line) for line in lines)
    return f"<customized-tooltip show-buttons='false'><formatted-text>{body}</formatted-text></customized-tooltip>"


def label(ref, color=MUTED, size=8):
    return (f"<customized-label><formatted-text><run fontcolor='{color}' fontsize='{size}'>"
            f"<![CDATA[<{ref}>]]></run></formatted-text></customized-label>")


NL = "<run>Æ&#10;</run>"
BOOL = [("true", ACCENT), ("false", GREY)]
REG = [(q("Middle East &amp; North Africa"), PALE), (q("Sub-Saharan Africa"), ACCENT),
       (q("South Asia"), HIGH), (q("Other regions"), GREY)]
WPN = [(q("Explosives"), ACCENT), (q("Firearms"), HIGH), (q("Unknown"), GREY), (q("Other"), MID)]


def ds_palette():
    out = "<style><style-rule element='mark'>"
    for k in ("peak", "civ", "bomb", "top4"):
        out += f"<encoding attr='color' field='[none:{CALC_ID[k]}:nk]' type='palette'>" + "".join(
            f"<map to='{c}'><bucket>{b}</bucket></map>" for b, c in BOOL) + "</encoding>"
    for k, pairs in (("rgroup", REG), ("wgroup", WPN), ("pickc", REG + [(q("Not selected"), "#2e2d2b")])):
        out += f"<encoding attr='color' field='[none:{CALC_ID[k]}:nk]' type='palette'>" + "".join(
            f"<map to='{c}'><bucket>{b}</bucket></map>" for b, c in pairs) + "</encoding>"
    return out + "</style-rule></style>"


def pane(mark, enc, extra="", size=None, labels=False, color=None, pid=None, xaxis=None, cull=True, extra_fmt=""):
    a = f" id='{pid}'" if pid is not None else ""
    a += f" x-axis-name='{xaxis}'" if xaxis else ""
    st = "<style><style-rule element='mark'>"
    st += f"<format attr='mark-labels-show' value='{'true' if labels else 'false'}' />"
    if labels and cull:
        st += "<format attr='mark-labels-cull' value='true' />"
    if size:
        st += f"<format attr='size' value='{size}' />"
    if color:
        st += f"<format attr='mark-color' value='{color}' />"
    st += extra_fmt + "</style-rule></style>"
    return (f"<pane{a} selection-relaxation-option='selection-relaxation-allow'><view><breakdown value='auto' /></view>"
            f"<mark class='{mark}' /><encodings>{enc}</encodings>{extra}{st}</pane>")


def topn(field_inst, level, n, expr="SUM([nkill])"):
    return (f"<filter class='categorical' column='{field_inst}'>"
            f"<groupfilter count='{n}' end='top' function='end' units='records' user:ui-marker='end' user:ui-top-by-field='true'>"
            f"<groupfilter direction='DESC' expression='{expr}' function='order' user:ui-marker='order'>"
            f"<groupfilter function='level-members' level='[{level}]' user:ui-enumeration='all' user:ui-marker='enumerate' />"
            f"</groupfilter></groupfilter></filter>")


def hide_axis(*fields_scopes):
    return "<style-rule element='axis'>" + "".join(
        f"<format attr='display' field='{fl}' scope='{sc}' value='false' />" for fl, sc in fields_scopes) + "</style-rule>"


def ink_header(field, width=None, size=None):
    s = f"<style-rule element='label'><format attr='color' field='{field}' value='{INK}' />"
    if size:
        s += f"<format attr='font-size' field='{field}' value='{size}' />"
    s += "</style-rule>"
    if width:
        s += f"<style-rule element='header'><format attr='width' field='{field}' value='{width}' /></style-rule>"
    return s


def year_axis(field, spacing=5, lo="1999.5", hi="2020.5"):
    return (f"<encoding attr='space' class='0' field='{field}' field-type='quantitative' major-origin='2000' "
            f"major-spacing='{spacing}' range-type='fixed' min='{lo}' max='{hi}' scope='cols' type='space' />"
            f"<format attr='title' field='{field}' scope='cols' value='' /><format attr='text-format' field='{field}' value='0' />")


sheets = {}
Y, K, YQ = f("none:iyear:ok"), f("sum:nkill:qk"), f("none:iyear:qk")
A, T, C = f("none:attacktype1_txt:nk"), f("none:targtype1_txt:nk"), f("none:country_txt:nk")
G, RG, WG = f("none:gname:nk"), calc_ref("rgroup"), calc_ref("wgroup")
DPA, CNTREF = calc_ref("dpa"), f"[{DS}].{CNT}"


def deaths_tt(dim):
    return tooltip([tt_field(dim)], [tt_field(K), tt_run(" deaths", muted=True)])


# ===== Overview =====
sheets["Deaths by Year"] = worksheet(
    "Deaths by Year",
    deps(["iyear", "nkill"], ["year", "sumk"], ["peak"]) + YEAR_FILTER,
    hide_axis((K, "rows")) + colormap(calc_ref("peak"), BOOL)
    + f"<style-rule element='label'><format attr='color' field='{Y}' value='{MUTED}' /><format attr='font-size' field='{Y}' value='9' /></style-rule>",
    pane("Bar", f"<color column='{calc_ref('peak')}' /><text column='{K}' />",
         tooltip([tt_field(Y)], [tt_field(K), tt_run(" deaths", muted=True)], [tt_run("Click to update the totals above", muted=True, size=9)])
         + label(K), size="0.78", labels=True),
    K, Y)

SH = calc_ref("share")
sheets["Regional Share"] = worksheet(
    "Regional Share",
    deps(["iyear", "nkill", "region"], ["yearq", "sumk", "region"], ["rgroup", "share"]),
    colormap(RG, REG)
    + f"<style-rule element='axis'><format attr='title' field='{SH}' scope='rows' value='' />"
      f"<format attr='text-format' field='{SH}' scope='rows' value='p0%' />{year_axis(YQ, 10, '2000', '2020')}</style-rule>"
      f"<style-rule element='cell'><format attr='text-format' field='{SH}' value='p0.0%' /></style-rule>",
    pane("Area", f"<color column='{RG}' />",
         tooltip([tt_field(RG)], [tt_field(YQ, False, True), tt_run(": ", muted=True), tt_field(SH), tt_run(" of the year's deaths", muted=True)])),
    SH, YQ)


def kpi(name, cols, insts, calcs, ref, lab, fmt, big=24, filt=YEAR_FILTER, region=False):
    if region:
        calcs = list(calcs) + ["inregion"]
        filt = REGF + filt
    p = f"""<pane selection-relaxation-option='selection-relaxation-allow'><view><breakdown value='auto' /></view>
<mark class='Text' /><encodings><text column='{ref}' />{''.join(f'<lod column={chr(39)}{calc_ref(c)}{chr(39)} />' for c in calcs if c == 'sel')}</encodings>
{tooltip([tt_run(re.sub(r"<!\[CDATA\[.*?\]\]>", "selected years", lab), muted=True)], [tt_field(ref)])}
<customized-label><formatted-text>
<run fontcolor='{MUTED}' fontname='{FONT}' fontsize='10'>{lab}</run>{NL}
<run fontcolor='{INK}' fontname='{FONT_B}' fontsize='{big}'><![CDATA[<{ref}>]]></run>
</formatted-text></customized-label>
<style><style-rule element='cell'><format attr='text-align' value='left' /><format attr='vertical-align' value='center' /></style-rule>
<style-rule element='mark'><format attr='mark-labels-show' value='true' /></style-rule></style></pane>"""
    st = f"<style-rule element='cell'><format attr='text-format' field='{ref}' value='{fmt}' /></style-rule>"
    sheets[name] = worksheet(name, deps(cols, insts, calcs) + filt, st, p, "", "")


kpi("KPI Deaths", ["iyear", "nkill"], ["year", "sumk"], ["sel"], K, "Deaths", "n#,##0")
kpi("KPI Attacks", ["iyear", "obj"], ["year", "cnt"], [], CNTREF, "Attacks recorded", "n#,##0")
kpi("KPI Wounded", ["iyear", "nwound"], ["year", "sumw"], [], f("sum:nwound:qk"), "Wounded", "n#,##0")
kpi("KPI Per Attack", ["iyear", "nkill"], ["year"], ["dpa"], DPA, "Deaths per attack", "n#,##0.00")

# ===== Where: symbol map, ranked bars, slope chart =====
sheets["Deaths by Country"] = worksheet(
    "Deaths by Country",
    "<mapsources><mapsource name='Tableau' /></mapsources>" + deps(["iyear", "nkill", "country"], ["year", "sumk", "country"], ["inregion"]) + REGF + YEAR_FILTER,
    "<style-rule element='map'><format attr='washout' value='0' /><format attr='map-style' value='dark' /></style-rule>"
    "<style-rule element='map-layer'><format attr='enabled' id='tab_coastline' value='false' /></style-rule>"
    "<style-rule element='table'><format attr='show-null-value-warning' value='false' /></style-rule>",
    f"""<pane selection-relaxation-option='selection-relaxation-allow'><view><breakdown value='off' /></view>
<mark class='Circle' /><encodings><size column='{K}' /><lod column='{C}' /></encodings>
{deaths_tt(C)}
<style><style-rule element='mark'><format attr='mark-color' value='{ACCENT}' /><format attr='mark-transparency' value='170' />
<format attr='size' value='2.4' /><format attr='has-stroke' value='true' /><format attr='stroke-color' value='{PAPER}' /></style-rule></style></pane>""",
    f("Latitude (generated)"), f("Longitude (generated)"))

sheets["Top Countries"] = worksheet(
    "Top Countries",
    deps(["iyear", "nkill", "country"], ["year", "sumk", "country"], ["inregion"]) + REGF + YEAR_FILTER + topn(C, "none:country_txt:nk", 10)
    + f"<computed-sort column='{C}' direction='DESC' using='{K}' />",
    hide_axis((K, "cols")) + ink_header(C, 170),
    pane("Bar", f"<text column='{K}' />", deaths_tt(C) + label(K), size="0.55", labels=True, color=ACCENT),
    C, K)

sheets["Region Slope"] = worksheet(
    "Region Slope",
    deps(["iyear", "nkill", "region"], ["year", "sumk", "region"], ["rgroup"]) + years_filter(2016, 2020)
    + (f"<filter class='categorical' column='{RG}'><groupfilter function='union' user:ui-domain='database' user:ui-enumeration='inclusive' user:ui-marker='enumerate'>"
       + "".join(f"<groupfilter function='member' level='[none:{CALC_ID['rgroup']}:nk]' member='{q(r)}' />"
                 for r in ("Middle East &amp; North Africa", "South Asia", "Sub-Saharan Africa")) + "</groupfilter></filter>"),
    colormap(RG, REG) + hide_axis((K, "rows"))
    + f"<style-rule element='label'><format attr='color' field='{Y}' value='{INK}' /><format attr='font-size' field='{Y}' value='10' /></style-rule>",
    pane("Line", f"<color column='{RG}' /><text column='{K}' />",
         tooltip([tt_field(RG)], [tt_field(Y, False, True), tt_run(": ", muted=True), tt_field(K), tt_run(" deaths", muted=True)])
         + f"<customized-label><formatted-text><run fontsize='9'><![CDATA[<{K}>]]></run></formatted-text></customized-label>",
         size="1.2", labels=True, cull=False,
         extra_fmt="<format attr='mark-markers-mode' value='all' />"),
    K, Y)

sheets["Region Picker"] = worksheet(
    "Region Picker",
    deps(["iyear", "nkill", "region"], ["sumk", "region"], ["rgroup", "pickc"]),
    colormap(f(f"none:{CALC_ID['pickc']}:nk"), REG + [(q("Not selected"), "#2e2d2b")]) + ink_header(RG, size=9)
    + "<style-rule element='cell'><format attr='text-align' value='center' /></style-rule>",
    pane("Circle", f"<color column='{f(chr(110)+'one:'+CALC_ID['pickc']+':nk')}' /><text column='{K}' />",
         tooltip([tt_run("Show ", muted=True), tt_field(RG), tt_run(" on Where, How and Who", muted=True)], [tt_run("Click it again to show all regions", muted=True, size=9)])
         + f"<customized-label><formatted-text><run fontname='{FONT_B}' fontsize='13'><![CDATA[<{K}>]]></run>"
           f"<run fontcolor='{MUTED}' fontsize='9'> deaths</run></formatted-text></customized-label>",
         labels=True, cull=False, size="0.02"),
    "", RG)

# ===== How: bubble scatter, single stacked bar, ranked bars =====
sheets["Attack Lethality"] = worksheet(
    "Attack Lethality",
    deps(["iyear", "nkill", "attack", "obj"], ["year", "sumk", "attack", "cnt"], ["dpa", "bomb", "alabel", "inregion"]) + REGF + YEAR_FILTER,
    colormap(calc_ref("bomb"), BOOL)
    + f"<style-rule element='axis'><encoding attr='space' class='0' field='{CNTREF}' field-type='quantitative' range-type='fixed' min='200' max='150000' scale='log' scope='cols' type='space' />"
      f"<format attr='title' field='{CNTREF}' scope='cols' value='Attacks (log scale)' />"
      f"<format attr='title' field='{DPA}' scope='rows' value='Deaths per attack' />"
      f"<format attr='text-format' field='{DPA}' scope='rows' value='n#,##0' />"
      f"<format attr='text-format' field='{CNTREF}' scope='cols' value='n#,##0' /></style-rule>"
      f"<style-rule element='gridline'><format attr='line-visibility' scope='rows' value='on' /><format attr='stroke-color' scope='rows' value='#232322' /></style-rule>"
      f"<style-rule element='cell'><format attr='text-format' field='{DPA}' value='n#,##0.00' /><format attr='text-format' field='{CNTREF}' value='n#,##0' /></style-rule>",
    pane("Circle", f"<color column='{calc_ref('bomb')}' /><size column='{K}' /><text column='{calc_ref('alabel')}' /><lod column='{A}' />",
         tooltip([tt_field(A)],
                 [tt_field(CNTREF), tt_run(" attacks", muted=True)],
                 [tt_field(K), tt_run(" deaths", muted=True)],
                 [tt_field(DPA), tt_run(" deaths per attack", muted=True)])
         + f"<customized-label><formatted-text><run fontcolor='{PALE}' fontsize='8'><![CDATA[<{calc_ref('alabel')}>]]></run></formatted-text></customized-label>",
         size="2.6", labels=True, cull=False,
         extra_fmt=f"<format attr='mark-transparency' value='200' /><format attr='has-stroke' value='true' /><format attr='stroke-color' value='{PAPER}' />"),
    DPA, CNTREF)

WS = calc_ref("wshare")
sheets["Weapon Mix"] = worksheet(
    "Weapon Mix",
    deps(["iyear", "nkill", "weapon"], ["year", "sumk", "weapon"], ["wgroup", "wshare", "inregion"]) + REGF + YEAR_FILTER
    + f"<computed-sort column='{WG}' direction='DESC' using='{K}' />",
    colormap(WG, WPN) + hide_axis((WS, "cols"))
    + f"<style-rule element='cell'><format attr='text-format' field='{WS}' value='p0%' /></style-rule>",
    pane("Bar", f"<color column='{WG}' /><text column='{WG}' /><text column='{WS}' />",
         tooltip([tt_field(WG)], [tt_field(WS), tt_run(" of deaths", muted=True)], [tt_field(K), tt_run(" deaths", muted=True)])
         + f"<customized-label><formatted-text><run fontcolor='{PAPER}' fontname='{FONT_B}' fontsize='9'><![CDATA[<{WG}>]]></run>"
           f"<run fontcolor='{PAPER}' fontsize='9'>  <![CDATA[<{WS}>]]></run></formatted-text></customized-label>",
         size="1.0", labels=True, cull=True,
         ),
    "", WS)

sheets["Targets"] = worksheet(
    "Targets",
    deps(["iyear", "nkill", "target"], ["year", "sumk", "target"], ["civ", "inregion"]) + REGF + YEAR_FILTER + topn(T, "none:targtype1_txt:nk", 8)
    + f"<computed-sort column='{T}' direction='DESC' using='{K}' />",
    hide_axis((K, "cols")) + ink_header(T, 190) + colormap(calc_ref("civ"), BOOL),
    pane("Bar", f"<color column='{calc_ref('civ')}' /><text column='{K}' />", deaths_tt(T) + label(K), size="0.55", labels=True),
    T, K)

# ===== Who: heatmap, unattributed trend line, dot plot =====
NAMED = f"SUM(IF [gname] != {q('Unknown')} THEN [nkill] END)"
sheets["Group Heatmap"] = worksheet(
    "Group Heatmap",
    deps(["iyear", "nkill", "gname"], ["year", "sumk", "gname"], ["inregion"]) + REGF + YEAR_FILTER + topn(G, "none:gname:nk", 8, NAMED)
    + f"<computed-sort column='{G}' direction='DESC' using='{K}' />",
    ink_header(G, 250)
    + f"<style-rule element='label'><format attr='color' field='{Y}' value='{MUTED}' /><format attr='font-size' field='{Y}' value='8' /></style-rule>"
      f"<style-rule element='mark'><encoding attr='color' field='{K}' type='custom-interpolated'>"
      f"<color-palette custom='true' name='' type='ordered-sequential'><color>#2b1a1c</color><color>{ACCENT}</color><color>#ffd7c2</color></color-palette>"
      f"</encoding></style-rule>"
      f"<style-rule element='table-div'><format attr='stroke-color' scope='rows' value='{PAPER}' /><format attr='stroke-size' scope='rows' value='2' />"
      f"<format attr='line-visibility' scope='rows' value='on' /><format attr='stroke-color' scope='cols' value='{PAPER}' />"
      f"<format attr='stroke-size' scope='cols' value='2' /><format attr='line-visibility' scope='cols' value='on' /></style-rule>",
    pane("Square", f"<color column='{K}' />",
         tooltip([tt_field(G)], [tt_field(Y, False, True), tt_run(": ", muted=True), tt_field(K), tt_run(" deaths", muted=True)])),
    G, Y)

UNK = calc_ref("unk")
sheets["Unattributed Trend"] = worksheet(
    "Unattributed Trend",
    deps(["iyear", "nkill", "gname"], ["yearq"], ["unk", "inregion"]) + REGF,
    f"<style-rule element='axis'><format attr='title' field='{UNK}' scope='rows' value='' />"
    f"<format attr='text-format' field='{UNK}' scope='rows' value='p0%' />{year_axis(YQ)}</style-rule>"
    f"<style-rule element='cell'><format attr='text-format' field='{UNK}' value='p0.0%' /></style-rule>"
    f"<style-rule element='gridline'><format attr='line-visibility' scope='rows' value='on' /><format attr='stroke-color' scope='rows' value='#232322' /></style-rule>",
    pane("Area", "",
         tooltip([tt_field(YQ, True)], [tt_field(UNK), tt_run(" of deaths had no known perpetrator", muted=True)]),
         color=GREY),
    UNK, YQ)

sheets["Group Lethality"] = worksheet(
    "Group Lethality",
    deps(["iyear", "nkill", "gname"], ["year", "sumk", "gname"], ["dpa", "top4", "inregion"]) + REGF + YEAR_FILTER + topn(G, "none:gname:nk", 8, NAMED)
    + f"<computed-sort column='{G}' direction='DESC' using='{DPA}' />",
    hide_axis((DPA, "cols")) + ink_header(G, 250) + colormap(calc_ref("top4"), BOOL)
    + f"<style-rule element='cell'><format attr='text-format' field='{DPA}' value='n#,##0.0' /></style-rule>",
    pane("Circle", f"<color column='{calc_ref('top4')}' /><text column='{DPA}' />",
         tooltip([tt_field(G)], [tt_field(DPA), tt_run(" deaths per attack", muted=True)], [tt_field(K), tt_run(" deaths in total", muted=True)])
         + label(DPA, PALE, 9), size="1.0", labels=True, cull=False),
    G, DPA)

kpi("KPI Unattributed Deaths", ["iyear", "nkill", "gname"], ["year"], ["unk"], UNK,
    "Deaths with no known perpetrator", "p0.0%", 26, region=True)
kpi("KPI Unattributed Attacks", ["iyear", "nkill", "gname"], ["year"], ["unka"], calc_ref("unka"),
    "Attacks with no known perpetrator", "p0.0%", 26, region=True)


# ---------- dashboards ----------
def U(px, axis):
    return round(px * 100000 / (W_PX if axis == "x" else H_PX))


_zid = [100]


def zone(x, y, w, h, inner):
    _zid[0] += 1
    return (f"<zone floating='true' h='{U(h, 'y')}' id='{_zid[0]}' w='{U(w, 'x')}' x='{U(x, 'x')}' y='{U(y, 'y')}' {inner}")


def sheet_zone(name, x, y, w, h):
    return zone(x, y, w, h, f"name='{name}' show-title='false'><zone-style><format attr='margin' value='0' /></zone-style></zone>")


def box(x, y, w, h, color):
    return zone(x, y, w, h, f"type-v2='empty'><zone-style><format attr='background-color' value='{color}' /><format attr='margin' value='0' /></zone-style></zone>")


def rule(x, y, w, color=RULE, h=1):
    return box(x, y, w, h, color)


def text(x, y, w, h, runs, bg=None):
    b = f"<format attr='background-color' value='{bg}' />" if bg else ""
    return zone(x, y, w, h, f"type-v2='text'><formatted-text>{runs}</formatted-text><zone-style><format attr='margin' value='0' />{b}</zone-style></zone>")


PAGES = ["Overview", "Where", "How", "Who", "Notes"]
WIN = {p: uid() for p in PAGES}
HINT = {"Overview": "The story at a glance", "Where": "Countries and regions", "How": "Attack types, weapons, targets",
        "Who": "Perpetrator groups", "Notes": "Data, definitions, caveats"}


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
    img = f"Image/nav_{page.lower()}_{'on' if on else 'off'}.png"
    return zone(x, y, s, s,
                f"type-v2='dashboard-object'><button action='tabdoc:goto-sheet window-id=&quot;{WIN[page]}&quot;'>"
                f"<button-visual-state><image-path>{img}</image-path><tooltip-text>{page}: {HINT[page]}</tooltip-text></button-visual-state></button>"
                f"<zone-style><format attr='margin' value='0' /></zone-style></zone>")


# Floating "island" rail, vertically centred on the left edge (geometry matches make_icons.py)
RAIL_X, RAIL_W, RAIL_H, SLOT, TOP = 18, 68, 440, 64, 16
RAIL_Y = (H_PX - RAIL_H) // 2
SLOTS = {"Overview": TOP, "Where": TOP + SLOT, "How": TOP + 2 * SLOT, "Who": TOP + 3 * SLOT,
         "Notes": TOP + 4 * SLOT + 24, "PDF": TOP + 5 * SLOT + 24}
ML, MR = RAIL_X + RAIL_W + 30, 40
CW = W_PX - ML - MR
DASH_ID = {p: uid() for p in PAGES}


def ctext(x, y, w, h, label, color, font, size=8):
    """Centre-aligned single-line text zone."""
    return zone(x, y, w, h, f"type-v2='text'><formatted-text><run fontalignment='1' fontcolor='{color}' fontname='{font}' fontsize='{size}'>"
                            f"{escape(label)}</run></formatted-text><zone-style><format attr='margin' value='0' /></zone-style></zone>")


def pdf_button(x, y, s, page):
    return zone(x, y, s, s,
                f"type-v2='dashboard-object'><button action='' button-click-action-metadata='pdf'>"
                f"<export-button-action>tabdoc:abstract-dashboard-button-export-wrapper dashboard-button-export-type=&quot;pdf&quot; "
                f"dashboarddoc-id=&quot;{DASH_ID[page]}&quot;</export-button-action>"
                f"<button-visual-state><image-path>Image/nav_pdf_off.png</image-path><tooltip-text>Download this page as a PDF</tooltip-text>"
                f"</button-visual-state></button><zone-style><format attr='margin' value='0' /></zone-style></zone>")


def nav(active):
    z = [ctext(RAIL_X, 30, RAIL_W, 18, "GTD", INK, FONT_X, 12), ctext(RAIL_X, 48, RAIL_W, 14, "2000 to 2020", MUTED, FONT, 7)]
    z.append(zone(RAIL_X, RAIL_Y, RAIL_W, RAIL_H,
                  f"is-scaled='1' param='Image/rail_{active.lower()}.png' type-v2='bitmap'><zone-style><format attr='margin' value='0' /></zone-style></zone>"))
    for p, off in SLOTS.items():
        y = RAIL_Y + off
        on = p == active
        ix = RAIL_X + (RAIL_W - 26) // 2
        z.append(pdf_button(ix, y + 11, 26, active) if p == "PDF" else icon_button(ix, y + 11, 26, p, on))
        z.append(ctext(RAIL_X, y + 42, RAIL_W, 14, p, INK if on else MUTED, FONT_B if on else FONT))
    return z


def header(kicker, title, dek):
    return [text(ML, 26, CW, 100,
                 tr(kicker.upper(), ACCENT, 9, FONT_X) + NL + tr(title, INK, 24, FONT_X) + NL + tr(dek, MUTED, 11, FONT))]


def footer(note):
    return [rule(ML, H_PX - 46, CW), text(ML, H_PX - 36, CW, 28, tr(note, MUTED, 8, FONT))]


def stitle(x, y, w, main, sub=""):
    return text(x, y, w, 24, tr(main, INK, 12) + (tr("   " + sub, MUTED, 9, FONT) if sub else ""))


SRC_NOTE = ("Source: START, Global Terrorism Database (June 2022 release), events 2000 to 2020. "
            "Deaths missing in 4.6% of events are counted as 0, so totals are lower bounds. See Notes for method.")

dash_zones, dash_sheets = {}, {}

# --- Overview: column chart (hero) + normalised area + KPI tiles + finding cards ---
z = nav("Overview")
z += [text(ML, 26, CW, 104,
           tr("THE STORY IN ONE CHART", ACCENT, 9, FONT_X) + NL
           + tr("Terrorism peaked in 2014, then moved south", INK, 26, FONT_X) + NL
           + tr("Deaths rose more than fivefold from 2011 to 2014, driven by ISIL in Iraq and Boko Haram in Nigeria. "
                "By 2020, ", MUTED, 11, FONT) + tr("Sub-Saharan Africa", ACCENT, 11) + tr(" and ", MUTED, 11, FONT)
           + tr("South Asia", HIGH, 11) + tr(" carried 86% of all deaths.", MUTED, 11, FONT))]
G_ = 24
QW = (CW - 3 * G_) // 4
for i, n in enumerate(["KPI Deaths", "KPI Attacks", "KPI Wounded", "KPI Per Attack"]):
    z.append(sheet_zone(n, ML + i * (QW + G_), 140, QW, 62))
z.append(rule(ML, 214, CW))
HERO_W = 800
z.append(stitle(ML, 228, HERO_W, "Deaths per year", "red = the 2014 and 2015 peak  |  click a bar to update the totals above"))
z.append(sheet_zone("Deaths by Year", ML, 256, HERO_W, 384))
z.append(text(ML + 10, 276, 440, 52,
              tr("2014: 44,648 deaths, the deadliest year", ACCENT, 11) + NL
              + tr("ISIL (10,392) and Boko Haram (7,112) alone caused 39% of them.", MUTED, 10, FONT)))
z.append(text(ML + 10, 362, 300, 44,
              tr("2000 to 2011: about 7,400 a year", INK, 10) + NL
              + tr("The average before the surge began in 2012.", MUTED, 9, FONT)))
z.append(text(ML + 668, 262, 132, 64,
              tr("2020: up 12%", INK, 10) + NL + tr("The first rise since the 2014 peak.", MUTED, 9, FONT)))
RX = ML + HERO_W + 40
RW = W_PX - MR - RX
z.append(stitle(RX, 228, RW, "Share of each year's deaths", "by region"))
z.append(text(RX, 252, RW, 18, tr("\u25a0 Middle East &amp; N. Africa  ", PALE, 8, FONT) + tr("\u25a0 South Asia  ", HIGH, 8, FONT)
              + tr("\u25a0 Sub-Saharan Africa  ", ACCENT, 8, FONT) + tr("\u25a0 Other", MUTED, 8, FONT)))
z.append(sheet_zone("Regional Share", RX, 276, RW, 284))
z.append(text(RX, 566, RW, 74,
              tr("Middle East &amp; North Africa", PALE, 10) + tr(" fell from 56% of deaths in 2016 to 12% in 2020, while ", MUTED, 10, FONT)
              + tr("Sub-Saharan Africa", ACCENT, 10) + tr(" and ", MUTED, 10, FONT) + tr("South Asia", HIGH, 10)
              + tr(" rose to 39% and 46.5%.", MUTED, 10, FONT)))
z.append(rule(ML, 658, CW))
cards = [
    ("WHERE", "44%", "of deaths happened in two countries, Iraq and Afghanistan. Ten countries account for 78.5%.", "Where", "Explore the map"),
    ("HOW", "43%", "of deaths came from bombings, yet rarer attacks such as hijackings killed nearly four times as many per attack.", "How", "Explore attack types"),
    ("WHO", "1 in 4", "deaths has no known perpetrator. Four named groups caused 40% of all deaths.", "Who", "Explore the groups"),
]
CWD = (CW - 2 * G_) // 3
for i, (k, big, body, page, cta) in enumerate(cards):
    x = ML + i * (CWD + G_)
    z.append(box(x, 676, CWD, 220, CARD))
    z.append(text(x + 20, 692, CWD - 40, 140,
                  tr(k, ACCENT, 9, FONT_X) + NL + tr(big, INK, 28, FONT_X) + NL + tr(body, MUTED, 10, FONT), bg=CARD))
    z.append(text_button(x + 20, 846, 172, 32, page, cta + "  \u2192", ACCENT, CARD, size=10, border=ACCENT))
z += footer(SRC_NOTE)
dash_zones["Overview"] = z
dash_sheets["Overview"] = ["KPI Deaths", "KPI Attacks", "KPI Wounded", "KPI Per Attack", "Deaths by Year", "Regional Share"]


def picker(z):
    z.append(text(ML, 140, 250, 46,
                  tr("FILTER BY REGION", ACCENT, 8, FONT_X) + NL + tr("Showing: ", MUTED, 10, FONT)
                  + f"<run fontcolor='{INK}' fontname='{FONT_B}' fontsize='10'><![CDATA[<{PARAM}>]]></run>"))
    z.append(sheet_zone("Region Picker", ML + 250, 136, CW - 250, 52))
    z.append(rule(ML, 198, CW))


# --- Where ---
z = nav("Where")
z += header("Where", "Two countries, 44% of the deaths",
            "Iraq and Afghanistan alone account for 148,117 deaths. Pick a region in the strip below; the choice carries over to How and Who.")
picker(z)
MW = 760
z.append(stitle(ML, 212, MW, "Deaths by country", "circle area = deaths"))
z.append(sheet_zone("Deaths by Country", ML, 240, MW, 630))
RX = ML + MW + 40
RW = W_PX - MR - RX
z.append(stitle(RX, 212, RW, "The ten deadliest countries"))
z.append(sheet_zone("Top Countries", RX, 240, RW, 340))
z.append(rule(RX, 594, RW))
z.append(text(RX, 606, RW, 44,
              tr("2016 to 2020: the shift south", INK, 12) + NL
              + tr("MENA", PALE, 9) + tr(" fell 87%; ", MUTED, 9, FONT) + tr("South Asia", HIGH, 9) + tr(" and ", MUTED, 9, FONT)
              + tr("Sub-Saharan Africa", ACCENT, 9) + tr(" rose by about a third.", MUTED, 9, FONT)))
z.append(sheet_zone("Region Slope", RX, 656, RW, 214))
z += footer(SRC_NOTE)
dash_zones["Where"] = z
dash_sheets["Where"] = ["Region Picker", "Deaths by Country", "Top Countries", "Region Slope"]

# --- How ---
z = nav("How")
z += header("How", "Bombings kill the most people; rarer attacks kill more each time",
            "Each circle is an attack type: further right means more attacks, higher means more deaths per attack, size is total deaths.")
picker(z)
SW_ = 720
z.append(stitle(ML, 212, SW_, "How often vs how deadly", "red = bombings"))
z.append(sheet_zone("Attack Lethality", ML, 240, SW_, 470))
z.append(text(ML + 150, 246, 340, 40, tr("Hijackings and barricade sieges", INK, 9) + NL
              + tr("Around 8 deaths per attack, but fewer than 550 attacks each (all regions).", MUTED, 9, FONT)))
z.append(rule(ML, 726, SW_))
z.append(stitle(ML, 740, SW_, "Weapon behind each death", "share of all deaths"))
z.append(sheet_zone("Weapon Mix", ML, 770, SW_, 64))
z.append(text(ML, 840, SW_, 32,
              tr("Across all regions, explosives and firearms account for over 80% of deaths.", MUTED, 9, FONT)))
RX = ML + SW_ + 40
RW = W_PX - MR - RX
z.append(stitle(RX, 212, RW, "Who was killed", "red = private citizens (a third of all deaths, all regions)"))
z.append(sheet_zone("Targets", RX, 240, RW, 630))
z += footer(SRC_NOTE)
dash_zones["How"] = z
dash_sheets["How"] = ["Region Picker", "Attack Lethality", "Weapon Mix", "Targets"]

# --- Who ---
z = nav("Who")
z += header("Who", "Four groups, four separate peaks",
            "Across all regions, the Taliban, ISIL, Boko Haram and Al-Shabaab caused 40% of deaths, each at its own peak. Pick a region to see its own groups.")
picker(z)
z.append(stitle(ML, 212, CW, "Deaths per year, eight deadliest named groups", "brighter = more deaths"))
z.append(sheet_zone("Group Heatmap", ML, 240, CW, 330))
z.append(rule(ML, 586, CW))
LW = (CW - 40) // 2
z.append(box(ML, 600, LW, 96, CARD))
z.append(sheet_zone("KPI Unattributed Deaths", ML + 18, 606, (LW - 54) // 2, 84))
z.append(sheet_zone("KPI Unattributed Attacks", ML + 36 + (LW - 54) // 2, 606, (LW - 54) // 2, 84))
z.append(stitle(ML, 710, LW, "Share of deaths with no known perpetrator", "all regions: 67% in 2006, 12% in 2020"))
z.append(sheet_zone("Unattributed Trend", ML, 736, LW, 136))
RX = ML + LW + 40
z.append(stitle(RX, 600, LW, "Deaths per attack", "same eight groups; red = the four deadliest across all regions"))
z.append(sheet_zone("Group Lethality", RX, 628, LW, 244))
z += footer(SRC_NOTE)
dash_zones["Who"] = z
dash_sheets["Who"] = ["Region Picker", "Group Heatmap", "KPI Unattributed Deaths", "KPI Unattributed Attacks", "Unattributed Trend", "Group Lethality"]

# --- Notes ---
z = nav("Notes")
z += header("Notes", "Data, definitions and caveats", "How the numbers on each page were made, and what they cannot tell you.")
z.append(rule(ML, 140, CW))
colw = (CW - 2 * 40) // 3
notes = [
    ("DATA", [
        "Global Terrorism Database (GTD), National Consortium for the Study of Terrorism and Responses to Terrorism (START), University of Maryland, June 2022 release.",
        "This workbook keeps events from 2000 to 2020: 139,872 attacks and 339,137 recorded deaths.",
        "The GTD terms of use do not allow redistributing the raw data, so the extract here is for this analysis only."]),
    ("DEFINITIONS", [
        "Deaths: the GTD's nkill field, which counts all deaths including perpetrators.",
        "Deaths per attack: total deaths divided by the number of attacks in the selection.",
        "Region groups: the three regions with the most deaths are shown on their own; the other nine are grouped as Other regions.",
        "Attack type, weapon and target use the first value the GTD records for each event."]),
    ("CAVEATS", [
        "Deaths are missing for 4.6% of events and are counted as 0, so every total is a lower bound.",
        "17.3% of events are coded as doubtful terrorism and are included.",
        "Unknown perpetrator means the GTD could not attribute the attack, not that no group was responsible.",
        "Counts depend on what news sources reported, which varies by country and year."]),
]
for i, (h, items) in enumerate(notes):
    x = ML + i * (colw + 40)
    z.append(box(x, 160, colw, 430, CARD))
    runs = tr(h, ACCENT, 9, FONT_X) + NL
    for it in items:
        runs += NL + tr(escape(it), PALE, 10, FONT) + NL
    z.append(text(x + 20, 180, colw - 40, 396, runs, bg=CARD))
z.append(box(ML, 614, CW, 270, CARD))
z.append(text(ML + 20, 634, (CW - 80) // 2, 236,
              tr("HOW TO USE", ACCENT, 9, FONT_X) + NL + NL
              + tr("Use the icons on the left to move between pages; hover over an icon to see what the page covers. "
                   "On Overview, click a year bar to update the four totals. On Where, How and Who, click a region in the strip "
                   "under the title; the choice applies to all three pages until you click it again. Hover over any mark for its exact values. "
                   "The download icon saves the current page as a PDF.", PALE, 10, FONT), bg=CARD))
z.append(text(ML + 40 + (CW - 80) // 2, 634, (CW - 80) // 2, 236,
              tr("HOW THIS WAS BUILT", ACCENT, 9, FONT_X) + NL + NL
              + tr("Every figure quoted in a title, callout or card was recomputed from the GTD extract in Python (pandas) before it went on a page. "
                   "Chart types were chosen for the question each one answers: columns for a yearly count, a normalised area for shares over time, "
                   "a slope chart for a before-and-after, a bubble scatter for frequency against lethality, and a heatmap for when each group was active.", PALE, 10, FONT), bg=CARD))
z += footer("Built in Tableau from the GTD extract. Figures in titles and notes were checked against the data in Python.")
dash_zones["Notes"] = z
dash_sheets["Notes"] = []


def dashboard(name, zs):
    did = DASH_ID[name]
    return (f"<dashboard name='{name}'>"
            f"<style><style-rule element='table'><format attr='background-color' value='{PAPER}' /></style-rule></style>"
            f"<size maxheight='{H_PX}' maxwidth='{W_PX}' minheight='{H_PX}' minwidth='{W_PX}' sizing-mode='fixed' />"
            f"<zones><zone h='100000' id='4' type-v2='layout-basic' w='100000' x='0' y='0'>{''.join(zs)}</zone></zones>"
            f"<simple-id uuid='{did}' /></dashboard>")


dash = "<dashboards>" + "".join(dashboard(p, dash_zones[p]) for p in PAGES) + "</dashboards>"


def filter_action(aid, caption, dashb, source, exclude):
    return (f"<action caption='{caption}' name='[Action_rb_{aid}]'>"
            f"<activation auto-clear='true' type='on-select' />"
            f"<source dashboard='{dashb}' type='sheet' worksheet='{source}' />"
            f"<command command='tsc:tsl-filter'><param name='special-fields' value='all' />"
            f"<param name='target' value='{dashb}' />"
            f"<param name='exclude' value='{','.join(exclude)}' /></command></action>")


actions = "<actions>" + "".join([
    filter_action("year", "Filter totals by year", "Overview", "Deaths by Year", ["Deaths by Year", "Regional Share"]),
] + [
    (f"<edit-parameter-action caption='Pick a region ({pg})' name='[Action_rb_pick_{pg.lower()}]'>"
     f"<activation type='on-select' /><source dashboard='{pg}' type='sheet' worksheet='Region Picker' /><agg-type type='attr' />"
     "<clear-option type='assign-fixed-value' value='s:LROOT:All regions' />"
     f"<params><param name='source-field' value='{RG}' /><param name='target-parameter' value='{PARAM}' /></params>"
     "</edit-parameter-action>") for pg in ("Where", "How", "Who")
]) + "</actions>"

CARDS = ("<cards><edge name='left'><strip size='160'><card type='pages' /><card type='filters' /><card type='marks' /></strip></edge>"
         "<edge name='top'><strip size='2147483647'><card type='columns' /></strip><strip size='2147483647'><card type='rows' /></strip>"
         "<strip size='31'><card type='title' /></strip></edge></cards>")


def dwin(p):
    vps = "".join(f"<viewpoint name='{n}'><zoom type='entire-view' /></viewpoint>" for n in dash_sheets[p])
    vps = f"<viewpoints>{vps}</viewpoints>" if vps else "<viewpoints />"
    return f"<window class='dashboard' maximized='true' name='{p}'>{vps}<active id='-1' /><simple-id uuid='{WIN[p]}' /></window>"


windows = ("<windows source-height='30'>" + "".join(dwin(p) for p in PAGES[1:] + PAGES[:1])
           + "".join(f"<window class='worksheet' hidden='true' maximized='true' name='{n}'>{CARDS}<simple-id uuid='{uid()}' /></window>"
                     for n in sheets)
           + "</windows>")

# ---------- assemble ----------
src = open(SRC, encoding="utf-8").read()
head = src[: src.index("<datasources>")]
head = re.sub(r"<color-palette custom='true'.*?</color-palette>", "", head, flags=re.S)
head = head.replace("<AutoCreateAndUpdateDSDPhoneLayouts />",
                    "<AutoCreateAndUpdateDSDPhoneLayouts />\n    <BasicButtonObject />\n"
                    "    <BasicButtonObjectTextSupport ignorable='true' predowngraded='true' />\n    <DashboardExportButton />\n    <NavigationAction />", 1)
head = head + ("<style><style-rule element='animation'><format attr='animation-on' value='ao-on' />"
               "</style-rule></style>")
ds = src[src.index("<datasources>"): src.index("</datasources>") + len("</datasources>")]
ds = re.sub(r"<datasource hasconnection='false' inline='true' name='Parameters'.*?</datasource>",
            "<datasource hasconnection='false' inline='true' name='Parameters' version='18.1'><aliases enabled='yes' />" + PARAM_COL + "</datasource>",
            ds, count=1, flags=re.S)
ds = re.sub(r"<style>\s*<style-rule element='mark'>.*?</style>", ds_palette(), ds, count=1, flags=re.S)
for old, new in [
    ("<column caption='Year' datatype='integer' name='[iyear]' role='measure' type='quantitative' />", COLS["iyear"]),
    ("<column caption='Number of Fatalities' datatype='real' name='[nkill]' role='measure' type='quantitative' />", COLS["nkill"]),
    ("<column caption='Region Txt' datatype='string' name='[region_txt]' role='dimension' type='nominal' />", COLS["region"]),
    ("<column caption='Target Groups' datatype='string' name='[targtype1_txt]' role='dimension' type='nominal' />", COLS["target"]),
    ("<column caption='Attack Type' datatype='string' name='[attacktype1_txt]' role='dimension' type='nominal' />", COLS["attack"]),
    ("<column caption='Nwound' datatype='real' name='[nwound]' role='measure' type='quantitative' />", COLS["nwound"]),
    ("<column caption='Gname' datatype='string' name='[gname]' role='dimension' type='nominal' />", COLS["gname"]),
    ("<column caption='Terrorism Attacks' datatype='table'", "<column caption='Attacks' datatype='table'"),
]:
    assert old in ds, old
    ds = ds.replace(old, new, 1)
anchor = "<column caption='Weapon Type' datatype='string' name='[weaptype1_txt]' role='dimension' type='nominal' />"
assert anchor in ds
ds = ds.replace(anchor, COLS["weapon"] + "".join(calc_col(k) for k in CALCS)
                + "".join(calc_inst(k) for k in DIM_CALCS) + INST["gname"], 1)
mapsrc = "<mapsources><mapsource name='Tableau' /></mapsources>"

out = head + ds + mapsrc + actions + "<worksheets>" + "".join(sheets.values()) + "</worksheets>" + dash + windows + "</workbook>\n"
open(OUT, "w", encoding="utf-8").write(out)
print("wrote", OUT, len(out), "sheets", len(sheets))
