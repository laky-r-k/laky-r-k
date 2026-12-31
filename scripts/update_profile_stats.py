import html
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

API = "https://api.github.com"
USERNAME = os.environ["GITHUB_USERNAME"]
TOKEN = os.environ["GITHUB_TOKEN"]
OUTPUT = Path("assets")

# GitHub-inspired terminal palette with distinct but muted language accents.
BACKGROUND = "#161b22"
BORDER = "#30363d"
TEXT = "#c9d1d9"
MUTED = "#8b949e"
ACCENTS = ["#58a6ff", "#3fb950", "#d2a8ff", "#f0883e", "#79c0ff"]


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


def svg_text(x, y, value, size=14, color=TEXT, weight="normal", anchor="start", spacing=None):
    spacing_attr = f' letter-spacing="{spacing}"' if spacing is not None else ""
    return (
        f'<text x="{x}" y="{y}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" '
        f'font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}"{spacing_attr}>'
        f'{html.escape(str(value))}</text>'
    )


def card_frame(width, height, title, subtitle):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        f'<title id="title">{html.escape(title)}</title>',
        f'<desc id="desc">{html.escape(subtitle)}</desc>',
        f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="9" fill="{BACKGROUND}" stroke="{BORDER}"/>',
        f'<circle cx="20" cy="20" r="4" fill="#f85149"/>',
        f'<circle cx="34" cy="20" r="4" fill="#d29922"/>',
        f'<circle cx="48" cy="20" r="4" fill="#3fb950"/>',
        svg_text(width - 18, 24, "~/profile", 11, MUTED, anchor="end"),
        f'<path d="M16 38H{width - 16}" stroke="{BORDER}"/>',
        svg_text(18, 61, f"$ {subtitle}", 12, MUTED),
    ]


def stats_card(user, repositories):
    # Keep only contribution activity rather than social or repository-count metrics.
    contributions = get_json(f"{API}/users/{USERNAME}/contributions") if False else None
    parts = card_frame(495, 128, "Work profile", "building things with code")
    parts.extend([
        svg_text(18, 91, "FOCUS", 10, ACCENTS[0], "bold", spacing="1.2"),
        svg_text(18, 111, "AI / ML   ·   UAVs   ·   Linux   ·   Open source", 13, TEXT),
        "</svg>",
    ])
    return "\n".join(parts)


def languages_card(totals):
    ranked = sorted(totals.items(), key=lambda item: item[1], reverse=True)[:5]
    total = sum(totals.values())
    width, height = 495, 202
    parts = card_frame(width, height, "Language breakdown", "languages across my projects")
    # A centered hollow doughnut, with a restrained palette and a compact mobile-friendly legend.
    cx, cy, radius, stroke = 104, 132, 47, 13
    circumference = 2 * 3.141592653589793 * radius
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="{BORDER}" stroke-width="{stroke}"/>')
    if not ranked or total <= 0:
        parts.append(svg_text(cx, cy + 4, "N/A", 12, MUTED, "bold", "middle"))
        parts.append(svg_text(177, 130, "No language data yet", 12, MUTED))
    else:
        offset = 0.0
        for index, (_, amount) in enumerate(ranked):
            segment = circumference * amount / total
            parts.append(
                f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="{ACCENTS[index]}" '
                f'stroke-width="{stroke}" stroke-dasharray="{segment:.2f} {circumference - segment:.2f}" '
                f'stroke-dashoffset="{-offset:.2f}" transform="rotate(-90 {cx} {cy})"/>'
            )
            offset += segment
        parts.append(svg_text(cx, cy - 2, "LANG", 10, MUTED, "bold", "middle", "1"))
        parts.append(svg_text(cx, cy + 14, "UAGES", 10, TEXT, "bold", "middle", "0.5"))
        legend_x = 184
        for index, (language, amount) in enumerate(ranked):
            y = 91 + index * 22
            percent = amount * 100 / total
            parts.append(f'<circle cx="{legend_x + 4}" cy="{y - 4}" r="3" fill="{ACCENTS[index]}"/>')
            parts.append(svg_text(legend_x + 14, y, language, 12, TEXT))
            parts.append(svg_text(width - 18, y, f"{percent:.1f}%", 12, MUTED, anchor="end"))
    parts.append("</svg>")
    return "\n".join(parts)


def main():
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
    (OUTPUT / "github-stats.svg").write_text(stats_card({}, repositories), encoding="utf-8")
    (OUTPUT / "top-langs.svg").write_text(languages_card(languages), encoding="utf-8")


if __name__ == "__main__":
    main()
