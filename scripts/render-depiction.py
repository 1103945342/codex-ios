#!/usr/bin/env python3
"""Render the Sileo depiction, changelog included, from the repository's releases.

`docs/depiction.json` carries the Details tab and `@REPOSITORY@` placeholders.
The Changelog tab is built here from the GitHub releases themselves, so the
page Sileo opens shows every published version with the notes that release was
published with — nothing to keep in sync by hand.

Usage: render-depiction.py --releases <json> --repository <owner/name>
                            [--template docs/depiction.json]

<json> is what `gh api repos/<owner>/<name>/releases?per_page=100` answers.
"""
import argparse
import json
import re
import sys
from pathlib import Path

# A release whose tag carries one of these is not what a package manager calls
# stable, and the package repository ignores it too.
UNSTABLE = re.compile(r"alpha|beta|rc|preview|dev|nightly", re.IGNORECASE)


def changelog_entries(releases):
    entries = []
    for release in releases:
        if release.get("draft") or release.get("prerelease"):
            continue
        tag = release.get("tag_name") or ""
        if not tag or UNSTABLE.search(tag):
            continue
        body = (release.get("body") or "").strip()
        published = (release.get("published_at") or "")[:10]
        if not body:
            continue
        label = release.get("name") or f"codex {tag}"
        entries.append(
            {
                "class": "DepictionLayerView",
                "views": [
                    {
                        "class": "DepictionLabelView",
                        "text": label,
                        "fontWeight": "bold",
                        "fontSize": 16,
                    },
                    {
                        "class": "DepictionLabelView",
                        "text": published,
                        "fontWeight": "semibold",
                        "fontSize": 16,
                        "textColor": "#696969",
                        "alignment": 2,
                    },
                ],
            }
        )
        entries.append(
            {
                "class": "DepictionMarkdownView",
                "markdown": body,
            }
        )
        entries.append({"class": "DepictionSeparatorView"})
    return entries


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--releases", required=True)
    parser.add_argument("--repository", required=True)
    parser.add_argument(
        "--template", default=str(Path(__file__).resolve().parent.parent / "docs/depiction.json")
    )
    options = parser.parse_args(argv[1:])

    template = Path(options.template).read_text()
    template = template.replace("@REPOSITORY@", options.repository)
    depiction = json.loads(template)

    releases = json.loads(Path(options.releases).read_text())
    entries = changelog_entries(releases)
    if entries:
        depiction["tabs"].append(
            {
                "class": "DepictionStackView",
                "tabname": "Changelog",
                "views": entries,
            }
        )

    json.dump(depiction, sys.stdout, indent=4, ensure_ascii=False)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
