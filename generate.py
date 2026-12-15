"""
Builds the static SVGs for the GitHub profile README (header with binary face + project cards).
Edit the DATA section, then run from this folder:

    pip install pillow
    python generate.py

Plain SVG + CSS animation, no JS, so GitHub renders it.
Live numbers (contribution graph, languages) are built separately by
scripts/profile_stats.py, which the GitHub Action runs every day.
"""
import io
import math
import random
import re
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).parent
OUT = ROOT / "assets"
OUT.mkdir(exist_ok=True)

# ----------------------------------------------------------------- DATA ----
NAME = "Saurabh Jaiswal"
ROLES = ["Android Developer", "Java & Kotlin Developer", "GIS & Utility Apps"]
TAGLINE = "Android apps for power utilities: maps, GIS, field data"
AVATAR_URL = "https://avatars.githubusercontent.com/u/159525615?v=4&s=460"
AVATAR_CACHE = ROOT / "scripts" / "avatar.jpg"

# Subject outline on the 460x460 avatar (head + shoulders). Everything outside is background.
FACE_POLY = [(95, 130), (110, 60), (160, 20), (230, 8), (300, 25), (330, 70), (330, 120), (310, 150),
             (305, 200), (300, 240), (280, 270), (260, 285), (275, 300), (330, 310), (390, 340),
             (430, 400), (450, 460), (0, 460), (0, 290), (60, 265), (120, 255), (120, 215), (100, 180)]

# file, status, title, lines (keep each under ~44 chars on half cards), language, colour, stack, wide
PROJECTS = [
    ("kseb", "Production", "KSEB UtilityNet",
     ["Android app for Kerala State Electricity Board:",
      "network survey, GIS maps, load-flow studies",
      "and SLD uploads to the KSEB document system."],
     "Java", "#b07219", "Android · osmdroid · OIDC SSO", True),
    ("phitech", "Shipped", "PhiTech Web",
     ["Web console for utility operations:",
      "consumers, meters, feeders, transformers."],
     "JavaScript", "#f1e05a", "React · Vite · Tailwind", False),
    ("veilstrike", "In progress", "VeilStrike",
     ["Tactical stealth shooter built in Unity.",
      "Takedowns, light & shadow, night vision."],
     "C#", "#178600", "Unity · Guard AI", False),
]

# --------------------------------------------------------------- THEME ----
BG, BG2, BORDER = "#0d1117", "#0a1410", "#1f2d24"
G, G2, G3, TXT, MUTED = "#39d353", "#26a641", "#0e4429", "#e6edf3", "#8b949e"
MONO = "font-family:Consolas,'JetBrains Mono','SF Mono','Courier New',monospace"
SANS = "font-family:'Segoe UI',-apple-system,Ubuntu,'Helvetica Neue',Arial,sans-serif"


def svg(w, h, body, style=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">\n'
            f'<style>.m{{{MONO}}}.s{{{SANS}}}{style}</style>\n{body}\n</svg>\n')


def write(name, content):
    (OUT / name).write_text(content, encoding="utf-8")
    print("wrote", OUT / name, f"({len(content)//1024} KB)")


# ---------------------------------------------------------- BINARY FACE ----
def face_grid(cols, rows):
    """Return rows x cols of (char, level 0..5) from the avatar; level 0 = blank."""
    from PIL import Image, ImageDraw, ImageFilter, ImageOps

    if not AVATAR_CACHE.exists():
        AVATAR_CACHE.parent.mkdir(exist_ok=True)
        AVATAR_CACHE.write_bytes(urllib.request.urlopen(AVATAR_URL, timeout=30).read())
    im = Image.open(io.BytesIO(AVATAR_CACHE.read_bytes())).convert("RGB").resize((460, 460))

    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).polygon(FACE_POLY, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(6))

    # Green channel: the red backdrop and red shirt go dark, lit skin stays bright.
    gch = ImageOps.equalize(im.split()[1], mask=mask.point(lambda v: 255 if v > 200 else 0))
    lum = ImageOps.autocontrast(im.convert("L"), cutoff=1)
    edges = ImageOps.autocontrast(lum.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(1)), cutoff=2)

    box = (65, 0, 445, 388)  # crop matches the cols*cw : rows*ch aspect
    def small(img):
        return img.crop(box).resize((cols, rows), Image.LANCZOS)
    gch, edges, mask = small(gch), small(edges), small(mask)

    rnd = random.Random(14)
    grid = []
    for y in range(rows):
        row = []
        for x in range(cols):
            m = mask.getpixel((x, y)) / 255
            v = max(gch.getpixel((x, y)) / 255, 0.45 * edges.getpixel((x, y)) / 255)
            v = (0.12 + 0.88 * v ** 1.8) * m           # dark hair/jacket still shows faintly
            if v < 0.09:
                lvl = 1 if rnd.random() < 0.035 else 0  # sparse background bits
            else:
                lvl = min(5, 1 + int(v * 5.4))
            ch = "1" if rnd.random() < max(v, 0.15) else "0"
            row.append((ch, lvl))
        grid.append(row)
    return grid


def face_raster(x0, y0, cols=72, rows=60, cw=5.4, ch=6.6, scale=1.6, band_rows=2):
    """Animated binary portrait, rendered fast.

    The digits are drawn once into two transparent PNGs (A and B, with different
    random bits) instead of thousands of live <text> glyphs, which browsers had to
    repaint every frame. The face is then cut into horizontal bands; each band
    swaps A/B on its own timer (bits flip), rides a brightness wave, and slides in
    from the side when the face rebuilds. Glitch copies are tinted <use>s of A.
    Returns (defs, body)."""
    import base64
    from PIL import Image, ImageDraw, ImageFont
    op = {1: .35, 2: .62, 3: .82, 4: .95, 5: 1}
    grid = face_grid(cols, rows)
    W, H = cols * cw, rows * ch + 2
    font = ImageFont.truetype("consolab.ttf", 7.8 * scale)
    rnd = random.Random(99)

    def hexrgb(c):
        return tuple(int(c[i:i+2], 16) for i in (1, 3, 5))

    def render(flip):
        im = Image.new("RGBA", (round(W * scale), round(H * scale)), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for y, row in enumerate(grid):
            for x, (c, lvl) in enumerate(row):
                if not lvl:
                    continue
                if flip and rnd.random() < .6:
                    c = "1" if c == "0" else "0"
                rgb = hexrgb(TXT if lvl == 5 else G)
                d.text((x * cw * scale, (y + 1) * ch * scale), c, font=font,
                       fill=rgb + (round(255 * op[lvl]),), anchor="ls")
        im = im.quantize(colors=48, method=Image.Quantize.FASTOCTREE)
        buf = io.BytesIO()
        im.save(buf, "PNG", optimize=True)
        return base64.b64encode(buf.getvalue()).decode()

    a, b = render(False), render(True)
    print(f"face images: {len(a)//1024} KB + {len(b)//1024} KB")
    defs = [f'<image id="fA" x="{x0}" y="{y0}" width="{W:.1f}" height="{H:.1f}" href="data:image/png;base64,{a}"/>',
            f'<image id="fB" x="{x0}" y="{y0}" width="{W:.1f}" height="{H:.1f}" href="data:image/png;base64,{b}"/>']

    bands = []
    nb = (rows + band_rows - 1) // band_rows
    glitch = set(rnd.sample(range(nb), 5))
    for k in range(nb):
        by, bh = y0 + k * band_rows * ch, band_rows * ch
        defs.append(f'<clipPath id="fr{k}"><rect x="{x0-20}" y="{by + 1:.1f}" width="{W+40:.0f}" height="{bh:.1f}"/></clipPath>')
        fd = rnd.uniform(.6, 2.6)
        inner = (f'<use href="#fA" class="fa" style="animation-duration:{fd:.2f}s"/>'
                 f'<use href="#fB" class="fb" style="animation-duration:{fd:.2f}s"/>')
        if k in glitch:
            inner = f'<g class="gl" style="animation-delay:-{rnd.uniform(0, 7):.1f}s">{inner}</g>'
        side = -1 if rnd.random() < .5 else 1
        fly = (f'--dx:{side * rnd.uniform(260, 460):.0f}px;--dy:0px;'
               f'--ex:{-side * rnd.uniform(200, 420):.0f}px;--ey:0px;'
               f'animation-delay:{k/nb*1.3 + rnd.uniform(0, .25):.2f}s')
        bands.append(f'<g clip-path="url(#fr{k})"><g class="wv" style="animation-delay:{k*band_rows*0.058:.2f}s">'
                     f'<g class="frow" style="{fly}">{inner}</g></g></g>')
    return "".join(defs), "\n".join(bands)


def rain(x0, y0, w, h, n=16, seed=3):
    """Falling binary columns (CSS translate loop)."""
    rnd = random.Random(seed)
    cols = []
    for i in range(n):
        x = x0 + (i + rnd.random() * .6) * w / n
        L = rnd.randint(8, 16)
        txt = "".join(f'<tspan x="{x:.0f}" dy="14"{" fill-opacity=\".25\"" if k < L-1 else " fill=\"#fff\""}>{rnd.choice("01")}</tspan>'
                      for k in range(L))
        dur, delay = rnd.uniform(5, 11), -rnd.uniform(0, 10)
        cols.append(f'<text class="m drop" y="{y0 - L*14}" font-size="12" fill="{G}" '
                    f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">{txt}</text>')
    return f'<g opacity=".5">{"".join(cols)}</g>'


def chamfer(x, y, w, h, c=14):
    """Sci-fi panel outline: rectangle with two cut corners."""
    return f"M{x+c},{y} H{x+w} V{y+h-c} L{x+w-c},{y+h} H{x} V{y+c} Z"


NAME_FONT = ["segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"]
SPIDER = ["#ff2bd6", "#00e5ff", "#ffe600"]        # magenta, cyan, yellow: Spider-Verse print offsets
NAME_PERIOD = 9.0                                # one assemble / hold / burst cycle (s)
GLITCH_PERIOD = NAME_PERIOD                      # glitches happen while the name/face are fully built
BURSTS = [(41, 46), (57, 60), (73, 78)]           # % of the cycle; build ends ~38%, burst-out starts 86%


def burst_kf(name, base, steps):
    """steps(1) keyframes: `base` outside bursts, cycling through `steps` inside each burst."""
    frames, k = [f"0%,100%{{{base}}}"], 0
    for a, b in BURSTS:
        n = max(2, (b - a))
        for j in range(n):
            frames.append(f"{a + j*(b-a)/n:.2f}%{{{steps[k % len(steps)]}}}")
            k += 1
        frames.append(f"{b}%{{{base}}}")
    return f"@keyframes {name}{{{''.join(frames)}}}"


def name_binary(x0, y0, src, height=80, cw=5.2, ch=6.2, max_w=610):
    """The name built from 0/1 digits that fire out of `src` (the hologram), fly in and lock
    into place, hold, then burst apart and rebuild. Returns (defs, body, (x, y, w, h)).

    The digits live once in <defs> with no fill, so every <use> can recolour them:
    a glowing main copy, magenta + cyan misregistered copies, and sliced bands that
    jump sideways during glitch bursts."""
    from PIL import Image, ImageDraw, ImageFont
    font = None
    for f in NAME_FONT:
        try:
            font = ImageFont.truetype(f, 220); break
        except OSError:
            continue
    if font is None:
        raise RuntimeError("no bold font found for the binary name")
    l, t, r, b = font.getbbox(NAME)
    im = Image.new("L", (r - l + 20, b - t + 20), 0)
    ImageDraw.Draw(im).text((10 - l, 10 - t), NAME, font=font, fill=255)
    im = im.crop(im.getbbox())
    rows = round(height / ch)
    cols = round(im.width / im.height * height / cw)
    if cols * cw > max_w:
        cols = int(max_w / cw)
        rows = round(im.height / im.width * cols * cw / ch)
    small = im.resize((cols, rows), Image.LANCZOS)
    w, h = cols * cw, rows * ch

    rnd = random.Random(21)
    sx, sy = src
    digits = []
    for y in range(rows):
        for x in range(cols):
            v = small.getpixel((x, y)) / 255
            if v < 0.28:
                continue
            px, py = x0 + x * cw, y0 + (y + 1) * ch
            dx = sx - px + rnd.uniform(-70, 70)          # start inside the hologram
            dy = sy - py + rnd.uniform(-90, 90)
            ang = rnd.uniform(0, 6.283)                   # burst direction
            dist = rnd.uniform(60, 260)
            ex, ey = dist * math.cos(ang), dist * math.sin(ang) * .6
            delay = (x / cols) * 1.1 + rnd.uniform(0, .35)  # builds left to right
            digits.append(f'<text x="{px:.1f}" y="{py:.1f}" class="fly" fill-opacity="{.7 + .3*v:.2f}" '
                          f'style="--dx:{dx:.0f}px;--dy:{dy:.0f}px;--ex:{ex:.0f}px;--ey:{ey:.0f}px;'
                          f'animation-delay:{delay:.2f}s">{rnd.choice("01")}</text>')
    main = f'<g class="m nlive" font-size="8.4" font-weight="700" fill="#eafff0">{"".join(digits)}</g>'

    # One pre-rendered image of the finished name, used (tinted) for every glitch copy.
    import base64
    S = 2
    mono = ImageFont.truetype("consolab.ttf", 8.4 * S)
    img = Image.new("RGBA", (round(w * S) + 4, round((h + 3) * S)), (234, 255, 240, 0))
    dr = ImageDraw.Draw(img)
    for m in re.finditer(r'x="([\d.]+)" y="([\d.]+)" class="fly" fill-opacity="([\d.]+)"[^>]*>([01])<', main):
        X, Y, a, c = float(m[1]), float(m[2]), float(m[3]), m[4]
        dr.text(((X - x0) * S, (Y - y0) * S), c, font=mono, fill=(234, 255, 240, round(255 * a)), anchor="ls")
    buf = io.BytesIO(); img.save(buf, "PNG", optimize=True)
    defs = (f'<image id="nimg" x="{x0}" y="{y0}" width="{img.width / S:.1f}" height="{img.height / S:.1f}" '
            f'href="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}"/>')

    # slice bands (horizontal strips of the name) that jump during glitches
    bands = []
    for i, (a, bb) in enumerate(((.05, .3), (.42, .58), (.7, .95))):
        bands.append(f'<clipPath id="nb{i}"><rect x="{x0-40}" y="{y0 + a*h:.0f}" width="{w+80}" height="{(bb-a)*h:.0f}"/></clipPath>')
    defs += "".join(bands)

    blocks = []
    for i in range(9):
        bx, by = x0 + rnd.uniform(0, w - 60), y0 + rnd.uniform(-10, h)
        bw, bh = rnd.uniform(24, 110), rnd.uniform(4, 16)
        blocks.append(f'<rect class="gb gb{i%3}" x="{bx:.0f}" y="{by:.0f}" width="{bw:.0f}" height="{bh:.0f}" '
                      f'fill="{SPIDER[i%3]}" />')

    body = f"""<g class="gname">
<use href="#nimg" class="chm" filter="url(#tintM)"/>
<use href="#nimg" class="chc" filter="url(#tintC)"/>
{main}
<use href="#nimg" class="nstill"/>
<g clip-path="url(#nb1)"><use href="#nimg" class="sl1" filter="url(#tintY)"/></g>
{"".join(blocks)}
</g>"""
    return defs, body, (x0, y0, w, h)


def name_css(box):
    x0, y0, w, h = box
    P = NAME_PERIOD
    ox, oy = x0 + w / 2, y0 + h / 2
    hide = "opacity:0;transform:none"
    kf = "\n".join([
        burst_kf("chm", hide, ["opacity:.85;transform:translate(-16px,3px)", "opacity:.85;transform:translate(10px,-2px)", "opacity:.85;transform:translate(-26px,0)"]),
        burst_kf("chc", hide, ["opacity:.85;transform:translate(15px,-3px)", "opacity:.85;transform:translate(-12px,2px)", "opacity:.85;transform:translate(24px,1px)"]),
        burst_kf("sl0", hide, ["opacity:1;transform:translateX(34px)", "opacity:1;transform:translateX(-18px)", "opacity:1;transform:translateX(52px)"]),
        burst_kf("sl1", hide, ["opacity:1;transform:translateX(-40px)", "opacity:1;transform:translateX(22px)", "opacity:1;transform:translateX(30px)"]),
        burst_kf("gb", hide, ["opacity:.85;transform:translateX(18px)", "opacity:.6;transform:translateX(-30px)", "opacity:0"]),
        burst_kf("gname", "transform:none", ["transform:skewX(-14deg) translateX(8px)", "transform:scale(1.05,.92)", "transform:skewX(9deg) translateX(-6px)"]),
        burst_kf("fjolt", "transform:none", ["transform:skewX(-10deg) translateX(10px)", "transform:scale(1.04,.94)", "transform:skewX(7deg) translateX(-8px)"]),
    ])
    return f"""
.fly{{animation:fly {P}s infinite backwards;transform-box:fill-box;transform-origin:center}}
@keyframes fly{{
0%{{transform:translate(var(--dx),var(--dy)) scale(.3);opacity:0;animation-timing-function:cubic-bezier(.12,.9,.22,1)}}
3%{{opacity:1}}
22%{{transform:none;opacity:1}}
86%{{transform:none;opacity:1;animation-timing-function:cubic-bezier(.7,0,.9,.4)}}
100%{{transform:translate(var(--ex),var(--ey)) scale(.3);opacity:0}}}}
.chm,.chc,.sl0,.sl1,.gb{{opacity:0;mix-blend-mode:screen}}
.nlive{{animation:nlive {P}s steps(1) infinite}}.nstill{{animation:nstill {P}s steps(1) infinite}}
@keyframes nlive{{0%,85.9%,100%{{opacity:1}}39%{{opacity:0}}86%{{opacity:1}}}}
@keyframes nstill{{0%,85.9%,100%{{opacity:0}}39%{{opacity:1}}86%{{opacity:0}}}}
.chm{{animation:chm {P}s steps(1) infinite}}.chc{{animation:chc {P}s steps(1) infinite}}
.sl0{{animation:sl0 {P}s steps(1) infinite}}.sl1{{animation:sl1 {P}s steps(1) infinite}}
.gb{{animation:gb {P}s steps(1) infinite}}
.gname{{transform-origin:{ox:.0f}px {oy:.0f}px;animation:gname {P}s steps(1) infinite}}
{kf}
"""


# -------------------------------------------------------------- HEADER ----
def header():
    W, H = 1200, 500
    cx, cy, R = 960, 250, 196                    # face hologram
    fx, fy = cx - 194, cy - 190                  # face grid origin (389 x 396)
    css = f"""
@keyframes blink{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}.blink{{animation:blink 1s steps(1) infinite}}
@keyframes fall{{from{{transform:translateY(0)}}to{{transform:translateY({H+240}px)}}}}.drop{{animation:fall 8s linear infinite}}
@keyframes spin{{to{{transform:rotate(360deg)}}}}
.r1{{transform-origin:{cx}px {cy}px;animation:spin 30s linear infinite}}
.r2{{transform-origin:{cx}px {cy}px;animation:spin 14s linear infinite reverse}}
.r3{{transform-origin:{cx}px {cy}px;animation:spin 8s linear infinite}}
@keyframes scan{{0%{{transform:translateY({-R-40}px)}}100%{{transform:translateY({R+40}px)}}}}.scan{{animation:scan 3.2s cubic-bezier(.5,0,.5,1) infinite alternate}}
@keyframes fa{{0%{{opacity:1}}50%{{opacity:0}}}}@keyframes fb{{0%{{opacity:0}}50%{{opacity:1}}}}
.fa{{animation:fa 1.5s steps(1) infinite}}.fb{{animation:fb 1.5s steps(1) infinite}}
@keyframes wv{{0%,100%{{opacity:.72}}12%{{opacity:1}}30%{{opacity:.72}}}}.wv{{animation:wv 3.5s linear infinite}}
@keyframes gl{{0%,88%,100%{{transform:none}}89%{{transform:translateX(14px)}}91%{{transform:translateX(-9px)}}93%{{transform:translateX(5px)}}95%{{transform:none}}}}.gl{{animation:gl 7s steps(1) infinite}}
@keyframes g1{{0%,86%,100%{{opacity:0;transform:none}}87%{{opacity:.9;transform:translate(-5px,-2px)}}90%{{opacity:.9;transform:translate(4px,1px)}}92%{{opacity:0}}}}
.g1{{animation:g1 5s steps(1) infinite}}.g2{{animation:g1 5s steps(1) infinite;animation-delay:-.15s}}
@keyframes dash{{to{{stroke-dashoffset:-400}}}}.dash{{animation:dash 6s linear infinite}}
@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.25}}}}.pulse{{animation:pulse 1.4s ease-in-out infinite}}
@keyframes ring{{0%{{transform:scale(1);opacity:.7}}100%{{transform:scale(1.35);opacity:0}}}}.ping{{transform-origin:{cx}px {cy}px;animation:ring 3s ease-out infinite}}
"""
    b = [f"""<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#05080a"/><stop offset=".6" stop-color="{BG}"/><stop offset="1" stop-color="#03140b"/></linearGradient>
<radialGradient id="halo" cx=".5" cy=".5" r=".5"><stop offset=".55" stop-color="{G}" stop-opacity=".16"/><stop offset="1" stop-color="{G}" stop-opacity="0"/></radialGradient>
<radialGradient id="vig" cx=".5" cy=".5" r=".5"><stop offset=".82" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".7"/></radialGradient>
<linearGradient id="scanG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{G}" stop-opacity="0"/><stop offset=".8" stop-color="{G}" stop-opacity=".18"/><stop offset="1" stop-color="#fff" stop-opacity=".7"/></linearGradient>
<linearGradient id="fadeR" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity=".9"/><stop offset=".55" stop-color="#fff" stop-opacity=".15"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<mask id="hexmask"><rect width="{W}" height="{H}" fill="url(#fadeR)"/></mask>
<pattern id="hex" width="28" height="48.5" patternUnits="userSpaceOnUse" patternTransform="scale(.9)"><path d="M14 0 L28 8.1 V24.2 L14 32.3 L0 24.2 V8.1 Z M14 32.3 V48.5" fill="none" stroke="{G}" stroke-opacity=".09"/></pattern>
<pattern id="lines" width="3" height="3" patternUnits="userSpaceOnUse"><rect width="3" height="1" fill="#000" opacity=".45"/></pattern>
<filter id="glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<filter id="tintY"><feFlood flood-color="#ffe600"/><feComposite in2="SourceAlpha" operator="in"/></filter>
<filter id="tintM"><feFlood flood-color="#ff2bd6"/><feComposite in2="SourceAlpha" operator="in"/></filter>
<filter id="tintW"><feFlood flood-color="#eafff0"/><feComposite in2="SourceAlpha" operator="in"/></filter>
<filter id="tintC"><feFlood flood-color="#00e5ff"/><feComposite in2="SourceAlpha" operator="in"/></filter>
<clipPath id="fb0"><rect x="{cx-R}" y="{cy-60}" width="{2*R}" height="34"/></clipPath>
<clipPath id="fb1"><rect x="{cx-R}" y="{cy+40}" width="{2*R}" height="22"/></clipPath>
<clipPath id="card"><path d="{chamfer(0, 0, W, H, 26)}"/></clipPath>
<clipPath id="holo"><circle cx="{cx}" cy="{cy}" r="{R}"/></clipPath>
</defs>
<g clip-path="url(#card)">
<rect width="{W}" height="{H}" fill="url(#bg)"/>
<rect width="{W}" height="{H}" fill="url(#hex)" mask="url(#hexmask)"/>
{rain(0, 0, W, H, n=38)}
<rect width="{W}" height="{H}" fill="url(#lines)"/>
</g>
<path d="{chamfer(1, 1, W-2, H-2, 26)}" fill="none" stroke="{G}" stroke-opacity=".35"/>
<path d="M1,90 V27 L27,1 H260" fill="none" stroke="{G}" stroke-width="3" filter="url(#glow)"/>
<path d="M{W-1},{H-90} V{H-27} L{W-27},{H-1} H{W-260}" fill="none" stroke="{G}" stroke-width="3" filter="url(#glow)"/>"""]

    # ---- hologram: rings + face
    face_defs, face_body = face_raster(fx, fy)
    ticks = "".join(f'<line x1="{cx}" y1="{cy-R-22}" x2="{cx}" y2="{cy-R-(30 if k % 5 else 38)}" transform="rotate({k*6} {cx} {cy})"/>' for k in range(60))
    b.append(f"""<circle cx="{cx}" cy="{cy}" r="{R+40}" fill="url(#halo)"/>
<circle class="ping" cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{G}" stroke-width="1.5"/>
<circle cx="{cx}" cy="{cy}" r="{R}" fill="#020604"/>
<g clip-path="url(#holo)">
<g class="fjolt"><use href="#fA" class="chm" filter="url(#tintM)"/><use href="#fA" class="chc" filter="url(#tintC)"/>
{face_body}</g>
<g clip-path="url(#fb0)"><use href="#fA" class="sl0" filter="url(#tintY)"/></g>
<rect class="scan" x="{cx-R}" y="{cy-30}" width="{2*R}" height="60" fill="url(#scanG)"/>
<circle cx="{cx}" cy="{cy}" r="{R}" fill="url(#vig)"/></g>
<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{G}" stroke-width="2" filter="url(#glow)"/>
<g class="r1" stroke="{G}" stroke-opacity=".55" stroke-width="1.4">{ticks}</g>
<g class="r2" fill="none" stroke="{G}" stroke-width="4" stroke-linecap="round">
<path d="M{cx},{cy-R-12} A{R+12},{R+12} 0 0,1 {cx+R+12},{cy}"/>
<path d="M{cx},{cy+R+12} A{R+12},{R+12} 0 0,1 {cx-R-12},{cy}" stroke-opacity=".5"/></g>
<g class="r3"><circle cx="{cx+R+44}" cy="{cy}" r="4" fill="#fff"/></g>
<circle cx="{cx}" cy="{cy}" r="{R+48}" fill="none" stroke="{G}" stroke-opacity=".3" stroke-dasharray="2 8"/>
<g class="m" font-size="12" fill="{G}">
<text x="{cx-R-62}" y="{cy-R-18}" text-anchor="end">ID::SAURABH-J14</text>
<path d="M{cx-R-58},{cy-R-22} H{cx-R-40} L{cx-R+30},{cy-R+44}" fill="none" stroke="{G}" stroke-opacity=".6"/>
<text x="{cx+R+30}" y="{cy+R+6}" fill-opacity=".6">SCAN<tspan class="blink">_</tspan></text>
</g>""")

    # ---- left text
    name_defs, name_svg, name_box = name_binary(62, 118, (cx, cy))
    b.append(f"""<g class="m" font-size="15">
<rect x="64" y="88" width="10" height="10" fill="{G}" class="pulse"/>
<text x="84" y="98" fill="{G}" letter-spacing="3">SYS.ONLINE <tspan fill="{MUTED}">// PROFILE.EXE // ANDROID_DEV</tspan></text>
</g>
{name_svg}
<text x="64" y="236" class="m" font-size="30" fill="{G}">&gt;</text>""")

    fs, cw = 30, 18.0
    n, T = len(ROLES), 4.5 * len(ROLES)
    cursor = []
    for i, role in enumerate(ROLES):
        L, a, span = len(role), i / n, 1 / n
        t_end, h_end, e_end = a + span * .40, a + span * .82, a + span * .95
        vals, kts = ["0"], ["0"]
        if i:
            vals.append("0"); kts.append(f"{a:.4f}")
        for c in range(1, L + 1):
            vals.append(f"{c*cw:.1f}"); kts.append(f"{a + (t_end-a)*c/L:.4f}")
        for c in range(L - 1, -1, -1):
            vals.append(f"{c*cw:.1f}"); kts.append(f"{h_end + (e_end-h_end)*(L-c)/L:.4f}")
        cursor += [(float(k), 96 + float(v)) for k, v in zip(kts, vals) if not (i and float(k) == 0)]
        b.append(f"""<clipPath id="r{i}"><rect x="94" y="206" height="44" width="0"><animate attributeName="width" calcMode="discrete" dur="{T}s" repeatCount="indefinite" values="{';'.join(vals)}" keyTimes="{';'.join(kts)}"/></rect></clipPath>
<text x="96" y="236" class="m" font-size="{fs}" fill="{G}" textLength="{L*cw:.1f}" lengthAdjust="spacingAndGlyphs" clip-path="url(#r{i})" filter="url(#glow)">{escape(role)}</text>""")
    cursor.sort(key=lambda p: p[0])
    b.append(f'<rect class="blink" x="96" y="213" width="14" height="28" fill="{G}" fill-opacity=".8">'
             f'<animate attributeName="x" calcMode="discrete" dur="{T}s" repeatCount="indefinite" '
             f'values="{";".join(f"{x+3:.1f}" for _, x in cursor)}" keyTimes="{";".join(f"{k:.4f}" for k, _ in cursor)}"/></rect>')
    b.append(f'<text x="64" y="286" class="s" font-size="21" fill="{MUTED}">{escape(TAGLINE)}</text>')

    # chips (chamfered)
    x = 64
    for label in ["KOTLIN", "JAVA", "ANDROID SDK", "GRADLE", "REST APIs"]:
        w = len(label) * 10 + 30
        b.append(f'<path d="{chamfer(x, 316, w, 34, 9)}" fill="{G}" fill-opacity=".08" stroke="{G}" stroke-opacity=".6"/>'
                 f'<text x="{x + w/2:.0f}" y="339" text-anchor="middle" class="m" font-size="15" fill="{G}" letter-spacing="1">{label}</text>')
        x += w + 12

    # data stream + readout
    b.append(f"""<line x1="64" y1="380" x2="700" y2="380" stroke="{G}" stroke-opacity=".25"/>
<line class="dash" x1="64" y1="380" x2="700" y2="380" stroke="{G}" stroke-width="2" stroke-dasharray="60 340" filter="url(#glow)"/>
<g class="m" font-size="14">
<text x="64" y="412" fill="{MUTED}">STATUS <tspan fill="{G}">&#9656; OPEN_TO_WORK</tspan>   PLATFORM <tspan fill="{G}">&#9656; ANDROID</tspan>   DOMAIN <tspan fill="{G}">&#9656; UTILITIES/GIS</tspan></text>
<circle cx="70" cy="436" r="4" fill="{G}" class="pulse"/>
<text x="84" y="441" fill="{MUTED}">uplink stable · github.com/Saurabh-J14</text>
</g>""")
    b.insert(1, f"<defs>{name_defs}{face_defs}</defs>")
    css += f"""
.frow{{animation:rowfly {NAME_PERIOD}s infinite backwards}}
@keyframes rowfly{{0%{{transform:translate(var(--dx),var(--dy));opacity:0;animation-timing-function:cubic-bezier(.12,.9,.22,1)}}4%{{opacity:1}}22%{{transform:none;opacity:1}}86%{{transform:none;opacity:1;animation-timing-function:cubic-bezier(.7,0,.9,.4)}}100%{{transform:translate(var(--ex),var(--ey));opacity:0}}}}
.fjolt{{transform-origin:{cx}px {cy}px;animation:fjolt {GLITCH_PERIOD}s steps(1) infinite}}
"""
    write("header.svg", svg(W, H, "\n".join(b), css + name_css(name_box)))


# ------------------------------------------------------- SECTION TITLES ----
SECTIONS = [("projects", "FEATURED_PROJECTS", "01"), ("stack", "TECH_STACK", "02"), ("activity", "CONTRIBUTION_ACTIVITY", "03")]


def sections():
    W, H = 1000, 56
    css = """@keyframes run{from{transform:translateX(-200px)}to{transform:translateX(1000px)}}.run{animation:run 3.5s linear infinite}
@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}.blink{animation:blink 1s steps(1) infinite}"""
    for file, title, idx in SECTIONS:
        tw = len(title) * 13.2 + 70
        body = f"""<defs><linearGradient id="beam" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{G}" stop-opacity="0"/><stop offset="1" stop-color="{G}"/></linearGradient>
<clipPath id="ln"><rect x="{tw+20}" y="26" width="{W-tw-100}" height="4"/></clipPath></defs>
<path d="M2,12 L12,2 H28 M2,12 V44" fill="none" stroke="{G}" stroke-width="2"/>
<text x="22" y="37" class="m" font-size="22" fill="{G}" letter-spacing="2">&#9698; {title}<tspan class="blink">_</tspan></text>
<rect x="{tw+20}" y="27.5" width="{W-tw-100}" height="1" fill="{G}" fill-opacity=".3"/>
<g clip-path="url(#ln)"><rect class="run" x="{tw+20}" y="26" width="200" height="4" fill="url(#beam)"/></g>
<text x="{W-4}" y="37" text-anchor="end" class="m" font-size="18" fill="{MUTED}">[{idx}]</text>"""
        write(f"h-{file}.svg", svg(W, H, body, css))


# ------------------------------------------------------------ PROJECTS ----
def cards():
    css = f"""@keyframes sh{{from{{transform:translateX(-160px)}}to{{transform:translateX(1200px)}}}}.sh{{animation:sh 4s ease-in-out infinite}}
@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}.pulse{{animation:pulse 1.6s ease-in-out infinite}}
@keyframes scan{{from{{transform:translateY(-40px)}}to{{transform:translateY(400px)}}}}.scan{{animation:scan 5s linear infinite}}"""
    for i, (file, status, title, lines, lang, lcol, stack, wide) in enumerate(PROJECTS):
        W = 1000 if wide else 500
        H = 70 + 30 * len(lines) + 82
        live = status.lower() == "in progress"
        sc = G if not live else "#e3b341"
        pw = len(status) * 8.6 + 36
        txt = "".join(f'<text x="28" y="{112 + 30*k}" class="s" font-size="20" fill="{MUTED}">{escape(t)}</text>'
                      for k, t in enumerate(lines))
        ly = 112 + 30 * len(lines) - 8
        body = f"""<defs><linearGradient id="shine" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".9"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<linearGradient id="sg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{G}" stop-opacity="0"/><stop offset="1" stop-color="{G}" stop-opacity=".08"/></linearGradient>
<pattern id="grid" width="20" height="20" patternUnits="userSpaceOnUse"><path d="M20 0H0V20" fill="none" stroke="{G}" stroke-opacity=".05"/></pattern>
<filter id="glow" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<clipPath id="c"><path d="{chamfer(0, 0, W, H, 18)}"/></clipPath></defs>
<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="#070b0d"/><rect width="{W}" height="{H}" fill="url(#grid)"/>
<rect class="scan" width="{W}" height="40" fill="url(#sg)"/>
<rect class="sh" y="0" width="160" height="2" fill="url(#shine)"/></g>
<path d="{chamfer(.5, .5, W-1, H-1, 18)}" fill="none" stroke="{G}" stroke-opacity=".35"/>
<path d="M.5,60 V18.5 L18.5,.5 H120" fill="none" stroke="{G}" stroke-width="2.5" filter="url(#glow)"/>
<path d="M{W-.5},{H-50} V{H-18.5} L{W-18.5},{H-.5} H{W-100}" fill="none" stroke="{G}" stroke-width="2.5" filter="url(#glow)"/>
<text x="28" y="34" class="m" font-size="13" fill="{G}" fill-opacity=".7" letter-spacing="2">PROJECT_{i+1:02d}</text>
<text x="28" y="70" class="s" font-size="30" font-weight="700" fill="{TXT}">{escape(title)}</text>
<path d="{chamfer(W-28-pw, 44, pw, 28, 8)}" fill="{sc}" fill-opacity=".1" stroke="{sc}" stroke-opacity=".7"/>
<circle class="pulse" cx="{W-28-pw+16:.0f}" cy="58" r="4.5" fill="{sc}"/>
<text x="{W-28-pw+28:.0f}" y="63" class="m" font-size="14" fill="{sc}" letter-spacing="1">{escape(status.upper())}</text>
{txt}
<line x1="28" y1="{ly}" x2="{W-28}" y2="{ly}" stroke="{G}" stroke-opacity=".2" stroke-dasharray="4 4"/>
<circle cx="36" cy="{ly+25}" r="7" fill="{lcol}"/><text x="52" y="{ly+31}" class="s" font-size="17" fill="{TXT}">{escape(lang)}</text>
<text x="{W-28}" y="{ly+31}" text-anchor="end" class="m" font-size="16" fill="{G}">{escape(stack)}</text>"""
        write(f"card-{file}.svg", svg(W, H, body, css))


# ----------------------------------------------------- TERMINAL "ABOUT" ----
BOOT = [
    ("cmd", "./boot --profile saurabh_jaiswal"),
    ("ok", "role", "Android Developer"),
    ("ok", "languages", "Kotlin · Java"),
    ("ok", "platform", "Android SDK · Gradle · REST APIs · Maps / GIS"),
    ("ok", "domain", "Power utilities: network survey, field data, load flow"),
    ("ok", "shipped", "KSEB UtilityNet · PhiTech · Network & Contingency apps"),
    ("ok", "side_quest", "VeilStrike, a stealth shooter (Unity · C#)"),
    ("live", "status", "OPEN_TO_WORK  ▸  Android roles & freelance"),
]


def about():
    W, P = 1000, 14.0                     # width, loop period (s)
    top, lh = 74, 32
    H = top + lh * (len(BOOT) + 1) + 26
    css = f"""@keyframes blink{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}.blink{{animation:blink 1s steps(1) infinite}}
@keyframes scan{{from{{transform:translateY(-60px)}}to{{transform:translateY({H+60}px)}}}}.scan{{animation:scan 4s linear infinite}}
@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.3}}}}.pulse{{animation:pulse 1.2s ease-in-out infinite}}"""
    b = [f"""<defs><linearGradient id="sg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{G}" stop-opacity="0"/><stop offset="1" stop-color="{G}" stop-opacity=".09"/></linearGradient>
<pattern id="lines" width="3" height="3" patternUnits="userSpaceOnUse"><rect width="3" height="1" fill="#000" opacity=".4"/></pattern>
<filter id="glow" x="-10%" y="-50%" width="120%" height="200%"><feGaussianBlur stdDeviation="2.5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<clipPath id="c"><path d="{chamfer(0, 0, W, H, 18)}"/></clipPath></defs>
<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="#040806"/>
<rect width="{W}" height="40" fill="{G}" fill-opacity=".07"/>
<rect class="scan" width="{W}" height="60" fill="url(#sg)"/><rect width="{W}" height="{H}" fill="url(#lines)"/></g>
<path d="{chamfer(.5, .5, W-1, H-1, 18)}" fill="none" stroke="{G}" stroke-opacity=".4"/>
<path d="M.5,60 V18.5 L18.5,.5 H140" fill="none" stroke="{G}" stroke-width="2.5" filter="url(#glow)"/>
<path d="M{W-.5},{H-50} V{H-18.5} L{W-18.5},{H-.5} H{W-120}" fill="none" stroke="{G}" stroke-width="2.5" filter="url(#glow)"/>
<line x1="0" y1="40" x2="{W}" y2="40" stroke="{G}" stroke-opacity=".25"/>
<g fill="none" stroke="{G}" stroke-width="1.5"><circle cx="34" cy="20" r="5"/><circle cx="52" cy="20" r="5" stroke-opacity=".6"/><circle cx="70" cy="20" r="5" stroke-opacity=".3"/></g>
<text x="{W/2}" y="25" text-anchor="middle" class="m" font-size="14" fill="{MUTED}">saurabh@android: ~/profile — bash</text>
<circle class="pulse" cx="{W-90}" cy="20" r="4" fill="{G}"/><text x="{W-28}" y="25" text-anchor="end" class="m" font-size="12" fill="{G}">LIVE</text>"""]

    cw = 10.2                             # mono advance at font-size 17
    t, steps = 0.4, []
    for i, line in enumerate(BOOT):
        y = top + i * lh
        tag = line[0]
        if tag == "cmd":
            txt = f'<tspan fill="{G}">$ </tspan><tspan fill="{TXT}">{escape(line[1])}</tspan>'
            n = len(line[1]) + 2
            dur = n * 0.045
        else:
            tag, key, val = line
            badge = "LIVE" if tag == "live" else " OK "
            dots = "." * (14 - len(key))
            txt = (f'<tspan fill="{MUTED}">[</tspan><tspan fill="{G}" font-weight="700">{badge}</tspan><tspan fill="{MUTED}">] </tspan>'
                   f'<tspan fill="{G}">{key}</tspan><tspan fill="{MUTED}" fill-opacity=".5"> {dots} </tspan>'
                   f'<tspan fill="{TXT if tag != "live" else G}">{escape(val)}</tspan>')
            n = 7 + len(key) + len(dots) + 2 + len(val)
            dur = 0.35
        k0, k1 = t / P, (t + dur) / P
        w = n * cw + 20
        b.append(f'<clipPath id="l{i}"><rect x="28" y="{y-22}" height="30" width="0">'
                 f'<animate attributeName="width" dur="{P}s" repeatCount="indefinite" '
                 f'values="0;0;{w:.0f};{w:.0f};0" keyTimes="0;{k0:.4f};{k1:.4f};.94;1"/></rect></clipPath>'
                 f'<text x="32" y="{y}" class="m" font-size="17" clip-path="url(#l{i})"{" filter=\"url(#glow)\"" if tag == "live" else ""}>{txt}</text>')
        steps.append((k1, 32 + n * cw, y))
        t += dur + 0.55
    # prompt + cursor that follows the typing
    y = top + len(BOOT) * lh
    kp = (t) / P
    b.append(f'<text x="32" y="{y}" class="m" font-size="17" fill="{G}" opacity="0">$<animate attributeName="opacity" dur="{P}s" repeatCount="indefinite" values="0;0;1;1;0" keyTimes="0;{kp:.4f};{kp+.001:.4f};.94;1" calcMode="discrete"/></text>')
    xs = [f"{32:.0f}"] + [f"{x+6:.0f}" for _, x, _ in steps] + ["52"]
    ys = [f"{top-17}"] + [f"{yy-17}" for _, _, yy in steps] + [f"{y-17}"]
    kts = ["0"] + [f"{k:.4f}" for k, _, _ in steps] + [f"{kp:.4f}"]
    b.append(f'<rect class="blink" width="10" height="20" fill="{G}">'
             f'<animate attributeName="x" calcMode="discrete" dur="{P}s" repeatCount="indefinite" values="{";".join(xs)}" keyTimes="{";".join(kts)}"/>'
             f'<animate attributeName="y" calcMode="discrete" dur="{P}s" repeatCount="indefinite" values="{";".join(ys)}" keyTimes="{";".join(kts)}"/></rect>')
    write("about.svg", svg(W, H, "\n".join(b), css))


if __name__ == "__main__":
    header(); about(); sections(); cards()
