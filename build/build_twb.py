"""Build the rebuilt GTD workbook from the original's data source.

Keeps the original datasource block (the packaged extract) and replaces every
worksheet, the dashboard and the window list with new definitions.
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

# Palette (portfolio): paper, ink, muted, grey, accent, highlight
PAPER, INK, MUTED, GREY, ACCENT, HIGH = "#121212", "#f2efe9", "#8c8a85", "#3d3c3a", "#d7263d", "#f2a07b"
PALE, MID = "#d8d4cc", "#6e6c68"
FONT, FONT_B, FONT_X = "Tableau Book", "Tableau Semibold", "Tableau Bold"
W_PX, H_PX = 1400, 1120


def f(name):
    return f"[{DS}].[{name}]"


def uid():
    return "{" + str(uuid.uuid4()).upper() + "}"


# ---------- shared column definitions ----------
COLS = {
    "iyear": "<column caption='Year' datatype='integer' name='[iyear]' role='dimension' type='ordinal' />",
    "nkill": "<column caption='Deaths' datatype='real' name='[nkill]' role='measure' type='quantitative' />",
    "region": "<column caption='Region' datatype='string' name='[region_txt]' role='dimension' type='nominal' />",
    "country": "<column caption='Country' datatype='string' name='[country_txt]' role='dimension' semantic-role='[Country].[ISO3166_2]' type='nominal' />",
    "attack": "<column caption='Attack type' datatype='string' name='[attacktype1_txt]' role='dimension' type='nominal' />",
    "target": "<column caption='Target' datatype='string' name='[targtype1_txt]' role='dimension' type='nominal' />",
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
    "cnt": f"<column-instance column='[__tableau_internal_object_id__].[{OBJ}]' derivation='Count' name='{CNT}' pivot='key' type='quantitative' />",
}

CALCS = {
    "peak": ("Peak years", "boolean", "dimension", "nominal", "[iyear] = 2014 OR [iyear] = 2015"),
    "rgroup": ("Region group", "string", "dimension", "nominal",
               "IF [region_txt] = &quot;Middle East &amp; North Africa&quot; OR [region_txt] = &quot;South Asia&quot; "
               "OR [region_txt] = &quot;Sub-Saharan Africa&quot; THEN [region_txt] ELSE &quot;Other regions&quot; END"),
    "dpa": ("Deaths per attack", "real", "measure", "quantitative", "SUM([nkill]) / COUNT([iyear])"),
    "peakv": ("Peak-year deaths", "real", "measure", "quantitative", "MAX({ FIXED [iyear] : SUM([nkill]) })"),
    "civ": ("Private citizens", "boolean", "dimension", "nominal", "[targtype1_txt] = &quot;Private Citizens &amp; Property&quot;"),
    "bomb": ("Bombing", "boolean", "dimension", "nominal", "[attacktype1_txt] = &quot;Bombing/Explosion&quot;"),
}
CALC_ID = {k: f"Calculation_rb_{k}" for k in CALCS}


def calc_col(k):
    cap, dt, role, typ, formula = CALCS[k]
    return (f"<column caption='{cap}' datatype='{dt}' name='[{CALC_ID[k]}]' role='{role}' type='{typ}'>"
            f"<calculation class='tableau' formula='{formula}' /></column>")


def calc_inst(k):
    cap, dt, role, typ, _ = CALCS[k]
    if role == "measure":
        return f"<column-instance column='[{CALC_ID[k]}]' derivation='User' name='[usr:{CALC_ID[k]}:qk]' pivot='key' type='quantitative' />"
    return f"<column-instance column='[{CALC_ID[k]}]' derivation='None' name='[none:{CALC_ID[k]}:nk]' pivot='key' type='nominal' />"


def calc_ref(k):
    role = CALCS[k][2]
    return f(f"usr:{CALC_ID[k]}:qk") if role == "measure" else f(f"none:{CALC_ID[k]}:nk")


def deps(cols, insts, calcs=()):
    body = "".join(COLS[c] for c in cols) + "".join(calc_col(k) for k in calcs)
    body += "".join(INST[i] for i in insts) + "".join(calc_inst(k) for k in calcs)
    return f"<datasource-dependencies datasource='{DS}'>{body}</datasource-dependencies>"


YEAR_FILTER = (f"<filter class='categorical' column='{f('none:iyear:ok')}'>"
               f"<groupfilter function='level-members' level='[none:iyear:ok]' user:ui-enumeration='all' user:ui-marker='enumerate' />"
               "</filter>")

BASE_STYLE = f"""
<style-rule element='axis'><format attr='display' value='true' /></style-rule>
<style-rule element='worksheet'>
  <format attr='font-family' value='{FONT}' /><format attr='color' value='{MUTED}' /><format attr='font-size' value='9' />
</style-rule>
<style-rule element='header'><format attr='border-style' value='none' /></style-rule>
<style-rule element='table'><format attr='background-color' value='{PAPER}' /></style-rule>
<style-rule element='gridline'>
  <format attr='line-visibility' scope='cols' value='off' /><format attr='line-visibility' scope='rows' value='off' />
</style-rule>
<style-rule element='zeroline'><format attr='line-visibility' value='off' /></style-rule>
<style-rule element='axis'><format attr='stroke-color' value='#2a2a28' /></style-rule>
<style-rule element='table-div'>
  <format attr='line-visibility' scope='cols' value='off' /><format attr='line-visibility' scope='rows' value='off' />
</style-rule>
<style-rule element='refline'><format attr='line-visibility' value='off' /></style-rule>
"""


def title_xml(text):
    return (f"<layout-options><title><formatted-text>"
            f"<run fontcolor='{INK}' fontname='{FONT_B}' fontsize='12'>{escape(text)}</run>"
            f"</formatted-text></title></layout-options>")


def colormap(k, pairs):
    maps = "".join(f"<map to='{c}'><bucket>{b}</bucket></map>" for b, c in pairs)
    return f"<style-rule element='mark'><encoding attr='color' field='{calc_ref(k)}' type='palette'>{maps}</encoding></style-rule>"


BOOL = [("true", ACCENT), ("false", GREY)]
REG = [("&quot;Middle East &amp; North Africa&quot;", PALE), ("&quot;Sub-Saharan Africa&quot;", ACCENT),
       ("&quot;South Asia&quot;", HIGH), ("&quot;Other regions&quot;", GREY)]
NOLABELS = ("<style-rule element='worksheet'><format attr='display-field-labels' scope='cols' value='false' />"
            "<format attr='display-field-labels' scope='rows' value='false' /></style-rule>")


def worksheet(name, title, view, style, pane, rows, cols):
    if isinstance(title, tuple):
        t = "<layout-options><title><formatted-text>" + title[0] + "</formatted-text></title></layout-options>"
    else:
        t = title_xml(title) if title else ""
    return (f"<worksheet name='{name}'>{t}<table><view>"
            f"<datasources><datasource caption='gtd_cleaned_for_tableau' name='{DS}' /></datasources>"
            f"{view}<aggregation value='true' /></view>"
            f"<style>{BASE_STYLE}{NOLABELS}{style}</style><panes>{pane}</panes>"
            f"<rows>{rows}</rows><cols>{cols}</cols></table>"
            f"<simple-id uuid='{uid()}' /></worksheet>")


def mark_style(color=None, labels=False, size=None):
    out = "<style><style-rule element='mark'>"
    if color:
        out += f"<format attr='mark-color' value='{color}' />"
    out += f"<format attr='mark-labels-show' value='{'true' if labels else 'false'}' />"
    if size:
        out += f"<format attr='size' value='{size}' />"
    out += "</style-rule></style>"
    return out


def tooltip(runs):
    return "<customized-tooltip><formatted-text>" + runs + "</formatted-text></customized-tooltip>"


def run(text, bold=False, color=INK):
    b = " bold='true'" if bold else ""
    return f"<run{b} fontcolor='{color}'>{text}</run>"


def field_run(ref, bold=True, color=INK):
    return run(f"<![CDATA[<{ref}>]]>", bold, color)


NL = "<run>Æ&#10;</run>"

# ---------- datasource palette mapping ----------
PALETTE = f"""
<style>
<style-rule element='mark'>
  <encoding attr='color' field='[none:{CALC_ID["peak"]}:nk]' type='palette'>
    <map to='{ACCENT}'><bucket>true</bucket></map><map to='{GREY}'><bucket>false</bucket></map>
  </encoding>
  <encoding attr='color' field='[none:{CALC_ID["civ"]}:nk]' type='palette'>
    <map to='{ACCENT}'><bucket>true</bucket></map><map to='{GREY}'><bucket>false</bucket></map>
  </encoding>
  <encoding attr='color' field='[none:{CALC_ID["bomb"]}:nk]' type='palette'>
    <map to='{ACCENT}'><bucket>true</bucket></map><map to='{GREY}'><bucket>false</bucket></map>
  </encoding>
  <encoding attr='color' field='[none:{CALC_ID["rgroup"]}:nk]' type='palette'>
    <map to='{PALE}'><bucket>&quot;Middle East &amp; North Africa&quot;</bucket></map>
    <map to='{ACCENT}'><bucket>&quot;Sub-Saharan Africa&quot;</bucket></map>
    <map to='{HIGH}'><bucket>&quot;South Asia&quot;</bucket></map>
    <map to='{GREY}'><bucket>&quot;Other regions&quot;</bucket></map>
  </encoding>
</style-rule>
</style>
"""

# ---------- worksheets ----------
sheets = []
Y, K, YQ = f("none:iyear:ok"), f("sum:nkill:qk"), f("none:iyear:qk")

# 1. Deaths by year
sheets.append(worksheet(
    "Deaths by Year",
    "Deaths peaked in 2014 and 2015, then fell by half by 2019",
    deps(["iyear", "nkill"], ["year", "sumk"], ["peak"]) + YEAR_FILTER,
    f"""<style-rule element='axis'><format attr='display' field='{K}' scope='rows' value='false' /></style-rule>
{colormap("peak", BOOL)}<style-rule element='label'><format attr='color' field='{Y}' value='{MUTED}' /><format attr='font-size' field='{Y}' value='9' /></style-rule>""",
    f"""<pane selection-relaxation-option='selection-relaxation-allow'><view><breakdown value='auto' /></view>
<mark class='Bar' /><encodings><color column='{calc_ref("peak")}' /><text column='{K}' /></encodings>
{tooltip(field_run(Y) + run(': ') + field_run(K) + run(' deaths', False, MUTED))}
<customized-label><formatted-text><run fontcolor='{MUTED}' fontsize='8'><![CDATA[<{K}>]]></run></formatted-text></customized-label>
<style><style-rule element='mark'><format attr='mark-labels-show' value='true' /><format attr='mark-labels-cull' value='true' />
<format attr='size' value='0.75' /></style-rule></style></pane>""",
    K, Y))

# 2. Deaths by region over time
def tr(text, color=INK):
    return f"<run fontcolor='{color}' fontname='{FONT_B}' fontsize='12'>{text}</run>"


REGION_TITLE = (tr("After 2016: ") + tr("Middle East &amp; North Africa", PALE) + tr(" fell; ")
                + tr("Sub-Saharan Africa", ACCENT) + tr(" and ") + tr("South Asia", HIGH) + tr(" rose"),)
sheets.append(worksheet(
    "Deaths by Region",
    REGION_TITLE,
    deps(["iyear", "nkill", "region"], ["year", "yearq", "sumk", "region"], ["rgroup"]) + YEAR_FILTER,
    colormap("rgroup", REG) + f"<style-rule element='axis'><format attr='title' field='{K}' scope='rows' value='Deaths' /></style-rule>"
    f"<style-rule element='axis'><encoding attr='space' class='0' field='{YQ}' field-type='quantitative' major-origin='2000' major-spacing='5' range-type='fixed' min='1999.5' max='2020.5' scope='cols' type='space' />"
    f"<format attr='title' field='{YQ}' scope='cols' value='' /><format attr='text-format' field='{YQ}' value='0' /></style-rule>"
    f"<style-rule element='gridline'><format attr='line-visibility' scope='rows' value='on' /><format attr='stroke-color' scope='rows' value='#232322' /></style-rule>",
    f"""<pane selection-relaxation-option='selection-relaxation-allow'><view><breakdown value='auto' /></view>
<mark class='Line' /><encodings><color column='{calc_ref("rgroup")}' /></encodings>
{tooltip(field_run(calc_ref("rgroup")) + NL + field_run(Y, False, MUTED) + run(': ') + field_run(K) + run(' deaths', False, MUTED))}
<style><style-rule element='mark'><format attr='size' value='0.9' /></style-rule></style></pane>""",
    K, YQ))

# 3. Map: proportional circles by country
sheets.append(worksheet(
    "Deaths by Country",
    "Iraq and Afghanistan account for 44% of all deaths",
    "<mapsources><mapsource name='Tableau' /></mapsources>" +
    deps(["iyear", "nkill", "country"], ["year", "sumk", "country"]) + YEAR_FILTER,
    """<style-rule element='map'><format attr='washout' value='0.2' /><format attr='map-style' value='dark' /></style-rule>
<style-rule element='map-layer'><format attr='enabled' id='tab_coastline' value='false' /></style-rule>
<style-rule element='table'><format attr='show-null-value-warning' value='false' /></style-rule>""",
    f"""<pane selection-relaxation-option='selection-relaxation-allow'><view><breakdown value='off' /></view>
<mark class='Circle' /><encodings><size column='{K}' /><lod column='{f("none:country_txt:nk")}' /></encodings>
{tooltip(field_run(f("none:country_txt:nk")) + NL + field_run(K) + run(' deaths', False, MUTED))}
<style><style-rule element='mark'><format attr='mark-color' value='{ACCENT}' /><format attr='mark-transparency' value='170' />
<format attr='size' value='2.2' /><format attr='has-stroke' value='true' /><format attr='stroke-color' value='{PAPER}' /></style-rule></style></pane>""",
    f("Latitude (generated)"), f("Longitude (generated)")))

# 4. Attack types: total deaths and deaths per attack
A = f("none:attacktype1_txt:nk")
TOPN_A = (f"<filter class='categorical' column='{A}'>"
          f"<groupfilter count='6' end='top' function='end' units='records' user:ui-marker='end' user:ui-top-by-field='true'>"
          f"<groupfilter direction='DESC' expression='SUM([nkill])' function='order' user:ui-marker='order'>"
          f"<groupfilter function='level-members' level='[none:attacktype1_txt:nk]' user:ui-enumeration='all' user:ui-marker='enumerate' />"
          f"</groupfilter></groupfilter></filter>")
sheets.append(worksheet(
    "Attack Types",
    "Bombings kill the most overall; armed assaults kill more per attack",
    deps(["iyear", "nkill", "attack"], ["year", "sumk", "attack"], ["dpa", "bomb"]) + YEAR_FILTER + TOPN_A +
    f"<computed-sort column='{A}' direction='DESC' using='{K}' />",
    f"<style-rule element='axis'><format attr='display' field='{K}' scope='cols' value='false' />"
    f"<format attr='display' field='{calc_ref('dpa')}' scope='cols' value='false' /></style-rule>" + colormap("bomb", BOOL) +
    f"<style-rule element='label'><format attr='color' field='{A}' value='{INK}' /></style-rule>"
    f"<style-rule element='header'><format attr='width' field='{A}' value='230' /></style-rule>",
    f"""<pane selection-relaxation-option='selection-relaxation-allow'><view><breakdown value='auto' /></view>
<mark class='Bar' /><encodings><color column='{calc_ref("bomb")}' /></encodings>
<style><style-rule element='mark'><format attr='mark-labels-show' value='true' /><format attr='size' value='0.7' /></style-rule></style></pane>
<pane id='1' selection-relaxation-option='selection-relaxation-allow' x-axis-name='{K}'><view><breakdown value='auto' /></view>
<mark class='Bar' /><encodings><color column='{calc_ref("bomb")}' /><text column='{K}' /></encodings>
{tooltip(field_run(A) + NL + field_run(K) + run(' deaths', False, MUTED))}
<customized-label><formatted-text><run fontcolor='{MUTED}' fontsize='8'><![CDATA[<{K}>]]></run></formatted-text></customized-label>
<style><style-rule element='mark'><format attr='mark-labels-show' value='true' /><format attr='size' value='0.7' /></style-rule></style></pane>
<pane id='2' selection-relaxation-option='selection-relaxation-allow' x-axis-name='{calc_ref("dpa")}'><view><breakdown value='auto' /></view>
<mark class='Bar' /><encodings><text column='{calc_ref("dpa")}' /></encodings>
{tooltip(field_run(A) + NL + field_run(calc_ref("dpa")) + run(' deaths per attack', False, MUTED))}
<customized-label><formatted-text><run fontcolor='{MUTED}' fontsize='8'><![CDATA[<{calc_ref("dpa")}>]]></run></formatted-text></customized-label>
<style><style-rule element='mark'><format attr='mark-color' value='{MID}' /><format attr='mark-labels-show' value='true' /><format attr='size' value='0.7' /></style-rule></style></pane>""",
    A, f"({K} + {calc_ref('dpa')})"))

# 5. Targets: top 6
T = f("none:targtype1_txt:nk")
TOPN = (f"<filter class='categorical' column='{T}'>"
        f"<groupfilter count='6' end='top' function='end' units='records' user:ui-marker='end' user:ui-top-by-field='true'>"
        f"<groupfilter direction='DESC' expression='SUM([nkill])' function='order' user:ui-marker='order'>"
        f"<groupfilter function='level-members' level='[none:targtype1_txt:nk]' user:ui-enumeration='all' user:ui-marker='enumerate' />"
        f"</groupfilter></groupfilter></filter>")
sheets.append(worksheet(
    "Targets",
    "Private citizens make up a third of all deaths",
    deps(["iyear", "nkill", "target"], ["year", "sumk", "target"], ["civ"]) + YEAR_FILTER + TOPN +
    f"<computed-sort column='{T}' direction='DESC' using='{K}' />",
    f"<style-rule element='axis'><format attr='display' field='{K}' scope='cols' value='false' /></style-rule>"
    f"<style-rule element='label'><format attr='color' field='{T}' value='{INK}' /></style-rule>" + colormap("civ", BOOL),
    f"""<pane selection-relaxation-option='selection-relaxation-allow'><view><breakdown value='auto' /></view>
<mark class='Bar' /><encodings><color column='{calc_ref("civ")}' /><text column='{K}' /></encodings>
{tooltip(field_run(T) + NL + field_run(K) + run(' deaths', False, MUTED))}
<customized-label><formatted-text><run fontcolor='{MUTED}' fontsize='8'><![CDATA[<{K}>]]></run></formatted-text></customized-label>
<style><style-rule element='mark'><format attr='mark-labels-show' value='true' /><format attr='size' value='0.7' /></style-rule></style></pane>""",
    T, K))


# 6. KPI tiles
def kpi(name, inst_keys, cols, calcs, ref, label, fmt=""):
    pane = f"""<pane selection-relaxation-option='selection-relaxation-allow'><view><breakdown value='auto' /></view>
<mark class='Text' /><encodings><text column='{ref}' /></encodings>
<customized-label><formatted-text>
<run fontcolor='{MUTED}' fontname='{FONT}' fontsize='10'>{label}</run>{NL}
<run fontcolor='{INK}' fontname='{FONT_B}' fontsize='24'><![CDATA[<{ref}>]]></run>
</formatted-text></customized-label>
<style><style-rule element='cell'><format attr='text-align' value='left' /><format attr='vertical-align' value='center' /></style-rule>
<style-rule element='mark'><format attr='mark-labels-show' value='true' /></style-rule></style></pane>"""
    style = fmt
    return worksheet(name, "", deps(cols, inst_keys, calcs) + YEAR_FILTER, style, pane, "", "")


sheets.append(kpi("KPI Deaths", ["year", "sumk"], ["iyear", "nkill"], [], K, "Deaths, 2000 to 2020",
                  f"<style-rule element='cell'><format attr='text-format' field='{K}' value='n#,##0' /></style-rule>"))
sheets.append(kpi("KPI Attacks", ["year", "cnt"], ["iyear", "obj"], [], f(CNT[1:-1]) if False else f"[{DS}].{CNT}", "Attacks recorded",
                  f"<style-rule element='cell'><format attr='text-format' field='[{DS}].{CNT}' value='n#,##0' /></style-rule>"))
sheets.append(kpi("KPI Peak", ["year"], ["iyear", "nkill"], ["peakv"], calc_ref("peakv"), "Deaths in the peak year, 2014",
                  f"<style-rule element='cell'><format attr='text-format' field='{calc_ref('peakv')}' value='n#,##0' /></style-rule>"))
sheets.append(kpi("KPI Per Attack", ["year"], ["iyear", "nkill"], ["dpa"], calc_ref("dpa"), "Deaths per attack",
                  f"<style-rule element='cell'><format attr='text-format' field='{calc_ref('dpa')}' value='n#,##0.00' /></style-rule>"))


# ---------- dashboard ----------
def U(px, axis):
    return round(px * 100000 / (W_PX if axis == "x" else H_PX))


_zid = [100]


def zone(x, y, w, h, inner):
    _zid[0] += 1
    return (f"<zone h='{U(h, 'y')}' id='{_zid[0]}' w='{U(w, 'x')}' x='{U(x, 'x')}' y='{U(y, 'y')}' {inner}")


def sheet_zone(name, x, y, w, h, title=True):
    st = "" if title else " show-title='false'"
    return zone(x, y, w, h, f"name='{name}'{st}><zone-style><format attr='margin' value='0' /></zone-style></zone>")


def rule_zone(x, y, w):
    return zone(x, y, w, 1, f"type-v2='empty'><zone-style><format attr='background-color' value='#2a2a28' /><format attr='margin' value='0' /></zone-style></zone>")


def text_zone(x, y, w, h, runs):
    return zone(x, y, w, h, f"type-v2='text'><formatted-text>{runs}</formatted-text><zone-style><format attr='margin' value='0' /></zone-style></zone>")


M, G = 40, 24
CW = W_PX - 2 * M
HALF = (CW - G) // 2
QUART = (CW - 3 * G) // 4
z = []
z.append(text_zone(M, 30, CW, 132,
                   f"<run fontcolor='{MUTED}' fontname='{FONT}' fontsize='10'>Global Terrorism Database  |  2000 to 2020  |  139,872 attacks</run>{NL}"
                   f"<run fontcolor='{INK}' fontname='{FONT_X}' fontsize='28'>Terrorism peaked in 2014, then moved south</run>{NL}"
                   f"<run fontcolor='{MUTED}' fontname='{FONT}' fontsize='12'>Deaths rose more than fivefold from 2011 to 2014, driven by ISIL in Iraq and Boko Haram in Nigeria. "
                   f"After 2016 the toll shifted: by 2020, </run><run fontcolor='{ACCENT}' fontname='{FONT_B}' fontsize='12'>Sub-Saharan Africa</run>"
                   f"<run fontcolor='{MUTED}' fontname='{FONT}' fontsize='12'> and </run><run fontcolor='{HIGH}' fontname='{FONT_B}' fontsize='12'>South Asia</run>"
                   f"<run fontcolor='{MUTED}' fontname='{FONT}' fontsize='12'> carried 86% of all deaths.</run>"))
z.append(rule_zone(M, 172, CW))
kp = ["KPI Deaths", "KPI Attacks", "KPI Peak", "KPI Per Attack"]
for i, n in enumerate(kp):
    z.append(sheet_zone(n, M + i * (QUART + G), 188, QUART, 70, title=False))
z.append(rule_zone(M, 270, CW))
z.append(sheet_zone("Deaths by Year", M, 288, CW, 262))
z.append(text_zone(M + 8, 330, 440, 64,
                   f"<run fontcolor='{ACCENT}' fontname='{FONT_B}' fontsize='11'>2014: 44,648 deaths, the deadliest year</run>{NL}"
                   f"<run fontcolor='{MUTED}' fontname='{FONT}' fontsize='10'>ISIL (10,392) and Boko Haram (7,112) alone caused 39% of them.</run>"))
z.append(text_zone(1110, 300, 250, 48,
                   f"<run fontcolor='{INK}' fontname='{FONT_B}' fontsize='10'>2020: deaths rose again, up 12% on 2019</run>{NL}"
                   f"<run fontcolor='{MUTED}' fontname='{FONT}' fontsize='9'>The first rise since the 2014 peak.</run>"))
z.append(sheet_zone("Deaths by Region", M, 578, HALF, 260))
z.append(sheet_zone("Deaths by Country", M + HALF + G, 578, HALF, 260))
z.append(sheet_zone("Attack Types", M, 862, HALF, 200))
z.append(sheet_zone("Targets", M + HALF + G, 862, HALF, 200))
z.append(text_zone(M, 1074, CW, 34,
                   f"<run fontcolor='{MUTED}' fontname='{FONT}' fontsize='8'>Source: START, Global Terrorism Database (June 2022 release), events 2000 to 2020. "
                   f"Deaths missing in 4.6% of events are counted as 0, so totals are lower bounds. "
                   f"Events coded as doubtful terrorism (17.3%) are included. Deaths per attack = total deaths / attacks. Click a year bar to filter the totals, map and breakdowns.</run>"))

zones = (f"<zones><zone h='100000' id='4' type-v2='layout-basic' w='100000' x='0' y='0'>"
         + "".join(s.replace("<zone h=", "<zone floating='true' h=", 1) for s in z)
         + "</zone></zones>")
dash = (f"<dashboards><dashboard name='GTD Dashboard'>"
        f"<style><style-rule element='table'><format attr='background-color' value='{PAPER}' /></style-rule></style>"
        f"<size maxheight='{H_PX}' maxwidth='{W_PX}' minheight='{H_PX}' minwidth='{W_PX}' sizing-mode='fixed' />"
        f"{zones}<simple-id uuid='{uid()}' /></dashboard></dashboards>")

# filter action: clicking a year bar filters the other sheets
targets = ["Deaths by Region", "Deaths by Country", "Attack Types", "Targets"] + kp
action = (f"<actions><action caption='Filter by year' name='[Action_rb_year]'>"
          f"<activation auto-clear='true' type='on-select' />"
          f"<source dashboard='GTD Dashboard' type='sheet' worksheet='Deaths by Year' />"
          f"<command command='tsc:tsl-filter'><param name='special-fields' value='all' />"
          f"<param name='target' value='GTD Dashboard' />"
          f"<param name='exclude' value='Deaths by Year,Deaths by Region,KPI Peak' /></command></action></actions>")

CARDS = ("<cards><edge name='left'><strip size='160'><card type='pages' /><card type='filters' /><card type='marks' /></strip></edge>"
         "<edge name='top'><strip size='2147483647'><card type='columns' /></strip><strip size='2147483647'><card type='rows' /></strip>"
         "<strip size='31'><card type='title' /></strip></edge></cards>")
names = ["Deaths by Year", "Deaths by Region", "Deaths by Country", "Attack Types", "Targets"] + kp
viewpoints = "".join(f"<viewpoint name='{n}'><zoom type='entire-view' /></viewpoint>" for n in names)
windows = (f"<windows source-height='30'><window class='dashboard' maximized='true' name='GTD Dashboard'>"
           f"<viewpoints>{viewpoints}</viewpoints><active id='-1' /><simple-id uuid='{uid()}' /></window>"
           + "".join(f"<window class='worksheet' hidden='true' maximized='true' name='{n}'>{CARDS}<simple-id uuid='{uid()}' /></window>" for n in names)
           + "</windows>")

# ---------- assemble ----------
src = open(SRC, encoding="utf-8").read()
head = src[: src.index("<datasources>")]
head = re.sub(r"<color-palette custom='true'.*?</color-palette>", "", head, flags=re.S)
ds = src[src.index("<datasources>"): src.index("</datasources>") + len("</datasources>")]
# drop the old parameters datasource and replace the old palette rules with the new ones
ds = re.sub(r"<datasource hasconnection='false' inline='true' name='Parameters'.*?</datasource>", "", ds, flags=re.S)
ds = re.sub(r"<style>\s*<style-rule element='mark'>.*?</style>", PALETTE, ds, count=1, flags=re.S)
for old, new in [
    ("<column caption='Year' datatype='integer' name='[iyear]' role='measure' type='quantitative' />", COLS["iyear"]),
    ("<column caption='Number of Fatalities' datatype='real' name='[nkill]' role='measure' type='quantitative' />", COLS["nkill"]),
    ("<column caption='Region Txt' datatype='string' name='[region_txt]' role='dimension' type='nominal' />", COLS["region"]),
    ("<column caption='Target Groups' datatype='string' name='[targtype1_txt]' role='dimension' type='nominal' />", COLS["target"]),
    ("<column caption='Attack Type' datatype='string' name='[attacktype1_txt]' role='dimension' type='nominal' />", COLS["attack"]),
    ("<column caption='Terrorism Attacks' datatype='table'", "<column caption='Attacks' datatype='table'"),
]:
    assert old in ds, old
    ds = ds.replace(old, new, 1)
anchor = "<column caption='Weapon Type' datatype='string' name='[weaptype1_txt]' role='dimension' type='nominal' />"
ds = ds.replace(anchor, anchor + "".join(calc_col(k) for k in CALCS)
                + "".join(calc_inst(k) for k in ("peak", "rgroup", "civ", "bomb")), 1)
mapsrc = "<mapsources><mapsource name='Tableau' /></mapsources>"

out = head + ds + mapsrc + action + "<worksheets>" + "".join(sheets) + "</worksheets>" + dash + windows + "</workbook>\n"
open(OUT, "w", encoding="utf-8").write(out)
print("wrote", OUT, len(out))
