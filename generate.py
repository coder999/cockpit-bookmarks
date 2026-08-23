#!/usr/bin/env python3
"""
cockpit-bookmarks — generate a Cockpit plugin that adds a single
"Bookmarks" entry to Cockpit's side nav. Clicking it shows every bookmark
from your config as a button that opens in a new tab.

(An earlier version of this tool rendered targets in an iframe inside
Cockpit itself. That doesn't work for anything behind an auth gate that
sends X-Frame-Options/CSP frame-ancestors on its login page — Cloudflare
Access does exactly this, and most SSO providers do too, as standard
anti-clickjacking hardening on login pages. There's no way around that
from this side. New-tab links work reliably regardless. A later version
gave each bookmark its own nav entry/page; this version consolidates
them all onto one page behind a single nav entry instead.)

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
import sys
from pathlib import Path

PAGE_TEMPLATE = """<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>Bookmarks</title>
<style>
  html, body {{
    margin: 0; padding: 2em;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    background: #f0f0f0;
  }}
  ul {{
    list-style: none;
    margin: 0; padding: 0;
    display: flex; flex-direction: column; gap: 0.75em;
    max-width: 24em;
  }}
  a {{
    display: block;
    padding: 0.9em 1.2em;
    font-size: 1.05em;
    text-decoration: none;
    color: #fff;
    background: #0066cc;
    border-radius: 0.4em;
  }}
  a:hover {{ background: #0055aa; }}
</style>
</head>
<body>
<ul>
{items}
</ul>
</body>
</html>
"""

ITEM_TEMPLATE = '  <li><a href="{href}" target="_blank" rel="noopener noreferrer">{title} &#8599;</a></li>'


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

    # Clear out any stale per-bookmark files from an older version of this
    # tool (it used to generate one HTML file per bookmark) so they don't
    # linger as dead files after switching to the single-page layout.
    for old in target.glob("*.html"):
        if old.name != "index.html":
            old.unlink()

    items = []
    for i, entry in enumerate(bookmarks):
        if "name" not in entry or "url" not in entry:
            sys.exit(f'Entry {i} is missing "name" or "url": {entry}')
        items.append(
            ITEM_TEMPLATE.format(
                title=html.escape(entry["name"]),
                href=html.escape(entry["url"], quote=True),
            )
        )

    page = PAGE_TEMPLATE.format(items="\n".join(items))
    (target / "index.html").write_text(page)

    manifest = {
        "version": 0,
        "name": "bookmarks",
        "menu": {"index": {"label": "Bookmarks", "order": 10}},
    }
    (target / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")

    print(f"Installed {len(bookmarks)} bookmark(s) to {target} (single page)")
    if args.system:
        print("Run: sudo systemctl try-restart cockpit   (or just reload Cockpit in your browser)")
    else:
        print('Reload Cockpit in your browser — look for the new "Bookmarks" entry in the side nav.')


if __name__ == "__main__":
    main()
