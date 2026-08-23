#!/usr/bin/env python3
"""
cockpit-bookmarks — generate a Cockpit plugin that shows your own
bookmarks as their own section in Cockpit's side nav, each one rendering
its target URL in an iframe within the Cockpit app itself.

Usage:
    python3 generate.py bookmarks.json
    python3 generate.py bookmarks.json --target ~/.local/share/cockpit/bookmarks
    sudo python3 generate.py bookmarks.json --system

See bookmarks.example.json for the config format and README.md for the
full picture (including the iframe caveats worth knowing before you rely
on this for external sites).
"""
import argparse
import html
import json
import os
import re
import sys
from pathlib import Path

IFRAME_TEMPLATE = """<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>
  html, body {{ margin: 0; padding: 0; height: 100%; }}
  iframe {{ width: 100%; height: 100%; border: 0; display: block; }}
</style>
</head>
<body>
<iframe src="{src}" title="{title}"></iframe>
</body>
</html>
"""


def slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "bookmark"


def unique_slug(name: str, seen: set) -> str:
    base = slugify(name)
    slug = base
    n = 2
    while slug in seen:
        slug = f"{base}-{n}"
        n += 1
    seen.add(slug)
    return slug


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("config", help="Path to your bookmarks.json")
    parser.add_argument(
        "--target",
        help="Output directory (default: ~/.local/share/cockpit/bookmarks)",
    )
    parser.add_argument(
        "--system",
        action="store_true",
        help="Install system-wide to /usr/share/cockpit/bookmarks (requires root; visible to every user, not just you)",
    )
    args = parser.parse_args()

    if args.system:
        if os.geteuid() != 0:
            sys.exit("--system requires root — try: sudo python3 generate.py bookmarks.json --system")
        target = Path("/usr/share/cockpit/bookmarks")
    elif args.target:
        target = Path(args.target).expanduser()
    else:
        target = Path.home() / ".local/share/cockpit/bookmarks"

    try:
        bookmarks = json.loads(Path(args.config).read_text())
    except FileNotFoundError:
        sys.exit(f"Config file not found: {args.config}")
    except json.JSONDecodeError as e:
        sys.exit(f"Could not parse {args.config} as JSON: {e}")

    if not isinstance(bookmarks, list) or not bookmarks:
        sys.exit('bookmarks.json must be a non-empty JSON array of {"name": ..., "url": ...} objects')

    target.mkdir(parents=True, exist_ok=True)

    menu = {}
    seen_slugs: set = set()
    for i, entry in enumerate(bookmarks):
        if "name" not in entry or "url" not in entry:
            sys.exit(f'Entry {i} is missing "name" or "url": {entry}')
        name, url = entry["name"], entry["url"]
        slug = unique_slug(name, seen_slugs)

        menu[slug] = {"label": name, "order": (i + 1) * 10}

        html_out = IFRAME_TEMPLATE.format(
            title=html.escape(name),
            src=html.escape(url, quote=True),
        )
        (target / f"{slug}.html").write_text(html_out)

    manifest = {"version": 0, "name": "bookmarks", "menu": menu}
    (target / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")

    print(f"Installed {len(bookmarks)} bookmark(s) to {target}")
    if args.system:
        print("Run: sudo systemctl try-restart cockpit   (or just reload Cockpit in your browser)")
    else:
        print('Reload Cockpit in your browser — look for the new "Bookmarks" section in the side nav.')


if __name__ == "__main__":
    main()
