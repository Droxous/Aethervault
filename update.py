#!/usr/bin/env python3
"""Collects the newest release of every plugin in plugins.txt into the one list that Dalamud reads."""
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).parent
NEWEST = "https://github.com/{}/releases/latest/download/"
SOURCE = NEWEST + "repo.json"
NEEDED = ("Name", "InternalName", "AssemblyVersion", "DalamudApiLevel", "DownloadLinkInstall", "DownloadLinkUpdate")
START, END = "<!-- plugins -->", "<!-- /plugins -->"


def sources(text):
    lines = (line.split("#")[0].strip() for line in text.splitlines())
    return [line for line in lines if line]


class Steps(urllib.request.HTTPRedirectHandler):
    """Remembers where a link led to."""

    def __init__(self):
        self.links = []

    def redirect_request(self, request, file, code, message, headers, link):
        self.links.append(link)
        return super().redirect_request(request, file, code, message, headers, link)


def download(name):
    steps = Steps()
    with urllib.request.build_opener(steps).open(SOURCE.format(name), timeout=30) as response:
        entries = json.loads(response.read().decode("utf-8-sig"))
    # the first step leads from the newest release to .../releases/download/<tag>/repo.json
    return pin(entries, name, steps.links[0].split("/releases/download/")[1].split("/")[0])


def pin(entries, name, tag):
    """Links to the release that is listed. Dalamud refuses to install when a link to the newest one already delivers the next version."""
    newest = NEWEST.format(name).lower()
    for entry in entries if isinstance(entries, list) else []:
        for key, link in entry.items():
            if key.startswith("DownloadLink") and isinstance(link, str) and link.lower().startswith(newest):
                entry[key] = f"https://github.com/{name}/releases/download/{tag}/{link[len(newest):]}"
    return entries


def check(entries):
    if not isinstance(entries, list) or not entries:
        raise ValueError("its repo.json lists no plugin")
    for entry in entries:
        missing = [key for key in NEEDED if not entry.get(key)]
        if missing:
            raise ValueError(f"its repo.json lacks {', '.join(missing)}")
    return entries


def collect(names, old, fetch=download):
    """A plugin that can't be read right now keeps its last entry, so that it doesn't vanish from the installer."""
    plugins, problems, seen = [], [], set()
    for name in names:
        try:
            entries = check(fetch(name))
            for entry in entries:
                entry["RepoUrl"] = f"https://github.com/{name}"
        except Exception as error:
            problems.append(f"{name}: {error}")
            entries = [x for x in old if x.get("RepoUrl", "").lower() == f"https://github.com/{name}".lower()]
        for entry in entries:
            if entry["InternalName"] in seen:
                problems.append(f"{name}: {entry['InternalName']} is already in the list")
                continue
            seen.add(entry["InternalName"])
            plugins.append(entry)
    return plugins, problems


def table(plugins):
    rows = ["| Plugin | Version | What it does |", "|---|---|---|"]
    for x in plugins:
        text = " ".join(x.get("Punchline", "").split()).replace("|", "\\|")
        rows.append(f"| [{x['Name']}]({x['RepoUrl']}) | {x['AssemblyVersion']} | {text} |")
    return "\n".join(rows)


def main():
    output, readme = ROOT / "repo.json", ROOT / "README.md"
    old = json.loads(output.read_text("utf-8")) if output.exists() else []
    plugins, problems = collect(sources((ROOT / "plugins.txt").read_text("utf-8")), old)
    for problem in problems:
        print(f"::warning::{problem}")
    if not plugins:
        sys.exit("No plugin could be read, so the list stays as it is.")

    output.write_text(json.dumps(plugins, indent=2, ensure_ascii=False) + "\n", "utf-8")
    before, rest = readme.read_text("utf-8").split(START, 1)
    after = rest.split(END, 1)[1]
    readme.write_text(f"{before}{START}\n{table(plugins)}\n{END}{after}", "utf-8")
    print("\n".join(f"{x['Name']} {x['AssemblyVersion']}" for x in plugins))


if __name__ == "__main__":
    main()
