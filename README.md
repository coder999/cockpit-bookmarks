# cockpit-bookmarks

Add your own bookmarks to [Cockpit](https://cockpit-project.org/)'s side
navigation — each one gets its own entry in a new "Bookmarks" section, and
clicking it renders the target URL in an iframe right inside Cockpit,
rather than opening a new tab.

Cockpit has no built-in way to do this — its sidebar is built entirely
from installed "pages," not a configurable bookmark list. This is a tiny
generator that turns a JSON list of `{name, url}` pairs into a real,
minimal Cockpit plugin.

## Requirements

- Cockpit already installed and running
- Python 3 (no other dependencies)

## Quick start

```bash
cp bookmarks.example.json bookmarks.json
$EDITOR bookmarks.json          # add your own name/url pairs
python3 generate.py bookmarks.json
```

Reload Cockpit in your browser — you'll see a new "Bookmarks" section in
the side nav. `bookmarks.json` is git-ignored on purpose, so your own
config never ends up committed if you fork or edit in place.

By default this installs to `~/.local/share/cockpit/bookmarks/` — visible
only to you, no root needed, and Cockpit picks up changes on a browser
refresh. Two other install modes:

```bash
python3 generate.py bookmarks.json --target /some/other/path
sudo python3 generate.py bookmarks.json --system   # /usr/share/cockpit/bookmarks, all users
```

## Config format

`bookmarks.json` is a JSON array. Order in the file is the order they
appear in the nav.

```json
[
  { "name": "Example Dashboard", "url": "https://example.com" },
  { "name": "Docs",              "url": "https://example.org/docs" }
]
```

## Before you rely on this — iframe caveats

This works reliably for **sites you control**, since you can make sure
they don't send frame-blocking headers. It will **not** work for most
external sites: `X-Frame-Options` and CSP `frame-ancestors` are how sites
opt out of being embedded (anti-clickjacking protection), and that's the
target site's own choice — nothing this tool or Cockpit does can override
it. A blocked bookmark just renders a blank iframe, not an error you'll
necessarily notice right away.

If a site you're bookmarking sits behind its own auth (e.g. an SSO/access
gate), the login redirect happening inside an iframe is also worth testing
per-site — some identity providers handle that fine, some don't.

## License

MIT — see [LICENSE](LICENSE).
