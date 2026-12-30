#!/usr/bin/env python3
"""Regenerate arsenal.svg — live repo telemetry board for github.com/nvdlove.

Stdlib only. Uses GITHUB_TOKEN when present (Actions provides one; locally optional).
If the API call fails the process exits non-zero and the committed SVG is left untouched.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

USER = "nvdlove"
MAX_REPOS = 4
OUT_PATH = Path(__file__).resolve().parent.parent / "arsenal.svg"

W = 860
H = 358
PAD = 22
GAP = 20
CARD_W = (W - 2 * PAD - GAP) // 2  # 398
CARD_H = 132
ROWS_Y = 58
DESC_W = 48
DESC_LINES = 3

BG = "#060608"
CARD_BG = "#0c0c10"
BORDER = "#1e1e24"
CARD_BORDER = "#1c1c23"
WHITE = "#ececf2"
MUTED = "#9a9aa6"
DIM = "#5e5e69"
RED = "#ff2f45"
CYAN = "#2df2ff"
BODY = "#a9a9b4"
FONT = "'Cascadia Mono','Cascadia Code',Consolas,'SF Mono',Menlo,'DejaVu Sans Mono','Liberation Mono',monospace"

LANG_COLORS = {
    "Rust": "#dea584",
    "C#": "#5ec269",
    "C++": "#f06292",
    "C": "#9aa0a6",
    "Python": "#5a9fd4",
    "JavaScript": "#f1e05a",
    "TypeScript": "#5b8fd6",
    "PowerShell": "#6fa8dc",
    "Node.js": "#8cc84b",
    "Lua": "#4aa3ff",
    "Go": "#00add8",
    "HTML": "#e34c26",
    "Shell": "#89e051",
}


def fetch_repos() -> list[dict]:
    url = f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner&sort=pushed"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "nvdlove-arsenal",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.load(resp)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:300]
        raise SystemExit(f"arsenal: github api error {exc.code}: {detail}")
    except urllib.error.URLError as exc:
        raise SystemExit(f"arsenal: network error: {exc.reason}")
    if not isinstance(data, list):
        raise SystemExit("arsenal: unexpected api payload")
    return data


def wrap(text: str, width: int = DESC_W, max_lines: int = DESC_LINES) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for word in words:
        while len(word) > width:
            if cur:
                lines.append(cur)
                cur = ""
            lines.append(word[:width])
            word = word[width:]
        cand = f"{cur} {word}".strip()
        if len(cand) <= width:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1][: width - 1].rstrip() + "…"
    return lines or ["—"]


def render(repos: list[dict]) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    out: list[str] = []
    out.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'role="img" aria-label="arsenal — live repository telemetry">'
    )
    out.append("  <title>arsenal // live telemetry</title>")
    out.append("  <defs>")
    out.append(
        f'    <pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse">'
        f'<rect width="4" height="1" fill="#ffffff" opacity="0.022"/></pattern>'
    )
    out.append("  </defs>")
    out.append(f'  <rect width="{W}" height="{H}" rx="12" fill="{BG}"/>')

    # header
    out.append(
        f'  <text x="{PAD}" y="32" font-family="{FONT}" font-size="14" font-weight="700" letter-spacing="1.5">'
        f'<tspan fill="{RED}">//</tspan><tspan fill="{WHITE}"> ARSENAL</tspan></text>'
    )
    out.append(
        f'  <circle cx="{W - PAD - 3}" cy="27" r="3" fill="{RED}">'
        f'<animate attributeName="opacity" values="1;0.2" keyTimes="0;0.5" dur="1.6s" '
        f'calcMode="discrete" repeatCount="indefinite"/></circle>'
    )
    out.append(
        f'  <text x="{W - PAD - 15}" y="31" text-anchor="end" font-family="{FONT}" font-size="11" '
        f'fill="{MUTED}" letter-spacing="1.2">LIVE TELEMETRY · {stamp}</text>'
    )
    out.append(f'  <line x1="{PAD}" y1="44" x2="{W - PAD}" y2="44" stroke="#191920" stroke-width="1"/>')

    for i, repo in enumerate(repos):
        col, row = i % 2, i // 2
        x = PAD + col * (CARD_W + GAP)
        y = ROWS_Y + row * (CARD_H + 16)
        name = repo.get("name") or "unnamed"
        if len(name) > 24:
            name = name[:23] + "…"
        desc = " ".join((repo.get("description") or "—").split())
        lang = repo.get("language") or "—"
        stars = int(repo.get("stargazers_count") or 0)
        dot = LANG_COLORS.get(lang, "#8b949e")
        pushed = (repo.get("pushed_at") or "")[:10] or "—"

        out.append(f'  <g transform="translate({x},{y})">')
        out.append(
            f'    <rect width="{CARD_W}" height="{CARD_H}" rx="10" fill="{CARD_BG}" '
            f'stroke="{CARD_BORDER}" stroke-width="1"/>'
        )
        # accent tick on top-left of card
        out.append(f'    <rect x="0" y="18" width="2" height="26" rx="1" fill="{RED}"/>')
        name_w = len(name) * 9.6
        out.append(
            f'    <text x="18" y="30" font-family="{FONT}" font-size="16" font-weight="700" '
            f'fill="{WHITE}" textLength="{name_w:.1f}" lengthAdjust="spacing">{escape(name)}</text>'
        )
        star_fill = RED if stars > 0 else DIM
        star_num = WHITE if stars > 0 else MUTED
        out.append(
            f'    <text x="{CARD_W - 18}" y="29" text-anchor="end" font-family="{FONT}" font-size="13" '
            f'font-weight="700"><tspan fill="{star_fill}">★</tspan>'
            f'<tspan fill="{star_num}"> {stars}</tspan></text>'
        )
        for li, line in enumerate(wrap(desc)):
            lw = len(line) * 7.5
            out.append(
                f'    <text x="18" y="{54 + li * 17.5:.1f}" font-family="{FONT}" font-size="12.5" '
                f'fill="{BODY}" textLength="{lw:.1f}" lengthAdjust="spacing">{escape(line)}</text>'
            )
        my = CARD_H - 16
        out.append(f'    <circle cx="22" cy="{my - 4}" r="4" fill="{dot}"/>')
        out.append(
            f'    <text x="33" y="{my}" font-family="{FONT}" font-size="12" fill="#d3d3dc" '
            f'letter-spacing="0.4">{escape(lang)}</text>'
        )
        out.append(
            f'    <text x="{CARD_W - 18}" y="{my}" text-anchor="end" font-family="{FONT}" font-size="11.5" '
            f'fill="{DIM}">{escape(pushed)}</text>'
        )
        out.append("  </g>")

    if not repos:
        out.append(
            f'  <text x="{W // 2}" y="{H // 2}" text-anchor="middle" font-family="{FONT}" '
            f'font-size="13" fill="{DIM}">no public nodes</text>'
        )

    out.append(f'  <rect width="{W}" height="{H}" fill="url(#scan)"/>')
    out.append(
        f'  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="11.5" fill="none" '
        f'stroke="{BORDER}" stroke-width="1"/>'
    )
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main() -> int:
    raw = fetch_repos()
    repos = [r for r in raw if not r.get("fork") and (r.get("name") or "").lower() != USER]
    repos.sort(key=lambda r: (int(r.get("stargazers_count") or 0), r.get("pushed_at") or ""), reverse=True)
    repos = repos[:MAX_REPOS]
    svg = render(repos)
    OUT_PATH.write_text(svg, encoding="utf-8", newline="\n")
    print(f"arsenal: wrote {OUT_PATH.name} ({len(svg)} bytes) with {len(repos)} repos")
    for r in repos:
        print(f"  - {r['name']} ★{r.get('stargazers_count', 0)} [{r.get('language') or '—'}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
