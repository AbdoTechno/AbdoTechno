"""Draws a GitHub contribution graph that rearranges itself to spell a word.

Reads graph.json next to this file:
  {"user": "login", "word": "NAME", "dark": {...}, "light": {...}}
  each theme: {"empty": "#...", "word": "#...", "levels": ["#...", "#...", "#...", "#..."]}
Writes assets/graph-dark.svg and assets/graph-light.svg. Standard library only.
"""
import json
import re
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "assets"
COLS, PITCH, CELL = 53, 28.6, 23

# 7 rows per letter, each row is a hex number whose bits are the cells.
WIDE = """A5:0e11111f111111 B5:1e11111e11111e C5:0e11101010110e D5:1e11111111111e E5:1f10101e10101f F5:1f10101e101010
G5:0e11101711110e H5:1111111f111111 I3:07020202020207 J4:07020202020a04 K5:11121418141211 L5:1010101010101f M5:111b1515111111
N5:11191513111111 O5:0e11111111110e P5:1e11111e101010 Q5:0e11111115120d R5:1e11111e141211 S5:0f10100e01011e T5:1f040404040404
U5:1111111111110e V5:11111111110a04 W5:1111111515150a X5:11110a040a1111 Y5:11110a04040404 Z5:1f01020408101f 05:0e11131519110e
13:02060202020207 25:0e11010204081f 35:0e11010601110e 45:02060a121f0202 55:1f101e0101110e 65:0608101e11110e 75:1f010204080808
85:0e11110e11110e 95:0e11110f01020c -3:00000007000000 _4:0000000000000f .1:00000000000001"""
# Narrow letters for longer words: 3 cells wide, 5 rows, centred.
SLIM = """A:25755 B:65656 C:34443 D:65556 E:74647 F:74644 G:34553 H:55755 I:72227 J:11152 K:55655 L:44447 M:57755 N:65555 O:25552
P:65644 Q:25563 R:65655 S:34216 T:72222 U:55557 V:55552 W:55775 X:55255 Y:55222 Z:71247 0:75557 1:26227 2:61247 3:61216 4:55711
5:74616 6:34757 7:71222 8:75757 9:75716 -:00700 _:00007 .:00002"""


def letters():
    wide = {}
    for m in re.finditer(r"(\S)(\d):([0-9a-f]{14})(?=\s|$)", WIDE):
        rows = m[3]
        wide[m[1]] = [format(int(rows[i:i + 2], 16), "b").zfill(int(m[2])) for i in range(0, 14, 2)]
    slim = {m[1]: ["000"] + [format(int(c), "03b") for c in m[2]] + ["000"] for m in re.finditer(r"(\S):(\d{5})", SLIM)}
    return wide, slim


def fetch(user):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,38}", user):
        sys.exit("graph.json: user must be a GitHub username.")
    req = urllib.request.Request(f"https://github.com/users/{user}/contributions", headers={"User-Agent": "profile-graph"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def parse(html):
    """Active days as (column, row, level), latest 53 weeks. Stops rather than draw an odd answer."""
    days = []
    for td in re.findall(r"<td[^>]*data-date[^>]*>", html):
        pos = re.search(r"contribution-day-component-(\d+)-(\d+)", td)
        level = re.search(r'data-level="([0-4])"', td)
        if pos and level:
            days.append((int(pos[2]), int(pos[1]), int(level[1])))
    if len(days) < 350 or not any(d[2] for d in days):
        sys.exit(f"Unexpected calendar ({len(days)} days found), keeping the current graph.")
    shift = max(0, max(d[0] for d in days) - COLS + 1)
    return sorted((x - shift, r, l) for x, r, l in days if l and x >= shift)


def spell(word):
    word = word.upper()
    for font in letters():
        unknown = sorted(set(word) - set(font) - {" "})
        if unknown:
            sys.exit(f"No pixel letters for {' '.join(unknown)}. Use A-Z, 0-9, space, - _ . only.")
        size = sum(len(font[c][0]) if c != " " else 2 for c in word) + len(word) - 1
        if size <= COLS:
            col, out = (COLS - size) // 2, []
            for c in word:
                if c != " ":
                    out += [(col + k, r) for r, row in enumerate(font[c]) for k, bit in enumerate(row) if bit == "1"]
                col += (len(font[c][0]) if c != " " else 2) + 1
            return sorted(out)
    sys.exit(f"{word} is too long for 53 columns. Use a first name, nickname or up to 13 letters.")


def draw(active, goal, t, word):
    n = min(len(goal), len(active))
    pick = lambda size, i: round(i * (size - 1) / max(1, n - 1))
    pairs = {pick(len(active), i): pick(len(goal), i) for i in range(n)}
    X, Y = (lambda x: 2 + x * PITCH), (lambda r: 6 + r * PITCH)
    cell = lambda x, r, fill, extra="": f'<rect {extra}x="{X(x):.1f}" y="{Y(r):.1f}" width="{CELL}" height="{CELL}" rx="5" fill="{fill}"/>'
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1520 212" role="img" aria-label="{word}, written with my contribution graph">',
         "<style>.m{animation:m 13s cubic-bezier(.65,0,.2,1) infinite both}@keyframes m{0%,14%{transform:translate(var(--x),var(--y));fill:var(--c)}"
         f"26%,88%{{transform:none;fill:{t['word']}}}98%,100%{{transform:translate(var(--x),var(--y));fill:var(--c)}}}}"
         ".f{opacity:0;animation:f 13s ease-in-out infinite both}@keyframes f{0%,14%{opacity:1}20%,92%{opacity:0}99%,100%{opacity:1}}"
         ".n{animation:n 13s ease-in-out infinite both}@keyframes n{0%,16%{opacity:0}26%,88%{opacity:1}96%,100%{opacity:0}}"
         "@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>"]
    s += [cell(x, r, t["empty"]) for x in range(COLS) for r in range(7)]
    for i, (x, r, l) in enumerate(active):
        delay = f"animation-delay:{x * .018:.2f}s"
        if i in pairs:
            tx, tr = goal[pairs[i]]
            s.append(cell(tx, tr, t["word"], f'class="m" style="--x:{(x - tx) * PITCH:.1f}px;--y:{(r - tr) * PITCH:.1f}px;--c:{t["levels"][l - 1]};{delay}" '))
        else:
            s.append(cell(x, r, t["levels"][l - 1], f'class="f" style="{delay}" '))
    s += [cell(*goal[j], t["word"], 'class="n" ') for j in range(len(goal)) if j not in pairs.values()]
    return "".join(s) + "</svg>\n"


if __name__ == "__main__":
    cfg = json.loads((HERE / "graph.json").read_text("utf-8"))
    html = Path(sys.argv[1]).read_text("utf-8") if len(sys.argv) > 1 else fetch(cfg["user"])
    active, goal = parse(html), spell(cfg["word"])
    OUT.mkdir(exist_ok=True)
    for theme in ("dark", "light"):
        (OUT / f"graph-{theme}.svg").write_text(draw(active, goal, cfg[theme], cfg["word"].upper()), encoding="utf-8", newline="\n")
    print(f"Drew {cfg['word']} from {len(active)} active days.")
