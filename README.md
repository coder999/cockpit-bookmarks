# cockpit-bookmarks

Add a single "Bookmarks" entry to [Cockpit](https://cockpit-project.org/)'s
side navigation. Clicking it shows every bookmark from your config as a
button, opening the target URL in a new tab.

Cockpit has no built-in way to do this — its sidebar is built entirely
from installed "pages," not a configurable bookmark list. This is a tiny
generator that turns a JSON list of `{name, url}` pairs into a real,
minimal Cockpit plugin.

(Two earlier versions of this tool worked differently. One rendered each
bookmark in an iframe *inside* Cockpit instead of opening a new tab —
doesn't work for anything behind an auth gate whose login page sends
`X-Frame-Options`/`frame-ancestors`, which Cloudflare Access does, and so
does most SSO, as standard clickjacking hardening. The other gave each
bookmark its own nav entry/page instead of one consolidated page. Both
were reasonable designs — this is just the version this tool settled on.)

## Requirements

- Cockpit already installed and running
- Python 3 (no other dependencies)

## Quick start

```bash
cp bookmarks.example.json bookmarks.json
$EDITOR bookmarks.json          # add your own name/url pairs
python3 generate.py bookmarks.json
```

Reload Cockpit in your browser — you'll see a new "Bookmarks" entry in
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

## License

MIT — see [LICENSE](LICENSE).
