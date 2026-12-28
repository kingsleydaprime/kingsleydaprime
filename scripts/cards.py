"""Draws the stats and top languages cards on my profile. Needs GITHUB_TOKEN. Standard library only."""
import json
import os
import urllib.request
from html import escape
from pathlib import Path

USER = "kingsleydaprime"
OUT = Path(__file__).resolve().parent.parent / "images"
BG, TEXT, MUTED, ACCENT, TRACK = "#1c1917", "#ffffff", "#a8a29e", "#0891b2", "#292524"
W, H = 410, 195
# Mostly scripts that draw lesson diagrams, so it would drown out the real projects.
SKIP_LANGUAGES_FROM = {"knowledgebase"}

QUERY = """
query($u: String!, $after: String) {
  user(login: $u) {
    contributionsCollection {
      totalCommitContributions
      totalRepositoriesWithContributedCommits
      contributionCalendar { totalContributions }
    }
    repositories(first: 100, after: $after, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes { name languages(first: 20, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } } }
    }
  }
}"""


def fetch(after=None):
    body = json.dumps({"query": QUERY, "variables": {"u": USER, "after": after}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-cards"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.load(res)
    # Stop here on an error, so a bad run keeps yesterday's cards.
    if data.get("errors"):
        raise SystemExit(f"GitHub API error: {data['errors']}")
    return data["data"]["user"]


def card(title, body):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
        f'aria-label="{escape(title)}" font-family="Segoe UI, Ubuntu, Helvetica, Arial, sans-serif">\n'
        f'<rect width="{W}" height="{H}" rx="5" fill="{BG}"/>\n'
        f'<text x="24" y="36" font-size="17" font-weight="600" fill="{ACCENT}">{escape(title)}</text>\n'
        f"{body}\n</svg>\n"
    )


def stats_card(user, repo_count):
    c = user["contributionsCollection"]
    rows = [
        ("Contributions", c["contributionCalendar"]["totalContributions"]),
        ("Commits to public repos", c["totalCommitContributions"]),
        ("Public repos I committed to", c["totalRepositoriesWithContributedCommits"]),
        ("Public projects (all time)", repo_count),
    ]
    out = []
    for i, (label, value) in enumerate(rows):
        y = 72 + i * 32
        out.append(f'<text x="24" y="{y}" font-size="14" fill="{TEXT}">{label}</text>')
        out.append(f'<text x="{W - 24}" y="{y}" font-size="16" font-weight="700" fill="{TEXT}" text-anchor="end">{value:,}</text>')
    return card("My past year on GitHub", "\n".join(out))


def languages_card(sizes, colors):
    total = sum(sizes.values()) or 1
    top = sorted(sizes.items(), key=lambda kv: -kv[1])[:8]
    out = [f'<clipPath id="bar"><rect x="24" y="54" width="{W - 48}" height="9" rx="4.5"/></clipPath>',
           f'<g clip-path="url(#bar)"><rect x="24" y="54" width="{W - 48}" height="9" fill="{TRACK}"/>']
    x = 24.0
    for name, size in top:
        w = (W - 48) * size / total
        out.append(f'<rect x="{x:.2f}" y="54" width="{w:.2f}" height="9" fill="{colors[name]}"/>')
        x += w
    out.append("</g>")
    for i, (name, size) in enumerate(top):
        cx, y = 24 + (i % 2) * 188, 92 + (i // 2) * 27
        out.append(f'<circle cx="{cx + 5}" cy="{y - 5}" r="5" fill="{colors[name]}"/>')
        out.append(f'<text x="{cx + 18}" y="{y}" font-size="13" fill="{TEXT}">{escape(name)} '
                   f'<tspan fill="{MUTED}">{100 * size / total:.1f}%</tspan></text>')
    return card("Top languages in my projects", "\n".join(out))


def main():
    user = page = fetch()
    sizes, colors = {}, {}
    while True:
        repos = page["repositories"]
        for repo in repos["nodes"]:
            if repo["name"] in SKIP_LANGUAGES_FROM:
                continue
            for edge in repo["languages"]["edges"]:
                name = edge["node"]["name"]
                sizes[name] = sizes.get(name, 0) + edge["size"]
                colors[name] = edge["node"]["color"] or MUTED
        if not repos["pageInfo"]["hasNextPage"]:
            break
        page = fetch(repos["pageInfo"]["endCursor"])
    OUT.mkdir(exist_ok=True)
    (OUT / "stats.svg").write_text(stats_card(user, user["repositories"]["totalCount"]))
    (OUT / "languages.svg").write_text(languages_card(sizes, colors))


if __name__ == "__main__":
    main()
