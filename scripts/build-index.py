#!/usr/bin/env python3
"""Build site/index.json (and site/index.html) from every apps/*/app.yml.

Each listing is fetched at its ref and what its own manifest says is embedded: name, colour,
icon (data URL), version, roles, platforms, and what its compose file asks of the machine."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib  # noqa: E402

SITE = lib.ROOT / "site"


def entry(listing, res):
    m = res["manifest"]
    a = dict(listing)
    a["path"] = listing.get("path", ".")
    a.setdefault("needs", [])
    a["commit"] = res["commit"]
    a["updated"] = res["date"]
    a["version"] = m["version"]
    a["color"] = m.get("launcher", {}).get("color")
    a["icon"] = lib.icon_data_url(res["dir"], m)
    a["roles"] = m["auth"]["roles"]
    a["presets"] = {k: v["name"] for k, v in (m["auth"].get("presets") or {}).items()}
    a["scopes"] = sorted(m["auth"]["roles"])
    a["platforms"] = lib.platforms(m)
    a["settings"] = [s["env"] for s in m.get("settings", [])]
    a["requests"] = [t for _, t in res["asks"]]
    a["mcp"] = bool(m.get("mcp"))
    return a


def main():
    apps = []
    for f in sorted((lib.ROOT / "apps").glob("*/app.yml")):
        listing = lib.load_listing(f)
        errs = lib.schema_errors(listing)
        if errs or f.parent.name != listing.get("id"):
            print(f"{f}: invalid listing: {errs or 'folder name != id'}", file=sys.stderr)
            return 1
        with lib.tmpdir() as work:
            res = lib.inspect(listing, work)
            for w in res["warnings"]:
                print(f"{listing['id']}: warning: {w}", file=sys.stderr)
            if res["problems"] or not res["manifest"]:
                print(f"{listing['id']}: " + "; ".join(res["problems"]), file=sys.stderr)
                return 1
            apps.append(entry(listing, res))
    SITE.mkdir(exist_ok=True)
    index = {"version": 1, "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "apps": apps}
    (SITE / "index.json").write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n")
    (SITE / "schema").mkdir(exist_ok=True)
    (SITE / "schema" / "app.schema.json").write_text(lib.APP_SCHEMA.read_text())
    (SITE / "index.html").write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>OwnWing Community apps</title>"
        "<style>body{margin:0;min-height:100vh;display:grid;place-content:center;background:#3667F6;color:#fff;"
        "font:500 18px/1.5 Geist,system-ui,sans-serif;padding:24px}main{max-width:34rem}h1{font:800 48px/1 Gabarito,system-ui,"
        "sans-serif;letter-spacing:-.035em;margin:0 0 16px}p{margin:0 0 12px}a{color:inherit}"
        ".b{display:inline-block;margin-top:12px;padding:13px 22px;border-radius:99px;background:#FFC83D;color:#14183D;"
        "font-weight:700;text-decoration:none}</style>"
        f'<main><h1>Community apps</h1><p>This address holds the list OwnWing reads (<a href="index.json">index.json</a>): '
        f'{len(apps)} app{"" if len(apps) == 1 else "s"}. The apps themselves, with pictures, are on ownwing.app.</p>'
        '<a class="b" href="https://ownwing.app/apps/">See the apps</a></main>\n'
    )
    print(f"wrote {SITE / 'index.json'}: {len(apps)} app(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
