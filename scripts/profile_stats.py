"""
Builds assets/contributions.svg and assets/languages.svg from live GitHub data.
No third-party stats service: the numbers come straight from GitHub, so they are real.

    python scripts/profile_stats.py            (GITHUB_TOKEN optional, raises the API rate limit)

Run daily by .github/workflows/profile.yml.
Note: if "Make profile private and hide activity" is on in GitHub settings,
GitHub reports 0 contributions to everyone, and so will this card.
"""
import datetime as dt
import html
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

USER = os.environ.get("PROFILE_USER", "Saurabh-J14")
SKIP_REPOS = {USER}                 # the profile repo itself is not "real" code
OUT = Path(__file__).resolve().parent.parent / "assets"

BG, BORDER = "#0d1117", "#1f2d24"
G, TXT, MUTED = "#39d353", "#e6edf3", "#8b949e"
LEVELS = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]
LANG_SHADES = ["#39d353", "#2fb344", "#26a641", "#1b7f33", "#116329", "#0e4429"]
MONO = "font-family:Consolas,'JetBrains Mono','SF Mono','Courier New',monospace"
SANS = "font-family:'Segoe UI',-apple-system,Ubuntu,'Helvetica Neue',Arial,sans-serif"


def get(url, raw=False):
    req = urllib.request.Request(url, headers={"User-Agent": "profile-readme-stats"})
    tok = os.environ.get("GITHUB_TOKEN")
    if tok and "api.github.com" in url:
        req.add_header("Authorization", f"Bearer {tok}")
    with urllib.request.urlopen(req, timeout=30) as r:
        body = r.read().decode("utf-8")
    return body if raw else json.loads(body)


def frame(W, H, c=18):
    """Sci-fi panel: chamfered corners, faint grid, glowing corner brackets, moving scan band."""
    shape = lambda x, y, w, h: f"M{x+c},{y} H{x+w} V{y+h-c} L{x+w-c},{y+h} H{x} V{y+c} Z"
    return f"""<defs><pattern id="grid" width="20" height="20" patternUnits="userSpaceOnUse"><path d="M20 0H0V20" fill="none" stroke="{G}" stroke-opacity=".05"/></pattern>
<linearGradient id="sg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{G}" stop-opacity="0"/><stop offset="1" stop-color="{G}" stop-opacity=".07"/></linearGradient>
<filter id="glow" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<clipPath id="fr"><path d="{shape(0, 0, W, H)}"/></clipPath></defs>
<style>@keyframes scan{{from{{transform:translateY(-50px)}}to{{transform:translateY({H+50}px)}}}}.scan{{animation:scan 6s linear infinite}}</style>
<g clip-path="url(#fr)"><rect width="{W}" height="{H}" fill="#070b0d"/><rect width="{W}" height="{H}" fill="url(#grid)"/>
<rect class="scan" width="{W}" height="50" fill="url(#sg)"/></g>
<path d="{shape(.5, .5, W-1, H-1)}" fill="none" stroke="{G}" stroke-opacity=".35"/>
<path d="M.5,60 V{c+.5} L{c+.5},.5 H140" fill="none" stroke="{G}" stroke-width="2.5" filter="url(#glow)"/>
<path d="M{W-.5},{H-50} V{H-c-.5} L{W-c-.5},{H-.5} H{W-120}" fill="none" stroke="{G}" stroke-width="2.5" filter="url(#glow)"/>"""


# ------------------------------------------------------- contributions ----
def contributions():
    page = get(f"https://github.com/users/{USER}/contributions", raw=True)
    tips = {}
    for m in re.finditer(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)</tool-tip>', page):
        n = re.match(r"\s*([\d,]+) contribution", m.group(2))
        tips[m.group(1)] = int(n.group(1).replace(",", "")) if n else 0
    days = []
    for m in re.finditer(r'<td[^>]*data-date="(\d{4}-\d\d-\d\d)"[^>]*id="([^"]+)"[^>]*data-level="(\d)"', page):
        days.append((dt.date.fromisoformat(m.group(1)), tips.get(m.group(2), 0), int(m.group(3))))
    if not days:
        raise RuntimeError("no contribution days found (GitHub page layout changed?)")
    days.sort()
    return days


def streaks(days):
    longest = cur = 0
    for _, n, _ in days:
        cur = cur + 1 if n else 0
        longest = max(longest, cur)
    current = 0
    for i, (_, n, _) in enumerate(reversed(days)):
        if n:
            current += 1
        elif i == 0:
            continue                 # today with no commits yet doesn't break the streak
        else:
            break
    return current, longest


def contrib_svg(days):
    total = sum(n for _, n, _ in days)
    current, longest = streaks(days)
    best = max(days, key=lambda d: d[1])
    active = sum(1 for _, n, _ in days if n)

    W, cell, gap, x0, y0 = 1000, 14, 3, 60, 156
    start = days[0][0] - dt.timedelta(days=(days[0][0].weekday() + 1) % 7)  # Sunday column start
    rects, months, last_m = [], [], None
    for d, n, lvl in days:
        col, row = (d - start).days // 7, (d.weekday() + 1) % 7
        x, y = x0 + col * (cell + gap), y0 + row * (cell + gap)
        tip = f"{n} contribution{'s' if n != 1 else ''} on {d:%b %d, %Y}"
        rects.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="{LEVELS[lvl]}"><title>{tip}</title></rect>')
        if d.day <= 7 and row == 0 and d.month != last_m:
            months.append(f'<text x="{x}" y="{y0-10}" class="m" font-size="13" fill="{MUTED}">{d:%b}</text>')
            last_m = d.month
    days_lbl = "".join(f'<text x="{x0-10}" y="{y0 + r*(cell+gap) + 12}" text-anchor="end" class="m" font-size="12" fill="{MUTED}">{t}</text>'
                       for r, t in ((1, "Mon"), (3, "Wed"), (5, "Fri")))
    H = y0 + 7 * (cell + gap) + 52

    stats = [(f"{total:,}", "contributions"), (str(current), "current streak"),
             (str(longest), "longest streak"), (str(active), "active days")]
    sx = []
    for i, (v, lbl) in enumerate(stats):
        x = 28 + i * 160
        sx.append(f'<text x="{x}" y="88" class="s" font-size="30" font-weight="700" fill="{G}">{v}</text>'
                  f'<text x="{x}" y="108" class="m" font-size="13" fill="{MUTED}">{lbl}</text>')
    legend_x = W - 28 - 5 * 18 - 90
    legend = (f'<text x="{legend_x}" y="{H-20}" class="m" font-size="12" fill="{MUTED}">Less</text>'
              + "".join(f'<rect x="{legend_x + 36 + i*18}" y="{H-32}" width="14" height="14" rx="3" fill="{c}"/>' for i, c in enumerate(LEVELS))
              + f'<text x="{legend_x + 36 + 5*18 + 4}" y="{H-20}" class="m" font-size="12" fill="{MUTED}">More</text>')
    updated = dt.datetime.now(dt.timezone.utc).strftime("%d %b %Y")
    best_txt = f"best day: {best[1]} on {best[0]:%d %b}" if best[1] else "no public contributions yet"

    body = f"""<style>.m{{{MONO}}}.s{{{SANS}}}
@keyframes pop{{from{{opacity:0}}to{{opacity:1}}}}rect[rx="3"]{{animation:pop .6s ease-out both}}</style>
{frame(W, H)}
<text x="28" y="42" class="m" font-size="17" fill="{G}">$ git log --since="1 year ago" <tspan fill="{MUTED}"># live from GitHub · {updated}</tspan></text>
{"".join(sx)}
<text x="{W-28}" y="88" text-anchor="end" class="m" font-size="13" fill="{MUTED}">{html.escape(best_txt)}</text>
{"".join(months)}{days_lbl}
{"".join(rects)}
{legend}"""
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">\n{body}\n</svg>\n'


# ------------------------------------------------------------ languages ----
def languages():
    repos = get(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner")
    totals = {}
    for r in repos:
        if r["fork"] or r["name"] in SKIP_REPOS:
            continue
        for lang, b in get(r["languages_url"]).items():
            totals[lang] = totals.get(lang, 0) + b
    return sorted(totals.items(), key=lambda kv: -kv[1]), len(repos)


def lang_svg(langs, n_repos):
    top = langs[:5]
    other = sum(b for _, b in langs[5:])
    if other:
        top.append(("Other", other))
    total = sum(b for _, b in top) or 1
    W, H = 1000, 96 + 34 * ((len(top) + 1) // 2)
    bar, x = [], 28
    for i, (lang, b) in enumerate(top):
        w = (W - 56) * b / total
        bar.append(f'<rect x="{x:.1f}" y="64" width="{max(w-2, 1):.1f}" height="12" fill="{LANG_SHADES[i]}"/>')
        x += w
    rows = []
    for i, (lang, b) in enumerate(top):
        cx, cy = 28 + (i % 2) * 480, 110 + (i // 2) * 34
        rows.append(f'<rect x="{cx}" y="{cy-11}" width="12" height="12" rx="2" fill="{LANG_SHADES[i]}"/>'
                    f'<text x="{cx+22}" y="{cy}" class="s" font-size="17" fill="{TXT}">{html.escape(lang)}</text>'
                    f'<text x="{cx+440}" y="{cy}" text-anchor="end" class="m" font-size="15" fill="{G}">{100*b/total:.1f}%</text>')
    body = f"""<style>.m{{{MONO}}}.s{{{SANS}}}</style>
<defs><clipPath id="bar"><rect x="28" y="64" width="{W-56}" height="12" rx="6"/></clipPath></defs>
{frame(W, H)}
<text x="28" y="42" class="m" font-size="17" fill="{G}">$ languages --by-bytes <tspan fill="{MUTED}"># across {n_repos} public repos</tspan></text>
<g clip-path="url(#bar)">{"".join(bar)}</g>
{"".join(rows)}"""
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">\n{body}\n</svg>\n'


def main():
    ok = True
    for name, build in (("contributions.svg", lambda: contrib_svg(contributions())),
                        ("languages.svg", lambda: lang_svg(*languages()))):
        try:
            (OUT / name).write_text(build(), encoding="utf-8")
            print("wrote", OUT / name)
        except Exception as e:      # keep the previous file rather than publishing a broken card
            ok = False
            print(f"skipped {name}: {e}", file=sys.stderr)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
