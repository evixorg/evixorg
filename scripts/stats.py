#!/usr/bin/env python3
"""Generate a self-hosted GitHub stats card (assets/stats.svg).

Runs in CI (see .github/workflows/stats.yml) so the card never depends on
third-party image services that rate-limit or go down.
"""
import json
import os
import urllib.request
from collections import Counter
from datetime import datetime, timezone

USER = os.environ.get("GH_USER", "evixorg")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "stats.svg")

API = "https://api.github.com"


def get(path):
    req = urllib.request.Request(API + path)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "evixorg-stats")
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def main():
    user = get(f"/users/{USER}")
    repos = []
    page = 1
    while True:
        chunk = get(f"/users/{USER}/repos?per_page=100&page={page}&sort=pushed")
        if not chunk:
            break
        repos.extend(chunk)
        page += 1
        if page > 5:
            break

    own = [r for r in repos if not r["fork"]]
    stars = sum(r["stargazers_count"] for r in repos)
    forks = sum(r["forks_count"] for r in repos)

    langs = Counter()
    for r in own:
        if not r["language"]:
            continue
        try:
            data = get(f"/repos/{USER}/{r['name']}/languages")
        except Exception:
            continue
        for k, v in data.items():
            langs[k] += v
    total = sum(langs.values()) or 1
    top = langs.most_common(6)

    created = datetime.strptime(user["created_at"], "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=timezone.utc
    )
    years = max(1, round((datetime.now(timezone.utc) - created).days / 365.25, 1))

    W, H = 860, 300
    pad = 34
    parts = []
    a = parts.append

    a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
      f'viewBox="0 0 {W} {H}" role="img" aria-label="GitHub stats for {esc(USER)}">')
    a("""<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#0a0a0f"/>
    <stop offset="1" stop-color="#050508"/>
  </linearGradient>
  <linearGradient id="line" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#ffffff" stop-opacity="0"/>
    <stop offset="0.5" stop-color="#ffffff" stop-opacity="0.55"/>
    <stop offset="1" stop-color="#ffffff" stop-opacity="0"/>
  </linearGradient>
  <pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse">
    <path d="M32 0H0V32" fill="none" stroke="#ffffff" stroke-opacity="0.045" stroke-width="1"/>
  </pattern>
  <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
    <feGaussianBlur stdDeviation="6" result="b"/>
    <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
</defs>""")
    a(f'<rect width="{W}" height="{H}" rx="16" fill="url(#bg)"/>')
    a(f'<rect width="{W}" height="{H}" rx="16" fill="url(#grid)"/>')
    a(f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="16" fill="none" '
      f'stroke="#ffffff" stroke-opacity="0.12"/>')
    a(f'<rect x="0" y="0" width="{W}" height="2" fill="url(#line)"/>')

    # header
    a(f'<text x="{pad}" y="46" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" '
      f'font-size="13" letter-spacing="4" fill="#8a8a96">GITHUB · STATS</text>')
    a(f'<circle cx="{W-pad-6}" cy="41" r="4" fill="#ffffff" filter="url(#glow)"/>')
    a(f'<text x="{W-pad-20}" y="46" text-anchor="end" '
      f'font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="12" '
      f'fill="#5a5a66">{esc(USER)}</text>')

    # big numbers
    stats = [
        ("REPOS", len(own)),
        ("STARS", stars),
        ("FORKS", forks),
        ("FOLLOWERS", user["followers"]),
        ("YEARS", years),
    ]
    colw = (W - pad * 2) / len(stats)
    for i, (label, val) in enumerate(stats):
        x = pad + colw * i
        a(f'<text x="{x}" y="112" font-family="Inter,Segoe UI,Helvetica,Arial,sans-serif" '
          f'font-size="40" font-weight="800" fill="#ffffff">{esc(val)}</text>')
        a(f'<text x="{x}" y="136" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" '
          f'font-size="11" letter-spacing="2.4" fill="#6a6a76">{label}</text>')

    # divider
    a(f'<line x1="{pad}" y1="164" x2="{W-pad}" y2="164" stroke="#ffffff" stroke-opacity="0.08"/>')

    # languages
    a(f'<text x="{pad}" y="192" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" '
      f'font-size="11" letter-spacing="2.4" fill="#6a6a76">TOP LANGUAGES</text>')
    bar_x, bar_y, bar_w, bar_h = pad, 206, W - pad * 2, 10
    a(f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5" fill="#ffffff" fill-opacity="0.07"/>')
    x = bar_x
    shades = ["#ffffff", "#d8d8e0", "#b0b0bc", "#8a8a96", "#66666f", "#4a4a52"]
    for i, (name, size) in enumerate(top):
        w = bar_w * size / total
        if w < 1:
            continue
        a(f'<rect x="{x:.1f}" y="{bar_y}" width="{max(w-2,1):.1f}" height="{bar_h}" rx="5" '
          f'fill="{shades[i]}" fill-opacity="{0.95 - i*0.13:.2f}"/>')
        x += w
    # legend
    lx, ly = pad, 246
    for i, (name, size) in enumerate(top):
        pct = 100 * size / total
        a(f'<circle cx="{lx+4}" cy="{ly-4}" r="4" fill="{shades[i]}" fill-opacity="{0.95 - i*0.13:.2f}"/>')
        a(f'<text x="{lx+15}" y="{ly}" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" '
          f'font-size="12" fill="#c8c8d2">{esc(name)}</text>')
        a(f'<text x="{lx+15}" y="{ly+15}" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" '
          f'font-size="10.5" fill="#5a5a66">{pct:.1f}%</text>')
        lx += (W - pad * 2) / max(len(top), 1)

    a(f'<text x="{pad}" y="{H-14}" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" '
      f'font-size="10" fill="#3f3f47">updated {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC</text>')
    a("</svg>")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(parts))
    print(f"wrote {OUT}: {len(own)} repos, {stars} stars, {len(top)} languages")


if __name__ == "__main__":
    main()
