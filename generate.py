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
import random
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).parent
OUT = ROOT / "assets"
OUT.mkdir(exist_ok=True)

# ----------------------------------------------------------------- DATA ----
NAME = "Saurabh Jaiswal"
ROLES = ["Android Developer", "Java & Kotlin Engineer", "GIS & Utility Apps"]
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

    box = (70, 0, 430, 400)  # crop matches the cols*cw : rows*ch aspect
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


def face_svg(x0, y0, cols=60, rows=50, cw=6.0, ch=8.0):
    """Binary portrait as grouped <text>/<tspan>; each run of equal level is one tspan."""
    op = {1: .28, 2: .52, 3: .74, 4: .92, 5: 1}
    try:
        grid = face_grid(cols, rows)
    except Exception as e:  # no Pillow / offline: keep a placeholder so the build still works
        print("face skipped:", e)
        return ""
    out = [f'<g class="m face" font-size="9" fill="{G}">']
    for y, row in enumerate(grid):
        spans, x = [], 0
        while x < cols:
            lvl = row[x][1]
            j = x
            while j < cols and row[j][1] == lvl:
                j += 1
            if lvl:
                txt = "".join(c for c, _ in row[x:j])
                fill = f' fill="{TXT}"' if lvl == 5 else ""
                spans.append(f'<tspan x="{x0 + x*cw:.0f}" fill-opacity="{op[lvl]}"{fill} '
                             f'textLength="{(j-x)*cw-1.6:.1f}" lengthAdjust="spacing">{txt}</tspan>')
            x = j
        if spans:
            out.append(f'<text y="{y0 + (y+1)*ch:.0f}">{"".join(spans)}</text>')
    out.append("</g>")
    return "\n".join(out)


def rain(x0, y0, w, h, n=16, seed=3):
    """Falling binary columns (CSS translate loop)."""
    rnd = random.Random(seed)
    cols = []
    for i in range(n):
        x = x0 + (i + rnd.random() * .6) * w / n
        L = rnd.randint(8, 16)
        txt = "".join(f'<tspan x="{x:.0f}" dy="14">{rnd.choice("01")}</tspan>' for _ in range(L))
        dur, delay = rnd.uniform(5, 11), -rnd.uniform(0, 10)
        cols.append(f'<text class="m drop" y="{y0 - L*14}" font-size="12" fill="{G}" '
                    f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">{txt}</text>')
    return f'<g opacity=".22">{"".join(cols)}</g>'


# -------------------------------------------------------------- HEADER ----
def header():
    W, H = 1200, 440
    fx, fy, fw, fh = 790, 20, 360, 400          # face box
    css = f"""
@keyframes blink{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}.blink{{animation:blink 1s steps(1) infinite}}
@keyframes fall{{from{{transform:translateY(0)}}to{{transform:translateY({H+240}px)}}}}.drop{{animation:fall 8s linear infinite}}
@keyframes scan{{from{{transform:translateY(-60px)}}to{{transform:translateY({fh+60}px)}}}}.scan{{animation:scan 5s linear infinite}}
@keyframes flick{{0%,93%,100%{{opacity:1}}94%{{opacity:.55}}96%{{opacity:1}}97%{{opacity:.7}}}}.face{{animation:flick 6s infinite}}
@keyframes up{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:none}}}}.in{{animation:up .8s ease-out both}}
"""
    b = [f"""<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{BG}"/><stop offset="1" stop-color="{BG2}"/></linearGradient>
<linearGradient id="scanG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{G}" stop-opacity="0"/><stop offset=".85" stop-color="{G}" stop-opacity=".16"/><stop offset="1" stop-color="{G}" stop-opacity=".5"/></linearGradient>
<pattern id="lines" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#000" opacity=".35"/></pattern>
<clipPath id="card"><rect width="{W}" height="{H}" rx="14"/></clipPath>
<clipPath id="fbox"><rect x="{fx}" y="{fy}" width="{fw}" height="{fh}"/></clipPath>
</defs>
<g clip-path="url(#card)">
<rect width="{W}" height="{H}" fill="url(#bg)"/>
{rain(0, 0, W, H, n=34)}
<rect x="0" y="{H-3}" width="{W}" height="3" fill="{G}"/>
</g>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="none" stroke="{BORDER}"/>"""]

    # face panel
    corner = lambda x, y, dx, dy: f'<path d="M{x},{y+dy*22} V{y} H{x+dx*22}" fill="none" stroke="{G}" stroke-width="2"/>'
    b.append(f'<rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" fill="{BG}" opacity=".85"/>')
    b.append(f'<g clip-path="url(#fbox)">{face_svg(fx, fy)}'
             f'<rect class="scan" x="{fx}" y="{fy}" width="{fw}" height="60" fill="url(#scanG)"/>'
             f'<rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" fill="url(#lines)"/></g>')
    b.append(corner(fx-6, fy-6, 1, 1) + corner(fx+fw+6, fy-6, -1, 1)
             + corner(fx-6, fy+fh+6, 1, -1) + corner(fx+fw+6, fy+fh+6, -1, -1))

    # text block
    b.append(f"""<g class="in">
<text x="64" y="96" class="m" font-size="19" fill="{G}">saurabh@android:~$ <tspan fill="{TXT}">whoami</tspan></text>
<text x="60" y="178" class="s" font-size="74" font-weight="800" fill="{TXT}" letter-spacing="-1">{escape(NAME)}</text>
<text x="64" y="236" class="m" font-size="30" fill="{G}">&gt;</text>
</g>""")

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
<text x="96" y="236" class="m" font-size="{fs}" fill="{G}" textLength="{L*cw:.1f}" lengthAdjust="spacingAndGlyphs" clip-path="url(#r{i})">{escape(role)}</text>""")
    cursor.sort(key=lambda p: p[0])
    b.append(f'<rect class="blink" x="96" y="213" width="3" height="30" fill="{TXT}">'
             f'<animate attributeName="x" calcMode="discrete" dur="{T}s" repeatCount="indefinite" '
             f'values="{";".join(f"{x+3:.1f}" for _, x in cursor)}" keyTimes="{";".join(f"{k:.4f}" for k, _ in cursor)}"/></rect>')
    b.append(f'<text x="64" y="290" class="s" font-size="22" fill="{MUTED}">{escape(TAGLINE)}</text>')

    # status chips
    x = 64
    for label in ["Kotlin", "Java", "Android SDK", "Gradle", "REST APIs"]:
        w = len(label) * 9.6 + 28
        b.append(f'<rect x="{x}" y="326" width="{w:.0f}" height="34" rx="17" fill="{G}" fill-opacity=".08" stroke="{G}" stroke-opacity=".45"/>'
                 f'<text x="{x + w/2:.0f}" y="349" text-anchor="middle" class="m" font-size="16" fill="{G}">{label}</text>')
        x += w + 12
    b.append(f'<circle cx="70" cy="396" r="5" fill="{G}"><animate attributeName="opacity" values="1;.3;1" dur="1.6s" repeatCount="indefinite"/></circle>'
             f'<text x="84" y="402" class="m" font-size="16" fill="{MUTED}">open to Android roles &amp; freelance work</text>')
    write("header.svg", svg(W, H, "\n".join(b), css))


# ------------------------------------------------------------ PROJECTS ----
def cards():
    css = """@keyframes sh{from{transform:translateX(-160px)}to{transform:translateX(1200px)}}.sh{animation:sh 4s ease-in-out infinite}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.35}}.pulse{animation:pulse 1.6s ease-in-out infinite}"""
    for file, status, title, lines, lang, lcol, stack, wide in PROJECTS:
        W = 1000 if wide else 500
        H = 70 + 30 * len(lines) + 82
        live = status.lower() == "in progress"
        sc = G if not live else "#e3b341"
        pw = len(status) * 8.2 + 34
        txt = "".join(f'<text x="28" y="{112 + 30*i}" class="s" font-size="20" fill="{MUTED}">{escape(t)}</text>'
                      for i, t in enumerate(lines))
        ly = 112 + 30 * len(lines) - 8
        body = f"""<defs><linearGradient id="shine" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".8"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<clipPath id="c"><rect width="{W}" height="{H}" rx="12"/></clipPath></defs>
<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="{BG}"/>
<rect width="{W}" height="3" fill="{G}"/><rect class="sh" width="160" height="3" fill="url(#shine)"/></g>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="12" fill="none" stroke="{BORDER}"/>
<text x="28" y="66" class="s" font-size="30" font-weight="700" fill="{TXT}">{escape(title)}</text>
<rect x="{W-28-pw:.0f}" y="40" width="{pw:.0f}" height="28" rx="14" fill="{sc}" fill-opacity=".1" stroke="{sc}" stroke-opacity=".6"/>
<circle {'class="pulse" ' if live else ''}cx="{W-28-pw+16:.0f}" cy="54" r="4.5" fill="{sc}"/>
<text x="{W-28-pw+27:.0f}" y="60" class="s" font-size="15" font-weight="600" fill="{sc}">{escape(status)}</text>
{txt}
<line x1="28" y1="{ly}" x2="{W-28}" y2="{ly}" stroke="{BORDER}"/>
<circle cx="36" cy="{ly+25}" r="7" fill="{lcol}"/><text x="52" y="{ly+31}" class="s" font-size="17" fill="{TXT}">{escape(lang)}</text>
<text x="{W-28}" y="{ly+31}" text-anchor="end" class="m" font-size="16" fill="{G}">{escape(stack)}</text>"""
        write(f"card-{file}.svg", svg(W, H, body, css))


if __name__ == "__main__":
    header(); cards()
