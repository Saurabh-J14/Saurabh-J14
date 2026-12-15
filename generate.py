"""
Builds the animated SVGs for the GitHub profile README.
Edit the DATA section, then run (from this folder):  python generate.py
Plain SVG + CSS/SMIL animation, no JS, so GitHub renders it.
"""
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).parent / "assets"
OUT.mkdir(exist_ok=True)

# ----------------------------------------------------------------- DATA ----
NAME = "Saurabh Jaiswal"
MONOGRAM = "SJ"
ROLES = ["Android Developer", "Full-Stack Web Developer", "Unity Game Developer"]
TAGLINE = "Android · Web · Unity  —  currently building VeilStrike"

# file, status, title, line 1, line 2 (keep lines under ~44 chars), language, colour, stack
PROJECTS = [
    ("veilstrike", "In progress", "VeilStrike",
     "Tactical stealth shooter built in Unity.",
     "Takedowns, light & shadow, night vision.",
     "C#", "#178600", "Unity · Guard AI"),
    ("dubitaxi", "Shipped", "DubiTaxi",
     "Taxi booking app for Android with",
     "live maps and ride tracking.",
     "Kotlin", "#A97BFF", "Android · Maps SDK"),
    ("portfolio", "Shipped", "Portfolio",
     "Personal portfolio site: React front end",
     "with a Sanity headless CMS.",
     "JavaScript", "#f1e05a", "React · Sanity"),
    ("power", "Shipped", "Power Utility Suite",
     "Field apps for power distribution teams:",
     "consumer and network data, contingency.",
     "Java", "#b07219", "Android · REST"),
]

# --------------------------------------------------------------- THEME ----
BG1, BG2, BORDER = "#0d1117", "#111a2b", "#30363d"
CYAN, PURPLE, TXT, MUTED = "#22d3ee", "#a78bfa", "#e6edf3", "#8b949e"
MONO = "font-family:Consolas,'JetBrains Mono','SF Mono','Courier New',monospace"
SANS = "font-family:'Segoe UI',-apple-system,Ubuntu,'Helvetica Neue',Arial,sans-serif"


def svg(w, h, body, style=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">\n'
            f'<style>.m{{{MONO}}}.s{{{SANS}}}{style}</style>\n{body}\n</svg>\n')


def write(name, content):
    (OUT / name).write_text(content, encoding="utf-8")
    print("wrote", OUT / name)


# -------------------------------------------------------------- HEADER ----
def header():
    W, H = 1200, 340
    cx, cy = 1000, 170
    css = f"""
@keyframes spin{{to{{transform:rotate(360deg)}}}}
.o1{{transform-origin:{cx}px {cy}px;animation:spin 16s linear infinite}}
.o2{{transform-origin:{cx}px {cy}px;animation:spin 24s linear infinite reverse}}
.o3{{transform-origin:{cx}px {cy}px;animation:spin 9s linear infinite}}
@keyframes blink{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}.blink{{animation:blink 1s steps(1) infinite}}
@keyframes breathe{{0%,100%{{opacity:.35}}50%{{opacity:.9}}}}.breathe{{animation:breathe 4s ease-in-out infinite}}
"""
    b = [f"""<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{BG1}"/><stop offset="1" stop-color="{BG2}"/></linearGradient>
<linearGradient id="acc" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CYAN}"/><stop offset="1" stop-color="{PURPLE}"/></linearGradient>
<radialGradient id="halo" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="{CYAN}" stop-opacity=".18"/><stop offset="1" stop-color="{CYAN}" stop-opacity="0"/></radialGradient>
<linearGradient id="fadeL" x1="0" y1="0" x2="1" y2="0"><stop offset=".45" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff" stop-opacity="1"/></linearGradient>
<mask id="gridmask"><rect width="{W}" height="{H}" fill="url(#fadeL)"/></mask>
<pattern id="grid" width="28" height="28" patternUnits="userSpaceOnUse"><path d="M28 0H0V28" fill="none" stroke="{BORDER}" stroke-width="1"/></pattern>
<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<clipPath id="card"><rect width="{W}" height="{H}" rx="16"/></clipPath>
</defs>
<g clip-path="url(#card)">
<rect width="{W}" height="{H}" fill="url(#bg)"/>
<rect width="{W}" height="{H}" fill="url(#grid)" mask="url(#gridmask)" opacity=".6"/>
<circle cx="{cx}" cy="{cy}" r="190" fill="url(#halo)"/>
<rect x="0" y="{H-4}" width="{W}" height="4" fill="url(#acc)"/>
</g>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="16" fill="none" stroke="{BORDER}"/>"""]

    # text block
    b.append(f"""<text x="64" y="92" class="m" font-size="19" fill="{CYAN}" letter-spacing="4">HELLO, WORLD — I'M</text>
<text x="60" y="172" class="s" font-size="78" font-weight="800" fill="{TXT}" letter-spacing="-1">{escape(NAME)}</text>
<text x="64" y="230" class="m" font-size="30" fill="{PURPLE}">&gt;</text>""")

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
        b.append(f"""<clipPath id="r{i}"><rect x="94" y="200" height="44" width="0"><animate attributeName="width" calcMode="discrete" dur="{T}s" repeatCount="indefinite" values="{';'.join(vals)}" keyTimes="{';'.join(kts)}"/></rect></clipPath>
<text x="96" y="230" class="m" font-size="{fs}" fill="{CYAN}" textLength="{L*cw:.1f}" lengthAdjust="spacingAndGlyphs" clip-path="url(#r{i})">{escape(role)}</text>""")
    cursor.sort(key=lambda p: p[0])
    b.append(f'<rect class="blink" x="96" y="207" width="3" height="30" fill="{TXT}">'
             f'<animate attributeName="x" calcMode="discrete" dur="{T}s" repeatCount="indefinite" '
             f'values="{";".join(f"{x+3:.1f}" for _, x in cursor)}" keyTimes="{";".join(f"{k:.4f}" for k, _ in cursor)}"/></rect>')
    b.append(f'<text x="64" y="282" class="s" font-size="22" fill="{MUTED}">{escape(TAGLINE)}</text>')

    # orbit emblem
    ticks = "".join(f'<line x1="{cx}" y1="{cy-132}" x2="{cx}" y2="{cy-(126 if k % 3 else 120)}" transform="rotate({k*10} {cx} {cy})"/>' for k in range(36))
    b.append(f"""<g fill="none" stroke-width="1.2">
<circle cx="{cx}" cy="{cy}" r="132" stroke="{BORDER}"/>
<g stroke="{MUTED}" opacity=".5">{ticks}</g>
<circle cx="{cx}" cy="{cy}" r="100" stroke="{BORDER}" stroke-dasharray="3 7"/>
<circle cx="{cx}" cy="{cy}" r="70" stroke="{BORDER}"/></g>
<g class="o1"><path d="M{cx},{cy-132} A132,132 0 0,1 {cx+132},{cy}" fill="none" stroke="url(#acc)" stroke-width="2.5" stroke-linecap="round"/>
<circle cx="{cx+132}" cy="{cy}" r="5" fill="{CYAN}" filter="url(#glow)"/></g>
<g class="o2"><circle cx="{cx}" cy="{cy+100}" r="4.5" fill="{PURPLE}" filter="url(#glow)"/></g>
<g class="o3"><circle cx="{cx-70}" cy="{cy}" r="3.5" fill="{TXT}"/></g>
<circle cx="{cx}" cy="{cy}" r="48" fill="{BG1}" stroke="url(#acc)" stroke-width="2"/>
<circle class="breathe" cx="{cx}" cy="{cy}" r="48" fill="none" stroke="{CYAN}" stroke-width="6" opacity=".4" filter="url(#glow)"/>
<text x="{cx}" y="{cy+13}" text-anchor="middle" class="s" font-size="36" font-weight="800" fill="{TXT}">{escape(MONOGRAM)}</text>""")
    write("header.svg", svg(W, H, "\n".join(b), css))


# ------------------------------------------------------------ PROJECTS ----
def cards():
    W, H = 500, 220
    css = f"""@keyframes sh{{from{{transform:translateX(-160px)}}to{{transform:translateX({W+160}px)}}}}.sh{{animation:sh 4s ease-in-out infinite}}
@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}.pulse{{animation:pulse 1.6s ease-in-out infinite}}"""
    for file, status, title, l1, l2, lang, lcol, stack in PROJECTS:
        live = status.lower() == "in progress"
        sc = PURPLE if live else "#3fb950"
        pw = len(status) * 8.2 + 34
        body = f"""<defs><linearGradient id="acc" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CYAN}"/><stop offset="1" stop-color="{PURPLE}"/></linearGradient>
<linearGradient id="shine" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".8"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<clipPath id="c"><rect width="{W}" height="{H}" rx="12"/></clipPath></defs>
<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="{BG1}"/>
<rect width="{W}" height="4" fill="url(#acc)"/><rect class="sh" width="160" height="4" fill="url(#shine)"/></g>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="12" fill="none" stroke="{BORDER}"/>
<text x="28" y="66" class="s" font-size="30" font-weight="700" fill="{TXT}">{escape(title)}</text>
<rect x="{W-28-pw:.0f}" y="40" width="{pw:.0f}" height="28" rx="14" fill="{sc}" fill-opacity=".12" stroke="{sc}" stroke-opacity=".6"/>
<circle {'class="pulse" ' if live else ''}cx="{W-28-pw+16:.0f}" cy="54" r="4.5" fill="{sc}"/>
<text x="{W-28-pw+27:.0f}" y="60" class="s" font-size="15" font-weight="600" fill="{sc}">{escape(status)}</text>
<text x="28" y="112" class="s" font-size="20" fill="{MUTED}">{escape(l1)}</text>
<text x="28" y="140" class="s" font-size="20" fill="{MUTED}">{escape(l2)}</text>
<line x1="28" y1="166" x2="{W-28}" y2="166" stroke="{BORDER}"/>
<circle cx="36" cy="191" r="7" fill="{lcol}"/><text x="52" y="197" class="s" font-size="17" fill="{TXT}">{escape(lang)}</text>
<text x="{W-28}" y="197" text-anchor="end" class="s" font-size="17" fill="{MUTED}">{escape(stack)}</text>"""
        write(f"card-{file}.svg", svg(W, H, body, css))


if __name__ == "__main__":
    header(); cards()
