#!/usr/bin/env python3
"""
cockpit-bookmarks — generate a Cockpit plugin that shows your own
bookmarks as their own section in Cockpit's side nav. Each entry opens
its target URL in a new tab.

(An earlier version of this tool rendered the target in an iframe inside
Cockpit itself. That doesn't work for anything behind an auth gate that
sends X-Frame-Options/CSP frame-ancestors on its login page — Cloudflare
Access does exactly this, and most SSO providers do too, as standard
anti-clickjacking hardening on login pages. There's no way around that
from this side. New-tab links work reliably regardless.)

Usage:
    python3 generate.py bookmarks.json
    python3 generate.py bookmarks.json --target ~/.local/share/cockpit/bookmarks
    sudo python3 generate.py bookmarks.json --system

See bookmarks.example.json for the config format and README.md for more.
"""
import argparse
import html
import json
import os
import re
import sys
from pathlib import Path

LINK_TEMPLATE = """<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>
  html, body {{
    margin: 0; padding: 0; height: 100%;
    display: flex; align-items: center; justify-content: center;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    background: #f0f0f0;
  }}
  a {{
    padding: 0.9em 1.6em;
    font-size: 1.1em;
    text-decoration: none;
    color: #fff;
    background: #0066cc;
    border-radius: 0.4em;
  }}
  a:hover {{ background: #0055aa; }}
</style>
</head>
<body>
<a href="{href}" target="_blank" rel="noopener noreferrer">Open {title} &#8599;</a>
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

        html_out = LINK_TEMPLATE.format(
            title=html.escape(name),
            href=html.escape(url, quote=True),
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
