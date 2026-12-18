"""Refresh the live parts of profile.json: package versions and merged upstream pull requests.

    GITHUB_TOKEN=... python3 refresh.py

Writes profile.json only when something changed, and prints what did. Hand-written lines in
upstream.notes are kept; a newly merged pull request shows its title until it gets a note.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

PATH = Path(__file__).parent / "profile.json"


def get(url: str, token: str | None = None) -> dict:
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "profile-refresh"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def latest(reg: dict) -> str | None:
    if reg["type"] == "npm":
        return get(f'https://registry.npmjs.org/{reg["package"]}/latest')["version"]
    if reg["type"] == "pypi":
        return get(f'https://pypi.org/pypi/{reg["package"]}/json')["info"]["version"]
    return None


def merged_prs(author: str, token: str | None) -> list[tuple[str, str]]:
    """(owner/repo#n, title) for the author's merged PRs in repos they don't own, newest first."""
    q = urllib.parse.quote(f"author:{author} is:pr is:merged -user:{author}")
    items = get(f"https://api.github.com/search/issues?q={q}&sort=updated&order=desc&per_page=100", token)["items"]
    out = []
    for it in sorted(items, key=lambda i: i["closed_at"], reverse=True):
        repo = it["repository_url"].split("/repos/")[1]
        out.append((f'{repo}#{it["number"]}', it["title"]))
    return out


def main() -> int:
    data = json.loads(PATH.read_text())
    token = os.environ.get("GITHUB_TOKEN")
    changes = []

    for p in data["projects"]:
        reg = p["registry"]
        try:
            v = latest(reg)
        except Exception as e:  # a registry being down must not wipe a version
            print(f'{p["id"]}: version check failed ({e}); kept {reg.get("version")}', file=sys.stderr)
            continue
        if v and v != reg.get("version"):
            changes.append(f'{p["id"]} {reg.get("version")} -> {v}')
            reg["version"] = v

    up = data["upstream"]
    try:
        prs = merged_prs(up["author"], token)
    except Exception as e:
        print(f"upstream search failed ({e}); list kept", file=sys.stderr)
        prs = []
    if prs:
        found = [k for k, _ in prs]
        new = [k for k in found if k not in up["merged"]]
        if new:
            changes.append("new merges: " + ", ".join(new))
        for k, title in prs:
            if k not in up["notes"]:
                up["titles"][k] = title
        # Newest first; a PR the search no longer returns stays on the list.
        up["merged"] = found + [k for k in up["merged"] if k not in found]

    if changes:
        PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        print("\n".join(changes))
    else:
        print("no changes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
