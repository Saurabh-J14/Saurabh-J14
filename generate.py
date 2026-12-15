"""
Builds the animated SVGs for the GitHub profile README.
Edit the DATA section, then run:  python generate.py
Everything is plain SVG + CSS/SMIL animation (no JS), which GitHub renders.
"""
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).parent / "assets"
OUT.mkdir(exist_ok=True)

# ----------------------------------------------------------------- DATA ----
USER = "Saurabh-J14"
NAME = "SAURABH JAISWAL"
MONOGRAM = "SJ"
ROLES = ["ANDROID ENGINEER", "FULL-STACK WEB DEV", "UNITY GAME DEVELOPER"]
MOTTO = "EAT  //  SLEEP  //  CODE  //  REPEAT  //  "

BOOT = [  # (kind, text)  kind: cmd | ok | run
    ("cmd", "./boot --operator saurabh"),
    ("ok",  "core modules ........ eat.so  sleep.so  code.so  repeat.so"),
    ("ok",  "mount /android ...... Kotlin · Java · Maps SDK"),
    ("ok",  "mount /web .......... React · TypeScript · Sanity CMS"),
    ("ok",  "mount /gamedev ...... Unity · C# · Game AI"),
    ("run", "active mission ...... VeilStrike // tactical stealth shooter"),
    ("ok",  "status .............. open to collaborate · hireable=true"),
    ("cmd", ""),
]

MODULES = [  # (title, color, [labels])  max 4 labels each
    ("ANDROID",  "#3ddc84", ["Kotlin", "Java", "Android", "Maps SDK"]),
    ("WEB",      "#00f0ff", ["React", "JS", "TypeScript", "Sanity"]),
    ("GAME DEV", "#ff2bd6", ["Unity", "C#", "Game AI"]),
    ("TOOLING",  "#ffd166", ["Git", "Postman", "REST"]),
]

MISSIONS = [  # file, code, status, title, two description lines, lang, lang color, stack
    ("veilstrike", "MISSION 01", "IN PROGRESS", "VeilStrike",
     "Tactical stealth shooter. Silent takedowns,",
     "light & shadow stealth, night vision, guard AI.",
     "C#", "#178600", "Unity · URP · FSM AI"),
    ("dubitaxi", "MISSION 02", "DEPLOYED", "DubiTaxi",
     "Ride-hailing app for Android with live",
     "maps, booking flow and driver tracking.",
     "Kotlin", "#A97BFF", "Android · Maps SDK"),
    ("portfolio", "MISSION 03", "DEPLOYED", "Portfolio",
     "Personal portfolio with a headless CMS:",
     "React front end fed by a Sanity backend.",
     "JavaScript", "#f1e05a", "React · Sanity · TS"),
    ("power", "MISSION 04", "DEPLOYED", "Power Utility Suite",
     "Field apps for power distribution teams:",
     "consumer details, network data, contingency.",
     "Java", "#b07219", "Android · REST"),
]

# --------------------------------------------------------------- THEME ----
BG, PANEL = "#05070d", "#0a0f1c"
CYAN, MAG, TXT, DIM = "#00f0ff", "#ff2bd6", "#c9d1d9", "#5b6b84"
MONO = "font-family:Consolas,'JetBrains Mono','Fira Code','Courier New',monospace"
SANS = "font-family:'Segoe UI',Ubuntu,'Helvetica Neue',Arial,sans-serif"

GLOW = """<filter id="glow" x="-30%" y="-30%" width="160%" height="160%">
  <feGaussianBlur stdDeviation="4" result="b"/>
  <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>"""


def svg(w, h, body, style=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}">\n<style>.m{{{MONO}}}.s{{{SANS}}}{style}</style>\n'
            f'{body}\n</svg>\n')


def brackets(x, y, w, h, c, s=18, sw=2):
    p = [f"M{x},{y+s}V{y}H{x+s}", f"M{x+w-s},{y}H{x+w}V{y+s}",
         f"M{x+w},{y+h-s}V{y+h}H{x+w-s}", f"M{x+s},{y+h}H{x}V{y+h-s}"]
    return "".join(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{sw}"/>' for d in p)


def write(name, content):
    (OUT / name).write_text(content, encoding="utf-8")
    print("wrote", OUT / name)


# -------------------------------------------------------------- HEADER ----
def header():
    W, H, HZ = 1200, 420, 290
    cx, cy = 985, 165
    css = f"""
@keyframes blink{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}.blink{{animation:blink 1s steps(1) infinite}}
@keyframes spin{{to{{transform:rotate(360deg)}}}}
.spin{{transform-origin:{cx}px {cy}px;animation:spin 18s linear infinite}}
.spinr{{transform-origin:{cx}px {cy}px;animation:spin 10s linear infinite reverse}}
.spinf{{transform-origin:{cx}px {cy}px;animation:spin 4s linear infinite}}
@keyframes grid{{to{{transform:translateY(22px)}}}}.grid{{animation:grid .9s linear infinite}}
@keyframes scan{{from{{transform:translateY(-80px)}}to{{transform:translateY({H}px)}}}}.scan{{animation:scan 6s linear infinite}}
@keyframes ga{{0%,90%,100%{{opacity:0;transform:none}}91%{{opacity:.9;transform:translate(-7px,2px)}}93%{{opacity:.9;transform:translate(6px,-2px)}}95%{{opacity:.9;transform:translate(-3px,1px)}}96%{{opacity:0}}}}
@keyframes gb{{0%,90%,100%{{opacity:0;transform:none}}91%{{opacity:.9;transform:translate(7px,-1px)}}93%{{opacity:.9;transform:translate(-6px,2px)}}95%{{opacity:.9;transform:translate(4px,0)}}96%{{opacity:0}}}}
.ga{{animation:ga 5s infinite}}.gb{{animation:gb 5s infinite}}
@keyframes flick{{0%,95%,100%{{opacity:1}}96%{{opacity:.55}}97%{{opacity:1}}98%{{opacity:.7}}}}.flick{{animation:flick 5s infinite}}
@keyframes eq{{0%,100%{{transform:scaleY(.25)}}50%{{transform:scaleY(1)}}}}
.eq rect{{transform-box:fill-box;transform-origin:bottom;animation:eq 1.1s ease-in-out infinite}}
@keyframes pulse{{0%,100%{{opacity:.25}}50%{{opacity:1}}}}.pulse{{animation:pulse 2.4s ease-in-out infinite}}
"""
    b = []
    b.append(f"""<defs>{GLOW}
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BG}"/><stop offset=".7" stop-color="#0d0a24"/><stop offset="1" stop-color="#1a0630"/></linearGradient>
<linearGradient id="nameg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CYAN}"/><stop offset=".55" stop-color="#9d7bff"/><stop offset="1" stop-color="{MAG}"/></linearGradient>
<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff" stop-opacity="1"/></linearGradient>
<linearGradient id="scang" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{CYAN}" stop-opacity="0"/><stop offset="1" stop-color="{CYAN}" stop-opacity=".12"/></linearGradient>
<mask id="floor"><rect x="0" y="{HZ}" width="{W}" height="{H-HZ}" fill="url(#fade)"/></mask>
<clipPath id="floorclip"><rect x="0" y="{HZ}" width="{W}" height="{H-HZ}"/></clipPath>
<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="{DIM}" opacity=".35"/></pattern>
</defs>
<rect width="{W}" height="{H}" rx="14" fill="url(#sky)"/>
<rect width="{W}" height="{HZ}" fill="url(#dots)"/>""")

    # perspective floor
    g = []
    for i in range(-30, 31):
        g.append(f'<line x1="{600+i*14}" y1="{HZ}" x2="{600+i*110}" y2="{H}"/>')
    hl = "".join(f'<line x1="0" y1="{HZ+k*22-22}" x2="{W}" y2="{HZ+k*22-22}"/>' for k in range(9))
    b.append(f'<g mask="url(#floor)" clip-path="url(#floorclip)" stroke="{MAG}" stroke-width="1.3" opacity=".75">'
             f'{"".join(g)}<g class="grid">{hl}</g></g>')
    b.append(f'<line x1="0" y1="{HZ}" x2="{W}" y2="{HZ}" stroke="{CYAN}" stroke-width="2" filter="url(#glow)" opacity=".9"/>')

    # top HUD bar
    b.append(f"""<g class="m" font-size="14" fill="{DIM}" letter-spacing="2">
<text x="40" y="38"><tspan fill="{CYAN}">&#9698;</tspan> SYS://OPERATOR_PROFILE</text>
<text x="600" y="38" text-anchor="middle">NODE {escape(USER.upper())} · BUILD 2026.12</text>
<text x="1160" y="38" text-anchor="end"><tspan class="blink" fill="#3ddc84">&#9679;</tspan> UPLINK ONLINE</text></g>
<line x1="40" y1="52" x2="1160" y2="52" stroke="{DIM}" stroke-opacity=".4" stroke-dasharray="2 6"/>""")

    # name with glitch layers
    nm = escape(NAME)
    name_attr = f'x="60" y="168" font-size="74" font-weight="900" letter-spacing="4"'
    b.append(f"""<g class="flick">
<text {name_attr} fill="{MAG}" class="s ga">{nm}</text>
<text {name_attr} fill="{CYAN}" class="s gb">{nm}</text>
<text {name_attr} class="s" fill="url(#nameg)" filter="url(#glow)">{nm}</text></g>
<text x="64" y="98" class="m" font-size="15" fill="{DIM}" letter-spacing="3">// IDENTITY CONFIRMED · ACCESS LEVEL: DEVELOPER</text>""")

    # rotating typed roles
    fs, cw = 28, 28 * 0.6
    n, T = len(ROLES), 4.0 * len(ROLES)
    b.append(f'<text x="64" y="224" class="m" font-size="{fs}" fill="{MAG}">&gt;</text>')
    for i, role in enumerate(ROLES):
        L = len(role)
        if i == 0:
            steps = []
        a = i / n
        span = 1 / n
        type_end = a + span * 0.45
        hold_end = a + span * 0.80
        erase_end = a + span * 0.95
        # discrete char-by-char typing + erasing
        vals, kts = ["0"], ["0"]
        for c in range(1, L + 1):
            vals.append(f"{c*cw+2:.1f}"); kts.append(f"{a + (type_end-a)*c/L:.4f}")
        for c in range(L - 1, -1, -1):
            vals.append(f"{c*cw:.1f}"); kts.append(f"{hold_end + (erase_end-hold_end)*(L-c)/L:.4f}")
        if a == 0:
            vals[0] = "0"
        else:
            vals.insert(1, "0"); kts.insert(1, f"{a:.4f}")
        b.append(f"""<clipPath id="rc{i}"><rect x="96" y="190" height="46" width="0">
<animate attributeName="width" calcMode="discrete" dur="{T}s" repeatCount="indefinite" values="{';'.join(vals)}" keyTimes="{';'.join(kts)}"/></rect></clipPath>
<text x="98" y="224" class="m" font-size="{fs}" fill="{TXT}" textLength="{L*cw:.1f}" lengthAdjust="spacingAndGlyphs" clip-path="url(#rc{i})">{escape(role)}</text>""")
        # cursor follows the active role
        steps.extend((float(k), 98 + float(v)) for k, v in zip(kts, vals) if not (i and float(k) == 0))
    steps.sort(key=lambda s: s[0])
    cx_vals = ";".join(f"{x:.1f}" for _, x in steps)
    cx_kts = ";".join(f"{k:.4f}" for k, _ in steps)
    b.append(f'<rect class="blink" x="98" y="200" width="14" height="30" fill="{CYAN}" opacity=".85">'
             f'<animate attributeName="x" calcMode="discrete" dur="{T}s" repeatCount="indefinite" values="{cx_vals}" keyTimes="{cx_kts}"/></rect>')

    # chips
    chips = [("ANDROID", "#3ddc84"), ("WEB", CYAN), ("GAME DEV", MAG), ("OPEN TO COLLAB", "#ffd166")]
    x = 64
    for label, c in chips:
        w = len(label) * 8.4 + 28
        b.append(f'<g class="m" font-size="14"><rect x="{x}" y="250" width="{w:.0f}" height="26" rx="4" fill="{c}" fill-opacity=".08" stroke="{c}" stroke-opacity=".7"/>'
                 f'<text x="{x + w/2:.0f}" y="268" text-anchor="middle" fill="{c}" letter-spacing="1">{label}</text></g>')
        x += w + 12

    # equalizer
    eq = "".join(f'<rect x="{700 + k*9}" y="232" width="5" height="40" fill="{CYAN}" opacity=".7" style="animation-delay:-{(k*0.37)%1.1:.2f}s"/>' for k in range(14))
    b.append(f'<g class="eq">{eq}</g><text x="700" y="290" class="m" font-size="11" fill="{DIM}" letter-spacing="2">SIGNAL</text>')

    # reticle
    ticks = []
    for k in range(72):
        ln = 12 if k % 6 == 0 else 5
        ticks.append(f'<line x1="{cx}" y1="{cy-100}" x2="{cx}" y2="{cy-100+ln}" transform="rotate({k*5} {cx} {cy})"/>')
    b.append(f"""<g filter="url(#glow)">
<g class="spin"><circle cx="{cx}" cy="{cy}" r="122" fill="none" stroke="{CYAN}" stroke-width="1.5" stroke-dasharray="40 12 4 12" opacity=".8"/></g>
<g class="spinr" stroke="{MAG}" stroke-width="1.5" opacity=".9">{''.join(ticks)}</g>
<g class="spinf"><path d="M{cx},{cy-78} A78,78 0 0,1 {cx+78},{cy}" fill="none" stroke="{CYAN}" stroke-width="4" stroke-linecap="round"/>
<path d="M{cx},{cy+78} A78,78 0 0,1 {cx-78},{cy}" fill="none" stroke="{MAG}" stroke-width="4" stroke-linecap="round"/></g>
<circle cx="{cx}" cy="{cy}" r="58" fill="{PANEL}" stroke="{CYAN}" stroke-opacity=".5"/>
<g stroke="{CYAN}" stroke-width="1.2" opacity=".6"><line x1="{cx-150}" y1="{cy}" x2="{cx-130}" y2="{cy}"/><line x1="{cx+130}" y1="{cy}" x2="{cx+150}" y2="{cy}"/>
<line x1="{cx}" y1="{cy-150}" x2="{cx}" y2="{cy-130}"/><line x1="{cx}" y1="{cy+130}" x2="{cx}" y2="{cy+150}"/></g>
<text x="{cx}" y="{cy+16}" text-anchor="middle" class="s" font-size="46" font-weight="900" fill="url(#nameg)">{escape(MONOGRAM)}</text></g>
<text x="{cx}" y="{cy+148}" text-anchor="middle" class="m pulse" font-size="13" fill="{MAG}" letter-spacing="3">[ TARGET ACQUIRED ]</text>""")

    # marquee motto
    L = 600
    b.append(f"""<rect x="0" y="380" width="{W}" height="28" fill="{BG}" opacity=".75"/>
<g class="m" font-size="15" fill="{CYAN}" letter-spacing="2" opacity=".85">
<g><animateTransform attributeName="transform" type="translate" from="0 0" to="-{L} 0" dur="14s" repeatCount="indefinite"/>
{''.join(f'<text x="{k*L}" y="399" textLength="{L}" lengthAdjust="spacing">{escape(MOTTO*2)}</text>' for k in range(3))}</g></g>""")

    # scanline + frame
    b.append(f'<rect class="scan" x="0" y="0" width="{W}" height="80" fill="url(#scang)"/>')
    b.append(brackets(14, 14, W - 28, H - 28, CYAN, 26, 2))
    b.append(f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="14" fill="none" stroke="{CYAN}" stroke-opacity=".25"/>')
    write("header.svg", svg(W, H, "\n".join(b), css))


# ------------------------------------------------------------ TERMINAL ----
def terminal():
    W, LH, top = 1200, 34, 92
    H = top + LH * len(BOOT) + 26
    T = 18.0
    css = "@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}.blink{animation:blink 1s steps(1) infinite}"
    b = [f"""<defs>{GLOW}</defs>
<rect width="{W}" height="{H}" rx="14" fill="{PANEL}" stroke="{CYAN}" stroke-opacity=".35"/>
<rect width="{W}" height="46" rx="14" fill="#0f1628"/><rect y="32" width="{W}" height="14" fill="#0f1628"/>
<circle cx="30" cy="23" r="7" fill="#ff5f57"/><circle cx="54" cy="23" r="7" fill="#febc2e"/><circle cx="78" cy="23" r="7" fill="#28c840"/>
<text x="{W/2}" y="29" text-anchor="middle" class="m" font-size="15" fill="{DIM}">operator@{escape(USER.lower())}: ~/profile — zsh</text>"""]
    fs, cw, t, end = 19, 19 * 0.6, 0.6, 0.94
    prompt = "operator@sj:~$ "
    for i, (kind, text) in enumerate(BOOT):
        y = top + i * LH
        start = t / T
        if kind == "cmd":
            px = 30 + len(prompt) * cw
            # typed command
            vals, kts = ["0", "0"], ["0", f"{start:.4f}"]
            for c in range(1, len(text) + 1):
                vals.append(f"{c*cw+1:.1f}"); kts.append(f"{(t + c*0.06)/T:.4f}")
            vals.append("0"); kts.append(f"{end}")
            b.append(f"""<g opacity="0">
<animate attributeName="opacity" calcMode="discrete" dur="{T}s" repeatCount="indefinite" values="0;1;0" keyTimes="0;{start:.4f};{end}"/>
<text x="30" y="{y}" class="m" font-size="{fs}" fill="#3ddc84" textLength="{len(prompt)*cw-cw:.1f}" lengthAdjust="spacingAndGlyphs">{escape(prompt)}</text>""")
            if text:
                b.append(f"""<clipPath id="tc{i}"><rect x="{px:.1f}" y="{y-24}" height="34" width="0"><animate attributeName="width" calcMode="discrete" dur="{T}s" repeatCount="indefinite" values="{';'.join(vals)}" keyTimes="{';'.join(kts)}"/></rect></clipPath>
<text x="{px:.1f}" y="{y}" class="m" font-size="{fs}" fill="{TXT}" textLength="{len(text)*cw:.1f}" lengthAdjust="spacingAndGlyphs" clip-path="url(#tc{i})">{escape(text)}</text>""")
                t += len(text) * 0.06 + 0.5
            else:
                b.append(f'<rect class="blink" x="{px:.1f}" y="{y-18}" width="11" height="22" fill="{CYAN}"/>')
            b.append("</g>")
        else:
            tag, col = ("[  OK  ]", "#3ddc84") if kind == "ok" else ("[ LIVE ]", MAG)
            b.append(f"""<g opacity="0"><animate attributeName="opacity" calcMode="discrete" dur="{T}s" repeatCount="indefinite" values="0;1;0" keyTimes="0;{start:.4f};{end}"/>
<text x="30" y="{y}" class="m" font-size="{fs}" xml:space="preserve"><tspan fill="{col}" {'filter="url(#glow)"' if kind == 'run' else ''}>{tag}</tspan><tspan fill="{TXT}"> {escape(text)}</tspan></text></g>""")
            t += 0.55
    write("terminal.svg", svg(W, H, "\n".join(b), css))


# ------------------------------------------------------------- MODULES ----
def hexagon(cx, cy, r):
    import math
    pts = [(cx + r * math.cos(math.radians(60 * k - 90)), cy + r * math.sin(math.radians(60 * k - 90))) for k in range(6)]
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)


def modules():
    W, H = 1200, 330
    css = f"""@keyframes hp{{0%,100%{{fill-opacity:.05;stroke-opacity:.45}}50%{{fill-opacity:.22;stroke-opacity:1}}}}
.hx{{animation:hp 3.2s ease-in-out infinite}}
@keyframes sweep{{from{{transform:translateX(-200px)}}to{{transform:translateX({W+200}px)}}}}.sweep{{animation:sweep 7s linear infinite}}"""
    b = [f"""<defs>{GLOW}<linearGradient id="beam" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CYAN}" stop-opacity="0"/><stop offset=".5" stop-color="{CYAN}" stop-opacity=".16"/><stop offset="1" stop-color="{CYAN}" stop-opacity="0"/></linearGradient>
<clipPath id="panel"><rect width="{W}" height="{H}" rx="14"/></clipPath></defs>
<rect width="{W}" height="{H}" rx="14" fill="{PANEL}" stroke="{CYAN}" stroke-opacity=".3"/>
<text x="36" y="46" class="m" font-size="17" fill="{CYAN}" letter-spacing="3">&#9698; LOADED MODULES</text>
<text x="{W-36}" y="46" text-anchor="end" class="m" font-size="14" fill="{DIM}" letter-spacing="2">SKILL MATRIX · {sum(len(m[2]) for m in MODULES)} NODES ACTIVE</text>
<line x1="36" y1="62" x2="{W-36}" y2="62" stroke="{DIM}" stroke-opacity=".4" stroke-dasharray="2 6"/>"""]
    offs = [(80, 150), (170, 150), (125, 228), (215, 228)]
    d = 0
    for ci, (title, col, items) in enumerate(MODULES):
        x0 = 20 + ci * 290
        b.append(f'<text x="{x0+30}" y="100" class="m" font-size="15" fill="{col}" letter-spacing="3">{escape(title)}</text>'
                 f'<line x1="{x0+30}" y1="110" x2="{x0+260}" y2="110" stroke="{col}" stroke-opacity=".35"/>')
        for k, label in enumerate(items):
            hx, hy = x0 + offs[k][0], offs[k][1]
            fsz = 15 if len(label) <= 7 else 13
            b.append(f'<polygon class="hx" points="{hexagon(hx, hy, 46)}" fill="{col}" stroke="{col}" stroke-width="2" style="animation-delay:-{d*0.37:.2f}s"/>'
                     f'<text x="{hx}" y="{hy+5}" text-anchor="middle" class="m" font-size="{fsz}" font-weight="700" fill="{TXT}">{escape(label)}</text>')
            d += 1
    b.append(f'<g clip-path="url(#panel)"><rect class="sweep" x="0" y="0" width="200" height="{H}" fill="url(#beam)"/></g>')
    b.append(brackets(8, 8, W - 16, H - 16, CYAN, 20, 2))
    write("modules.svg", svg(W, H, "\n".join(b), css))


# -------------------------------------------------------- MISSION CARDS ----
def cards():
    W, H = 600, 230
    for file, code, status, title, l1, l2, lang, lcol, stack in MISSIONS:
        live = status == "IN PROGRESS"
        sc = MAG if live else "#3ddc84"
        css = f"""@keyframes dash{{to{{stroke-dashoffset:-240}}}}.edge{{animation:dash 6s linear infinite}}
@keyframes prog{{0%{{transform:scaleX(0)}}70%,100%{{transform:scaleX(.72)}}}}.prog{{transform-box:fill-box;transform-origin:left;animation:prog 4s ease-out infinite}}
@keyframes blink{{0%,49%{{opacity:1}}50%,100%{{opacity:.2}}}}.blink{{animation:blink 1.2s steps(1) infinite}}"""
        bar = (f'<rect x="30" y="196" width="540" height="6" rx="3" fill="{DIM}" opacity=".25"/>'
               f'<rect class="prog" x="30" y="196" width="540" height="6" rx="3" fill="{MAG}"/>'
               if live else
               f'<rect x="30" y="196" width="540" height="6" rx="3" fill="#3ddc84" opacity=".55"/>')
        body = f"""<defs>{GLOW}</defs>
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="12" fill="{PANEL}"/>
<rect class="edge" x="1" y="1" width="{W-2}" height="{H-2}" rx="12" fill="none" stroke="{CYAN}" stroke-opacity=".55" stroke-width="1.5" stroke-dasharray="120 120"/>
{brackets(10, 10, W-20, H-20, CYAN, 14, 2)}
<text x="30" y="44" class="m" font-size="14" fill="{DIM}" letter-spacing="3">{escape(code)}</text>
<g class="m" font-size="13"><rect x="{W-30-len(status)*8-26}" y="27" width="{len(status)*8+26}" height="24" rx="4" fill="{sc}" fill-opacity=".1" stroke="{sc}"/>
<circle class="blink" cx="{W-30-len(status)*8-14}" cy="39" r="4" fill="{sc}"/>
<text x="{W-30-len(status)*8-4}" y="44" fill="{sc}" letter-spacing="1">{escape(status)}</text></g>
<text x="30" y="92" class="s" font-size="34" font-weight="800" fill="{TXT}" filter="url(#glow)">{escape(title)}</text>
<text x="30" y="126" class="s" font-size="17" fill="#9aa7bd">{escape(l1)}</text>
<text x="30" y="150" class="s" font-size="17" fill="#9aa7bd">{escape(l2)}</text>
<circle cx="37" cy="176" r="7" fill="{lcol}"/><text x="52" y="181" class="m" font-size="14" fill="{TXT}">{escape(lang)}</text>
<text x="{W-30}" y="181" text-anchor="end" class="m" font-size="14" fill="{DIM}">{escape(stack)}</text>
{bar}"""
        write(f"card-{file}.svg", svg(W, H, body, css))


# ------------------------------------------------------ DIVIDER / FOOTER ----
def divider():
    W, H = 1200, 30
    body = f"""<defs><linearGradient id="p" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CYAN}" stop-opacity="0"/><stop offset=".5" stop-color="#fff"/><stop offset="1" stop-color="{MAG}" stop-opacity="0"/></linearGradient>{GLOW}</defs>
<line x1="0" y1="15" x2="{W}" y2="15" stroke="{DIM}" stroke-opacity=".5" stroke-dasharray="3 7"/>
<rect x="590" y="9" width="12" height="12" transform="rotate(45 596 15)" fill="none" stroke="{CYAN}"/>
<rect y="13" width="220" height="4" rx="2" fill="url(#p)" filter="url(#glow)"><animate attributeName="x" from="-220" to="{W}" dur="3.5s" repeatCount="indefinite"/></rect>"""
    write("divider.svg", svg(W, H, body))


def footer():
    W, H = 1200, 170
    import math
    bars = []
    n = 96
    for k in range(n):
        h = 10 + 40 * abs(math.sin(k * 0.35)) * (0.5 + 0.5 * math.sin(k * 0.11))
        x = 60 + k * (W - 120) / n
        bars.append(f'<rect x="{x:.1f}" y="{80-h/2:.1f}" width="5" height="{h:.1f}" rx="2" fill="{CYAN if k % 3 else MAG}" style="animation-delay:-{(k*0.13)%1.6:.2f}s"/>')
    css = """@keyframes w{0%,100%{transform:scaleY(.2)}50%{transform:scaleY(1)}}
.wave rect{transform-box:fill-box;transform-origin:center;animation:w 1.6s ease-in-out infinite;opacity:.8}
@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}.blink{animation:blink 1s steps(1) infinite}"""
    body = f"""<defs>{GLOW}</defs>
<g class="wave" filter="url(#glow)">{''.join(bars)}</g>
<text x="{W/2}" y="142" text-anchor="middle" class="m" font-size="16" fill="{DIM}" letter-spacing="4">END OF TRANSMISSION <tspan fill="{CYAN}">//</tspan> NEXT SIGNAL ON NEXT COMMIT<tspan class="blink" fill="{CYAN}"> _</tspan></text>"""
    write("footer.svg", svg(W, H, body, css))


if __name__ == "__main__":
    header(); terminal(); modules(); cards(); divider(); footer()
