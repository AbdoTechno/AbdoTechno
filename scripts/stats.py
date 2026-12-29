"""Draws assets/stats-{dark,light}.svg from GitHub's own data. Standard library only."""
import json, os, re, urllib.request
from pathlib import Path

USER = "AbdoTechno"
OUT = Path(__file__).resolve().parent.parent / "assets"

def get(url, api=True):
    headers = {"User-Agent": USER}
    if api and os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return r.read().decode()

def fetch():
    user = json.loads(get(f"https://api.github.com/users/{USER}"))
    repos, page = [], 1
    while batch := json.loads(get(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}")):
        repos += batch
        page += 1
    own = [r for r in repos if not r["fork"]]
    calendar = get(f"https://github.com/users/{USER}/contributions", api=False)
    total = re.search(r"([\d,]+)\s+contributions?\s+in the last year", calendar).group(1)
    return [("Contributions (last year)", total), ("Own public repos", len(own)),
            ("Followers", user["followers"])]

def draw(rows):
    for name, text, accent in (("dark", "#FFFFFF", "#00D9FF"), ("light", "#0D1117", "#02569B")):
        cells = "".join(
            f'<g class="c" style="animation-delay:{i * .15}s" text-anchor="middle">'
            f'<text x="{133 + i * 267}" y="55" font-size="36" font-weight="800" fill="{accent}">{value}</text>'
            f'<text x="{133 + i * 267}" y="84" font-size="14" fill="{text}">{label}</text></g>'
            for i, (label, value) in enumerate(rows))
        (OUT / f"stats-{name}.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 110" font-family="Segoe UI,Arial,sans-serif">'
            '<style>.c{animation:u .7s ease-out both}@keyframes u{from{opacity:0;transform:translateY(10px)}}'
            '@media(prefers-reduced-motion:reduce){.c{animation:none}}</style>' + cells + "</svg>")

if __name__ == "__main__":
    draw(fetch())
