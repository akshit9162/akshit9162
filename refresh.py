"""Refresh the live parts of profile.json: package versions, merged upstream pull requests
and the "recently shipped" list (releases and merges, newest five).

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


def merged_prs(author: str, token: str | None) -> list[tuple[str, str, str]]:
    """(owner/repo#n, title, merge date) for the author's merged PRs in repos they don't own, newest first."""
    q = urllib.parse.quote(f"author:{author} is:pr is:merged -user:{author}")
    items = get(f"https://api.github.com/search/issues?q={q}&sort=updated&order=desc&per_page=100", token)["items"]
    out = []
    for it in sorted(items, key=lambda i: i["closed_at"], reverse=True):
        repo = it["repository_url"].split("/repos/")[1]
        out.append((f'{repo}#{it["number"]}', it["title"], it["closed_at"][:10]))
    return out


def project_releases(p: dict, token: str | None) -> list[dict]:
    """Releases of one project: GitHub releases with their titles, else npm publish dates."""
    name = p["name"]
    rels = get(f'https://api.github.com/repos/{p["repo"]}/releases?per_page=5', token)
    if rels:
        out = []
        for r in rels:
            title = (r["name"] or r["tag_name"]).strip()
            if title.lower().startswith("v"):
                title = title[1:]
            if not title.lower().startswith(name.lower()):
                title = f"{name} {title}"
            out.append({"date": r["published_at"][:10], "text": title, "where": p["repo"], "url": r["html_url"]})
        return out
    reg = p["registry"]
    if reg["type"] == "npm":
        times = get(f'https://registry.npmjs.org/{reg["package"]}')["time"]
        return [{"date": t[:10], "text": f"{name} {v} on npm", "where": p["repo"],
                 "url": f'https://www.npmjs.com/package/{reg["package"]}/v/{v}'}
                for v, t in times.items() if v not in ("created", "modified") and "-" not in v]
    return []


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

    shipped = []
    for p in data["projects"]:
        try:
            shipped += project_releases(p, token)
        except Exception as e:
            print(f'{p["id"]}: release check failed ({e})', file=sys.stderr)

    up = data["upstream"]
    try:
        prs = merged_prs(up["author"], token)
    except Exception as e:
        print(f"upstream search failed ({e}); list kept", file=sys.stderr)
        prs = []
    if prs:
        found = [k for k, _, _ in prs]
        new = [k for k in found if k not in up["merged"]]
        if new:
            changes.append("new merges: " + ", ".join(new))
        for k, title, date in prs:
            if k not in up["notes"]:
                up["titles"][k] = title
            repo, num = k.split("#")
            note = up["notes"].get(k) or title
            shipped.append({"date": date, "text": note[0].upper() + note[1:] if not note.startswith("`") else note,
                            "where": repo, "url": f"https://github.com/{repo}/pull/{num}"})
        # Newest first; a PR the search no longer returns stays on the list.
        up["merged"] = found + [k for k in up["merged"] if k not in found]

    if shipped:  # only replace the list when the sources answered
        # newest first; one entry per repo per day, so a burst of patch releases shows once
        seen, recent = set(), []
        for e in sorted(shipped, key=lambda e: (e["date"], e["text"]), reverse=True):
            if (e["where"], e["date"]) not in seen:
                seen.add((e["where"], e["date"]))
                recent.append(e)
        recent = recent[:5]
        if recent != data.get("shipped"):
            changes.append("recently shipped: " + "; ".join(f'{e["date"]} {e["text"]}' for e in recent))
            data["shipped"] = recent

    if changes:
        PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        print("\n".join(changes))
    else:
        print("no changes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
