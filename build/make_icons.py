"""Draw line-style navigation icons (24-unit grid, Lucide-like strokes) as transparent PNGs."""
import sys
from PIL import Image, ImageDraw
OUT = sys.argv[1]
S = 512; U = S / 24; SW = int(2 * U)          # 2-unit stroke
def P(x, y): return (x * U, y * U)
def box(x0, y0, x1, y1): return [x0 * U, y0 * U, x1 * U, y1 * U]
def overview(d, c):
    for x, y, w, h in [(3, 3, 7, 9), (14, 3, 7, 5), (14, 12, 7, 9), (3, 16, 7, 5)]:
        d.rounded_rectangle(box(x, y, x + w, y + h), radius=1.2 * U, outline=c, width=SW)
def where(d, c):
    d.ellipse(box(2, 2, 22, 22), outline=c, width=SW)
    d.ellipse(box(7.5, 2, 16.5, 22), outline=c, width=SW)
    d.line([P(2.5, 12), P(21.5, 12)], fill=c, width=SW)
def how(d, c):
    d.ellipse(box(2, 2, 22, 22), outline=c, width=SW)
    d.ellipse(box(8, 8, 16, 16), outline=c, width=SW)
    for a, b in [((12, 1), (12, 6)), ((12, 18), (12, 23)), ((1, 12), (6, 12)), ((18, 12), (23, 12))]:
        d.line([P(*a), P(*b)], fill=c, width=SW)
def who(d, c):
    d.ellipse(box(5, 3, 13, 11), outline=c, width=SW)
    d.arc(box(1.5, 14, 16.5, 29), 180, 360, fill=c, width=SW)
    d.arc(box(13, 3.2, 19.5, 10.8), 270, 90, fill=c, width=SW)
    d.arc(box(15, 14.5, 23, 28.5), 270, 360, fill=c, width=SW)
def notes(d, c):
    d.ellipse(box(2, 2, 22, 22), outline=c, width=SW)
    d.line([P(12, 11), P(12, 17)], fill=c, width=SW)
    r = 1.3 * U; d.ellipse([12 * U - r, 7.3 * U - r, 12 * U + r, 7.3 * U + r], fill=c)
def sun(d, c):
    d.ellipse(box(7.5, 7.5, 16.5, 16.5), outline=c, width=SW)
    import math
    for k in range(8):
        a = k * math.pi / 4
        d.line([P(12 + 7 * math.cos(a), 12 + 7 * math.sin(a)), P(12 + 10 * math.cos(a), 12 + 10 * math.sin(a))], fill=c, width=SW)
def moon(d, c):
    """Crescent outline: a disc minus an offset disc, then the shape minus its own erosion by one stroke width."""
    from PIL import ImageChops, ImageFilter
    m = Image.new("L", (S, S), 0); md = ImageDraw.Draw(m)
    md.ellipse(box(3, 3, 21, 21), fill=255); md.ellipse(box(10, -1, 25, 14), fill=0)
    e = m
    for _ in range(SW // 2):
        e = e.filter(ImageFilter.MinFilter(3))
    d._image.paste(Image.new("RGBA", (S, S), c), (0, 0), ImageChops.subtract(m, e))
ICONS = dict(overview=overview, where=where, how=how, who=who, notes=notes)
THEMES = {"": dict(on=(215, 38, 61, 255), off=(140, 138, 133, 255)),
          "l_": dict(on=(215, 38, 61, 255), off=(107, 105, 100, 255))}
for pre, COL in THEMES.items():
    for name, fn in ICONS.items():
        for state, c in COL.items():
            im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); fn(ImageDraw.Draw(im), c)
            im.resize((64, 64), Image.LANCZOS).save(f"{OUT}/{pre}nav_{name}_{state}.png")
    # theme switch: a sun on the dark pages (go light), a moon on the light pages (go dark)
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); (moon if pre else sun)(ImageDraw.Draw(im), COL["off"])
    im.resize((64, 64), Image.LANCZOS).save(f"{OUT}/{pre}nav_theme.png")
COL = THEMES[""]
print("icons written")

# ---- download icon (PDF export) and the floating rail ("island") backgrounds ----
def download(d, c):
    d.line([P(12, 3), P(12, 15)], fill=c, width=SW)
    d.line([P(7, 10.5), P(12, 15.5), P(17, 10.5)], fill=c, width=SW, joint="curve")
    d.line([P(4, 15), P(4, 20), P(20, 20), P(20, 15)], fill=c, width=SW, joint="curve")
for pre, C_ in THEMES.items():
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); download(ImageDraw.Draw(im), C_["off"])
    im.resize((64, 64), Image.LANCZOS).save(f"{OUT}/{pre}nav_pdf_off.png")

# geometry shared with build_twb.py (keep in sync): rail 68 x 440 px, slots of 64 px
RAIL_W, RAIL_H, SLOT, TOP = 68, 512, 64, 16
SLOTS = {"Overview": TOP, "Where": TOP + SLOT, "How": TOP + 2 * SLOT, "Who": TOP + 3 * SLOT,
         "Notes": TOP + 4 * SLOT + 24, "PDF": TOP + 5 * SLOT + 24, "Theme": TOP + 6 * SLOT + 36}
DIV_Y = TOP + 4 * SLOT + 12
K = 4  # supersampling
RAILC = {"": ((28, 28, 27, 255), (48, 47, 45, 255), (52, 51, 49, 255)),
         "l_": ((255, 255, 255, 255), (221, 218, 212, 255), (228, 225, 219, 255))}
for pre, (fill, edge, div) in RAILC.items():
    for page in ["Overview", "Where", "How", "Who", "Notes"]:
        im = Image.new("RGBA", (RAIL_W * K, RAIL_H * K), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, RAIL_W * K - 1, RAIL_H * K - 1], radius=24 * K, fill=fill, outline=edge, width=1 * K)
        for dy in (DIV_Y, TOP + 6 * SLOT + 28):   # dividers above Notes and above the theme switch
            d.line([(16 * K, dy * K), ((RAIL_W - 16) * K, dy * K)], fill=div, width=K)
        # the active page is shown by the red icon and bold label only
        im.resize((RAIL_W * 2, RAIL_H * 2), Image.LANCZOS).save(f"{OUT}/{pre}rail_{page.lower()}.png")
print("rail written")

# fully transparent image for invisible navigation buttons laid over peek charts
Image.new("RGBA", (8, 8), (0, 0, 0, 0)).save(f"{OUT}/clear.png")
print("clear written")
