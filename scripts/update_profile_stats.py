import html
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

API = "https://api.github.com"
USERNAME = os.environ["GITHUB_USERNAME"]
TOKEN = os.environ["GITHUB_TOKEN"]
OUTPUT = Path("assets")


def get_json(url):
    request = Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {TOKEN}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "profile-readme-stats",
        },
    )
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def svg_text(x, y, value, size=14, color="#57606a", weight="normal"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}">{html.escape(str(value))}</text>'
    )


def stats_card(user, repositories):
    stars = sum(repo.get("stargazers_count", 0) for repo in repositories)
    values = [
        ("Public repos", user.get("public_repos", 0)),
        ("Stars", stars),
        ("Followers", user.get("followers", 0)),
        ("Following", user.get("following", 0)),
    ]
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="495" height="170" viewBox="0 0 495 170" role="img" aria-labelledby="title">',
        "<title id=\"title\">GitHub stats</title>",
        '<rect x="1" y="1" width="493" height="168" rx="8" fill="#ffffff" stroke="#d0d7de"/>',
        svg_text(24, 34, f"{USERNAME} — GitHub Stats", 18, "#24292f", "600"),
    ]
    positions = [(24, 72), (260, 72), (24, 124), (260, 124)]
    for (label, value), (x, y) in zip(values, positions):
        parts.append(svg_text(x, y, label, 12))
        parts.append(svg_text(x, y + 24, value, 20, "#0969da", "600"))
    parts.append("</svg>")
    return "\n".join(parts)


def languages_card(totals):
    ranked = sorted(totals.items(), key=lambda item: item[1], reverse=True)[:5]
    total = sum(value for _, value in ranked)
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="495" height="220" viewBox="0 0 495 220" role="img" aria-labelledby="title">',
        "<title id=\"title\">Top languages</title>",
        '<rect x="1" y="1" width="493" height="218" rx="8" fill="#ffffff" stroke="#d0d7de"/>',
        svg_text(24, 34, "Top Languages", 18, "#24292f", "600"),
    ]
    colors = ["#3572A5", "#f1e05a", "#e34c26", "#563d7c", "#89e051"]
    if not ranked or total == 0:
        parts.append(svg_text(24, 76, "No language data available", 14))
    else:
        for index, (language, amount) in enumerate(ranked):
            y = 62 + index * 30
            percent = amount * 100 / total
            parts.append(svg_text(24, y + 12, language, 13, "#24292f"))
            parts.append(svg_text(450, y + 12, f"{percent:.1f}%", 12, "#57606a"))
            parts.append(f'<rect x="24" y="{y + 17}" width="446" height="6" rx="3" fill="#eaeef2"/>')
            parts.append(
                f'<rect x="24" y="{y + 17}" width="{446 * percent / 100:.2f}" '
                f'height="6" rx="3" fill="{colors[index]}"/>'
            )
    parts.append("</svg>")
    return "\n".join(parts)


def main():
    user = get_json(f"{API}/users/{USERNAME}")
    repositories = []
    page = 1
    while True:
        batch = get_json(
            f"{API}/users/{USERNAME}/repos?type=owner&per_page=100&page={page}&sort=updated"
        )
        if not batch:
            break
        repositories.extend(
            repo for repo in batch
            if not repo.get("fork") and repo.get("owner", {}).get("login", "").lower() == USERNAME.lower()
        )
        if len(batch) < 100:
            break
        page += 1

    languages = {}
    for repository in repositories:
        for language, amount in get_json(repository["languages_url"]).items():
            languages[language] = languages.get(language, 0) + amount

    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "github-stats.svg").write_text(stats_card(user, repositories), encoding="utf-8")
    (OUTPUT / "top-langs.svg").write_text(languages_card(languages), encoding="utf-8")


if __name__ == "__main__":
    main()
