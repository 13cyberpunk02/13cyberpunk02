#!/usr/bin/env python3
"""Генерирует голографический график активности за последние 31 день.

Использование:
  GITHUB_TOKEN=... python activity.py <username> <output.svg>
  python activity.py --demo out.svg      # тестовые данные, без сети
"""
import json, os, sys, random, urllib.request
from datetime import datetime, timedelta, timezone

DAYS = 31
W, H = 880, 300
PL, PR, PT, PB = 56, 32, 78, 46          # отступы области графика
CYAN, PINK, TEXT, DIM, BG = "#5ef6ff", "#ff2bd6", "#a8f8ff", "#2f6f7a", "#05080d"
FONT = "'JetBrains Mono','Fira Code','Cascadia Code',Consolas,Menlo,monospace"

QUERY = """query($login:String!,$from:DateTime!,$to:DateTime!){
  user(login:$login){contributionsCollection(from:$from,to:$to){
    contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""


def fetch(login, token):
    to = datetime.now(timezone.utc)
    frm = to - timedelta(days=DAYS)
    body = json.dumps({"query": QUERY, "variables": {
        "login": login, "from": frm.isoformat(), "to": to.isoformat()}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", body, {
        "Authorization": f"bearer {token}", "Content-Type": "application/json"})
    data = json.load(urllib.request.urlopen(req))
    if "errors" in data:
        sys.exit(f"GraphQL error: {data['errors']}")
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [(d["date"], d["contributionCount"]) for w in weeks for d in w["contributionDays"]]
    return days[-DAYS:]


def demo():
    today = datetime.now().date()
    return [((today - timedelta(days=DAYS - 1 - i)).isoformat(), random.choice([0, 1, 2, 3, 5, 8, 4, 0, 12, 6]))
            for i in range(DAYS)]


def render(days):
    vals = [c for _, c in days]
    total, peak = sum(vals), max(vals)
    top = max(4, peak + (-peak % 4))           # верх шкалы кратен 4
    gw, gh = W - PL - PR, H - PT - PB
    step = gw / (len(vals) - 1)
    pts = [(PL + i * step, PT + gh - v / top * gh) for i, v in enumerate(vals)]

    line = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    area = line + f" L{pts[-1][0]:.1f} {PT + gh} L{PL} {PT + gh} Z"
    plen = sum(((pts[i][0] - pts[i - 1][0]) ** 2 + (pts[i][1] - pts[i - 1][1]) ** 2) ** .5
               for i in range(1, len(pts))) + 10

    grid, labels = [], []
    for k in range(5):
        y = PT + gh - k / 4 * gh
        grid.append(f'<path d="M{PL} {y:.1f}H{W - PR}" class="g"/>')
        labels.append(f'<text x="{PL - 12}" y="{y + 4:.1f}" class="ax" text-anchor="end">{top * k // 4}</text>')
    for i, (d, _) in enumerate(days):
        if i % 5 == 0 or i == len(days) - 1:
            labels.append(f'<text x="{pts[i][0]:.1f}" y="{H - PB + 22}" class="ax" text-anchor="middle">{d[8:10]}.{d[5:7]}</text>')

    dots = []
    for i, ((x, y), v) in enumerate(zip(pts, vals)):
        b = 0.6 + i * 1.6 / len(pts)
        hot = v == peak and v > 0
        dots.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{4.5 if hot else 3}" fill="{PINK if hot or v else BG}" '
            f'stroke="{PINK}" stroke-width="1.5" opacity="0">'
            f'<set attributeName="opacity" to="1" begin="{b:.2f}s" fill="freeze"/></circle>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<style>
text{{font-family:{FONT}}}
.t{{font-size:15px;fill:#e6fdff;font-weight:600}} .p{{fill:{PINK};font-weight:700}}
.ax{{font-size:11px;fill:{DIM}}} .g{{stroke:{CYAN};stroke-opacity:.09;stroke-dasharray:3 5}}
.lbl{{font-size:11px;fill:{CYAN};opacity:.55;letter-spacing:2px}}
.hud{{fill:none;stroke:{CYAN};stroke-width:1.5;opacity:.7}}
</style>
<defs>
<radialGradient id="bg" cx="50%" cy="40%" r="75%"><stop offset="0" stop-color="#0a1a22"/><stop offset="1" stop-color="#03060a"/></radialGradient>
<linearGradient id="ar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{CYAN}" stop-opacity=".35"/><stop offset="1" stop-color="{CYAN}" stop-opacity="0"/></linearGradient>
<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="{CYAN}" opacity=".06"/></pattern>
<linearGradient id="beam" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CYAN}" stop-opacity="0"/><stop offset=".5" stop-color="{CYAN}" stop-opacity=".12"/><stop offset="1" stop-color="{CYAN}" stop-opacity="0"/></linearGradient>
<filter id="holo" x="-5%" y="-10%" width="110%" height="120%">
<feGaussianBlur in="SourceGraphic" stdDeviation="2" result="b"/>
<feOffset in="SourceAlpha" dx="1.5" result="o"><animate attributeName="dx" values="1.5;-1;1.5;1.5;2.5;1.5" dur="3.7s" repeatCount="indefinite"/></feOffset>
<feFlood flood-color="{PINK}" flood-opacity=".4"/><feComposite in2="o" operator="in" result="gh"/>
<feMerge><feMergeNode in="gh"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<clipPath id="reveal"><rect x="0" y="0" height="{H}" width="0"><animate attributeName="width" from="0" to="{W}" begin=".5s" dur="1.8s" fill="freeze"/></rect></clipPath>
</defs>
<rect width="{W}" height="{H}" rx="14" fill="url(#bg)"/>
<path d="M14 32V14H32" class="hud"/><path d="M{W - 14} 32V14H{W - 32}" class="hud"/>
<path d="M14 {H - 32}V{H - 14}H32" class="hud"/><path d="M{W - 14} {H - 32}V{H - 14}H{W - 32}" class="hud"/>
<g filter="url(#holo)">
<animate attributeName="opacity" values="1;1;.82;1;1;.9;1" keyTimes="0;.4;.42;.44;.8;.81;1" dur="4.3s" repeatCount="indefinite"/>
<text x="{PL}" y="44" class="t"><tspan class="p">$</tspan> git log --since=30.days</text>
<text x="{W - PR}" y="44" class="lbl" text-anchor="end">CONTRIB {total} · PEAK {peak}</text>
{''.join(grid)}
{''.join(labels)}
<path d="{area}" fill="url(#ar)" clip-path="url(#reveal)"/>
<path d="{line}" fill="none" stroke="{CYAN}" stroke-width="2.2" stroke-linejoin="round" stroke-dasharray="{plen:.0f}" stroke-dashoffset="{plen:.0f}">
<animate attributeName="stroke-dashoffset" from="{plen:.0f}" to="0" begin=".5s" dur="1.8s" fill="freeze"/></path>
{''.join(dots)}
</g>
<rect width="{W}" height="{H}" rx="14" fill="url(#scan)"/>
<rect y="0" width="140" height="{H}" fill="url(#beam)"><animate attributeName="x" values="-140;{W}" dur="5s" repeatCount="indefinite"/></rect>
</svg>'''


if __name__ == "__main__":
    if sys.argv[1] == "--demo":
        days = demo()
    else:
        days = fetch(sys.argv[1], os.environ["GITHUB_TOKEN"])
    os.makedirs(os.path.dirname(sys.argv[2]) or ".", exist_ok=True)
    open(sys.argv[2], "w", encoding="utf-8").write(render(days))
    print(f"ok: {sys.argv[2]} ({sum(c for _, c in days)} contributions)")
