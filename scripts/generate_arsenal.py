#!/usr/bin/env python3
"""Regenerate arsenal.svg from live GitHub data. Stdlib only.

Called nightly by .github/workflows to keep the arsenal card in lockstep
with the repos actually on the account. Design constants here must match
arsenal.svg exactly.
"""

import json
import os
import sys
import textwrap
import urllib.request

USER = "nvdlove"
MAX_REPOS = 4

W, H = 860, 358
PAD = 22
GAP = 20
CARD_W, CARD_H = 398, 132
ROWS_Y = (58, 206)
DESC_W = 48
DESC_LINES = 3

LANG_COLORS = {
    "Rust": "#dea584",
    "C++": "#f06292",
    "C#": "#5ec269",
    "Python": "#5a9fd4",
    "PowerShell": "#6fa8dc",
    "JavaScript": "#f0dc4e",
    "Node.js": "#8cc84b",
    "Lua": "#4aa3ff",
    "TypeScript": "#4f9cf5",
    "Go": "#5cc8e0",
}

FONT = "'Cascadia Mono','Cascadia Code',Consolas,'SF Mono',Menlo,'DejaVu Sans Mono','Liberation Mono',monospace"


def fetch_repos():
    url = "https://api.github.com/users/{}/repos?per_page=100&sort=pushed".format(USER)
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "{}-arsenal-generator".format(USER),
    })
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        raise SystemExit("arsenal: failed to fetch repos: {}".format(exc))


def wrap(text, width=DESC_W, lines=DESC_LINES):
    chunks = textwrap.wrap(text, width=width)[:lines]
    if not chunks:
        chunks = [""]
    joined = " ".join(chunks)
    if len(chunks) == lines and len(" ".join(textwrap.wrap(text, width=width))) < len(text):
        chunks[-1] = chunks[-1][: width - 1].rstrip() + "…"
        joined = " ".join(chunks)
    return chunks


def render(repos):
    today = "LIVE TELEMETRY"
    parts = []
    parts.append('<svg xmlns="http://www.w3.org/2000/svg" width="{}" height="{}" viewBox="0 0 {} {}" font-family="{}">'.format(W, H, W, H, FONT))
    parts.append('  <defs>')
    parts.append('    <pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#000000" opacity="0.28"/></pattern>')
    parts.append('    <radialGradient id="vig" cx="0.5" cy="0.42" r="0.85"><stop offset="0.55" stop-color="#07050c" stop-opacity="0"/><stop offset="1" stop-color="#07050c" stop-opacity="0.6"/></radialGradient>')
    parts.append('  </defs>')
    parts.append('  <rect width="{}" height="{}" fill="#07050c"/>'.format(W, H))
    parts.append('  <text x="22" y="34" fill="#ff3bd4" font-size="12" font-weight="bold">// ARSENAL</text>')
    parts.append('  <text x="838" y="34" fill="#6a607e" font-size="11" text-anchor="end">{}</text>'.format(today))

    for i, repo in enumerate(repos[:MAX_REPOS]):
        col = i % 2
        row = i // 2
        x = PAD + col * (CARD_W + GAP)
        y = ROWS_Y[row]
        name = repo.get("name", "?")
        lang = repo.get("language") or ""
        color = LANG_COLORS.get(lang, "#a79fb8")
        stars = repo.get("stargazers_count", 0)
        pushed = (repo.get("pushed_at") or "?")[:10]
        desc = (repo.get("description") or "no telemetry recorded.").strip()
        lines = wrap(desc)

        parts.append('  <g transform="translate({},{})">'.format(x, y))
        parts.append('    <rect width="{}" height="{}" fill="#0d0917" stroke="#221837" rx="6"/>'.format(CARD_W, CARD_H))
        parts.append('    <rect width="{}" height="2.5" fill="{}" rx="1"/>'.format(CARD_W, color))
        parts.append('    <rect x="14" y="26" width="2" height="26" fill="#ff3bd4"/>')
        parts.append('    <text x="30" y="47" fill="#f0ebf7" font-size="16" font-weight="bold" textLength="{:.0f}">{}</text>'.format(len(name) * 9.6, name))
        if stars > 0:
            parts.append('    <g fill="#f0ebf7" font-size="12">')
            parts.append('      <text x="378" y="44" text-anchor="end">★ {}</text>'.format(stars))
            parts.append('      <animate attributeName="opacity" values="1;0.5;1" dur="2.6s" begin="{:.1f}s" repeatCount="indefinite"/>'.format(0.6 * (i % 2)))
            parts.append('    </g>')
        ys = (70, 87.5, 105)
        for li, line in enumerate(lines):
            parts.append('    <text x="24" y="{}" fill="#b0a8c4" font-size="11" textLength="{:.0f}">{}</text>'.format(ys[li], len(line) * 7.5, line))
        if lang:
            parts.append('    <circle cx="26" cy="116" r="3" fill="{}"/>'.format(color))
            parts.append('    <text x="36" y="120" fill="#a79fb8" font-size="10">{}</text>'.format(lang))
        parts.append('    <text x="374" y="120" fill="#6a607e" font-size="10" text-anchor="end">pushed {}</text>'.format(pushed))
        parts.append('  </g>')

    parts.append('  <rect width="{}" height="{}" fill="url(#scan)" pointer-events="none"/>'.format(W, H))
    parts.append('  <rect width="{}" height="{}" fill="url(#vig)" pointer-events="none"/>'.format(W, H))
    parts.append('  <rect x="0.5" y="0.5" width="{}" height="{}" fill="none" stroke="#261b3b" rx="8"/>'.format(W - 1, H - 1))
    parts.append('</svg>')
    return "\n".join(parts) + "\n"


def main():
    repos = [r for r in fetch_repos() if not r.get("fork") and r.get("name") != USER]
    repos.sort(key=lambda r: (r.get("stargazers_count", 0), r.get("pushed_at") or ""), reverse=True)
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "arsenal.svg")
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(render(repos))
    print("arsenal: wrote {} ({} repos)".format(out, len(repos)))


if __name__ == "__main__":
    main()
