"""Layout audit for the generated workbook: every card's gaps to its neighbours and to the page edges, and every
element's inset from the left, right, top and bottom of the card it sits in.

Usage: python build/check_layout.py dashboard/gtd_dashboard.twb [--all]
Rules (px, on the 1400 x 960 canvas):
  page   cards start at the 40 px margin on the left, top and right; the last card row ends at the content bottom
  gaps   neighbouring cards are 24 px apart, horizontally and vertically
  inset  content sits 20 px from every edge of its card;
  space  elements inside a card are at least 8 px apart; a caption may sit 4 px from what it labels;
         left and right insets match, so content is centred in its card
"""
import re
import sys

W, H, M, G, P, PT = 1400, 960, 40, 24, 20, 20
GAP = 8
CAPTION_GAP = 4                             # a caption (text up to 18 px tall) may sit 4 px from what it labels
TOL = 1


def zones(body):
    out = []
    for m in re.finditer(r"<zone floating='true' h='(\d+)' id='(\d+)' w='(\d+)' x='(-?\d+)' y='(-?\d+)' ([^>]*)>", body):
        h, i, w, x, y, rest = m.groups()
        x, w = round(int(x) * W / 100000), round(int(w) * W / 100000)
        y, h = round(int(y) * H / 100000), round(int(h) * H / 100000)
        inner = body[m.end():m.end() + 500]
        if "shape_" in rest:
            # a rounded shape is a top band image (named with the shape's full size), a solid body and a bottom band
            name_ = rest.split("shape_")[1].split("'")[0]
            if name_.endswith("_whole.png"):
                out.append(dict(kind="track", x=x, y=y, w=w, h=h, label=""))
            elif name_.endswith("_top.png") or name_.endswith("_tl.png"):
                # a rounded card: its top-left corner image is named with the card's full size
                cw, ch = map(int, name_.split("_")[0].split("x"))
                kind = "card" if name_.endswith("_1_tl.png") or name_.endswith("_1_top.png") else "track"
                out.append(dict(kind=kind, x=x, y=y, w=cw, h=ch, label=""))
            continue
        if "type-v2='bitmap'" in rest and ("corner_" in rest or "shadow_" in rest):
            continue                        # the other corners and the shadow strip belong to the card above
        overlay = "dashboard-object" in rest and inner.split("</zone>")[0].count("clear.png</image-path>") > 0
        if "type-v2='empty'" in rest or "clear.png" in rest or overlay:
            continue                        # rules, blockers and invisible overlay buttons carry no content
        if "name='" in rest:
            label = re.search(r"name='([^']+)'", rest).group(1)
            kind = "sheet"
        elif "dashboard-object" in rest:
            label, kind = "button", "button"
        else:
            label = re.sub(r"<[^>]+>", "", inner)[:34].strip()
            kind = "text"
        out.append(dict(kind=kind, x=x, y=y, w=w, h=h, label=label))
    return out


def inside(a, c):
    return a["x"] >= c["x"] - TOL and a["y"] >= c["y"] - TOL and a["x"] + a["w"] <= c["x"] + c["w"] + TOL and a["y"] + a["h"] <= c["y"] + c["h"] + TOL


def audit(path, show_all=False):
    s = open(path, encoding="utf-8").read()
    problems = 0
    for db in re.finditer(r"<dashboard name='([^']+)'>(.*?)</dashboard>", s, re.S):
        name, body = db.group(1), db.group(2)
        if name.endswith("(light)"):
            continue                        # light pages share the geometry
        zs = zones(body)
        cards = [z for z in zs if z["kind"] == "card"]
        lines = []
        # page margins
        lefts = min(c["x"] for c in cards); rights = max(c["x"] + c["w"] for c in cards); tops = min(c["y"] for c in cards)
        if lefts != M: lines.append(f"page: leftmost card at x={lefts}, margin should be {M}")
        if W - rights != M: lines.append(f"page: right margin {W - rights}, should be {M}")
        if tops != M: lines.append(f"page: top card at y={tops}, margin should be {M}")
        # gaps between neighbouring cards
        for a in cards:
            for b in cards:
                if a is b: continue
                vov = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
                hov = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
                if vov > 0 and b["x"] >= a["x"] + a["w"] - TOL:
                    gap = b["x"] - (a["x"] + a["w"])
                    if not any(c is not a and c is not b and c["x"] >= a["x"] + a["w"] - TOL and c["x"] + c["w"] <= b["x"] + TOL
                               and min(c["y"] + c["h"], a["y"] + a["h"]) > max(c["y"], a["y"]) for c in cards):
                        if abs(gap - G) > TOL: lines.append(f"gap: {gap}px between cards at x{a['x']},y{a['y']} and x{b['x']},y{b['y']} (horizontal), should be {G}")
                if hov > 0 and b["y"] >= a["y"] + a["h"] - TOL:
                    gap = b["y"] - (a["y"] + a["h"])
                    if not any(c is not a and c is not b and c["y"] >= a["y"] + a["h"] - TOL and c["y"] + c["h"] <= b["y"] + TOL
                               and min(c["x"] + c["w"], a["x"] + a["w"]) > max(c["x"], a["x"]) for c in cards):
                        if abs(gap - G) > TOL: lines.append(f"gap: {gap}px between cards at x{a['x']},y{a['y']} and x{b['x']},y{b['y']} (vertical), should be {G}")
        # insets of content inside each card
        for c in cards:
            kids = [z for z in zs if z["kind"] not in ("card",) and inside(z, c)]
            if not kids: continue
            l = min(k["x"] for k in kids) - c["x"]; r = c["x"] + c["w"] - max(k["x"] + k["w"] for k in kids)
            t = min(k["y"] for k in kids) - c["y"]; b_ = c["y"] + c["h"] - max(k["y"] + k["h"] for k in kids)
            tag = f"card x{c['x']},y{c['y']} {c['w']}x{c['h']}"
            bad = []
            if abs(l - P) > TOL and not (c["w"] <= 80): bad.append(f"left {l}")
            if abs(r - P) > TOL and not (c["w"] <= 80): bad.append(f"right {r}")
            if abs(l - r) > TOL: bad.append(f"left {l} vs right {r}")
            if t < PT - TOL: bad.append(f"top {t}")
            if b_ < PT - TOL: bad.append(f"bottom {b_}")
            if abs(t - b_) > 8 and c["h"] < 140: bad.append(f"top {t} vs bottom {b_} (short card not centred)")
            for k in kids:
                for side, v in (("left", k["x"] - c["x"]), ("right", c["x"] + c["w"] - k["x"] - k["w"]),
                                ("top", k["y"] - c["y"]), ("bottom", c["y"] + c["h"] - k["y"] - k["h"])):
                    if v < (P if side in ("left", "right") else PT) - TOL and k["kind"] != "track" and c["w"] > 80:
                        bad.append(f"{k['kind']} '{k['label']}' {side} inset {v}")
            # spacing between elements: at least GAP apart, unless one sits on the other's track
            real = [k for k in kids if k["kind"] != "track"]
            tracks = [k for k in kids if k["kind"] == "track"]
            for i1, a1 in enumerate(real):
                for a2 in real[i1 + 1:]:
                    if any(inside(a1, t_) and inside(a2, t_) for t_ in tracks):
                        continue                # segments of one control share a track and touch by design
                    hov = min(a1["x"] + a1["w"], a2["x"] + a2["w"]) - max(a1["x"], a2["x"])
                    vov = min(a1["y"] + a1["h"], a2["y"] + a2["h"]) - max(a1["y"], a2["y"])
                    if hov > 0 and vov > 0:
                        bad.append(f"'{a1['label'][:18]}' overlaps '{a2['label'][:18]}'")
                    elif hov > 0 and -vov < (CAPTION_GAP if min(a1["h"], a2["h"]) <= 18 and "text" in (a1["kind"], a2["kind"]) else GAP):
                        bad.append(f"'{a1['label'][:18]}' and '{a2['label'][:18]}' only {-vov}px apart vertically")
                    elif vov > 0 and -hov < GAP:
                        bad.append(f"'{a1['label'][:18]}' and '{a2['label'][:18]}' only {-hov}px apart horizontally")
            if bad: lines.append(f"inset: {tag}: " + "; ".join(dict.fromkeys(bad)))
            elif show_all: lines.append(f"ok: {tag}: l{l} r{r} t{t} b{b_}")
        print(f"== {name}: {len(cards)} cards, {len([l for l in lines if not l.startswith('ok')])} problems")
        for l in lines: print("  " + l)
        problems += len([l for l in lines if not l.startswith("ok")])
    return problems


if __name__ == "__main__":
    n = audit(sys.argv[1], "--all" in sys.argv)
    print("TOTAL", n)
    sys.exit(1 if n else 0)
