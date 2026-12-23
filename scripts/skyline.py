"""Draws the last year of GitHub contributions as a 3D city (assets/skyline.svg).

Runs in GitHub Actions with the built-in token. Standard library only.
"""
import datetime as dt
import json
import os
import urllib.request

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "skyline.svg")
QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionCount weekday}}}}}}"""
# top, left and right face colours, from quiet to busy
SHADES = [
    ("#39325C", "#2A2547", "#231E3D"),
    ("#6A5FC4", "#4F4699", "#41397F"),
    ("#9A8CFF", "#7466D9", "#6054BB"),
    ("#4FD07F", "#38A562", "#2E8A51"),
    ("#F0B429", "#C48F17", "#A47611"),
]


def fetch(login, token):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"bearer {token}", "User-Agent": "skyline"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.load(response)
    if data.get("errors"):
        raise SystemExit(f"GitHub API error: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def longest_streak(days):
    best = run = 0
    for day in days:
        run = run + 1 if day["contributionCount"] else 0
        best = max(best, run)
    return best


def shade(count, peak):
    if not count:
        return 0
    return min(4, 1 + int(4 * (count / peak) ** 0.6 * 0.999))


def draw(calendar):
    weeks = calendar["weeks"]
    days = [day for week in weeks for day in week["contributionDays"]]
    peak = max([day["contributionCount"] for day in days] + [1])
    active = sum(1 for day in days if day["contributionCount"])
    best_day = max(day["contributionCount"] for day in days)
    stats = [
        (f"{calendar['totalContributions']:,}", "contributions this year"),
        (str(active), "active days"),
        (str(longest_streak(days)), "day longest streak"),
        (str(best_day), "on the busiest day"),
    ]
    label = "My last year on GitHub: " + ", ".join(f"{a} {b}" for a, b in stats) + "."
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 560" role="img" aria-label="{label}">',
        "<style>text{font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif}"
        ".b{animation:u .9s cubic-bezier(.2,.8,.3,1) both}"
        "@keyframes u{from{transform:translateY(24px);opacity:0}to{transform:none;opacity:1}}"
        "@media (prefers-reduced-motion:reduce){.b{animation:none}}</style>",
        '<rect width="900" height="560" rx="20" fill="#1B1730"/>',
    ]
    for i, (value, name) in enumerate(stats):
        x = 36 + i * 218
        svg.append(f'<text x="{x}" y="72" font-size="44" font-weight="800" fill="#fff">{value}</text>')
        svg.append(f'<text x="{x}" y="101" font-size="18" fill="#CFCAE6">{name}</text>')

    dx, dy, sy = 13.2, 4.6, 7.6  # isometric steps: along weeks, and across weekdays
    for w, week in enumerate(weeks):
        svg.append(f'<g class="b" style="animation-delay:{w * 0.03:.2f}s">')
        for day in week["contributionDays"]:
            d, count = day["weekday"], day["contributionCount"]
            height = 4 + (130 * (count / peak) ** 0.6 if count else 0)
            x = 110 + w * dx - d * 11
            y = 222 + w * dy + d * sy
            top, left, right = SHADES[shade(count, peak)]
            ax, ay, bx, by = 11.4, 4.0, -9.4, 6.5  # the two edges of a building's base
            t = y - height
            svg.append(
                f'<path fill="{left}" d="M{x+bx:.1f} {t+by:.1f}l{ax} {ay}v{height:.1f}l{-ax} {-ay}z"/>'
                f'<path fill="{right}" d="M{x+ax:.1f} {t+ay:.1f}l{bx} {by}v{height:.1f}l{-bx} {-by}z"/>'
                f'<path fill="{top}" d="M{x:.1f} {t:.1f}l{ax} {ay}l{bx} {by}l{-ax} {-ay}z"/>'
            )
        svg.append("</g>")
    today = dt.date.today()
    svg.append(f'<text x="36" y="530" font-size="17" fill="#CFCAE6">Each building is one day. Updated {today.day} {today:%b %Y}</text>')
    svg.append("</svg>")
    return "\n".join(svg) + "\n"


if __name__ == "__main__":
    calendar = fetch(os.environ["LOGIN"], os.environ["GITHUB_TOKEN"])
    with open(OUT, "w", encoding="utf-8") as file:
        file.write(draw(calendar))
