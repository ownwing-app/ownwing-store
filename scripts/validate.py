#!/usr/bin/env python3
"""Validate Community apps listings: validate.py apps/<id>/app.yml [...] [--summary FILE] [--workdir DIR]

--workdir keeps each fetched checkout in DIR/<id>/ (CI builds the images from there).

Checks the listing against schema/app.schema.json, fetches the extension at `ref`, validates its
manifest against OwnWing's schema, the licence, and what its compose file asks of the machine.
Prints a Markdown summary of what the app asks for; exits 1 on any problem."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib  # noqa: E402


def summarize(listing, res, problems):
    m = res["manifest"] or {}
    L = [f"### {listing.get('name', listing.get('id'))} (`{listing.get('id')}`)", ""]
    L.append(f"- Source: {listing.get('repo')} at `{res['commit'][:12]}`, path `{listing.get('path', '.')}`")
    L.append(f"- Licence: {listing.get('license')}; version {m.get('version', '?')}; author {listing.get('author', {}).get('name', '?')}")
    L.append(f"- Draws its screens on: {', '.join(lib.platforms(m)) or 'the web only (its own pages)'}")
    L += ["", "**Asks of OwnWing**", ""]
    roles = (m.get("auth") or {}).get("roles") or {}
    L += [f"- role `{k}`: {v}" for k, v in roles.items()] or ["- (none)"]
    if (m.get("auth") or {}).get("adminOnly"):
        L.append(f"- admin-only roles: {', '.join(m['auth']['adminOnly'])}")
    if m.get("storage"):
        L.append(f"- a folder per person in their drive: `{m['storage'].get('perPerson')}`")
    if m.get("mcp"):
        L.append("- an MCP server for coding agents")
    L += ["", "**Asks of the machine**", ""]
    bad = [a for a in res["asks"] if a[0]]
    L += [("- **" + t + "**") if n else ("- " + t) for n, t in res["asks"]] or ["- (nothing)"]
    if not bad:
        L.append("- nothing beyond its own containers and the install's data folders")
    if m.get("settings"):
        L += ["", "**Settings (in .env)**", ""] + [f"- `{s['env']}`{'' if s.get('optional') else ' (required)'}: {s['label']}" for s in m["settings"]]
    if res["warnings"]:
        L += ["", "**Warnings**", ""] + [f"- {w}" for w in res["warnings"]]
    L += ["", "**Result**", ""]
    L += [f"- FAIL: {p}" for p in problems] if problems else ["- OK"]
    return "\n".join(L) + "\n"


def main(argv):
    args = argv[1:]
    out = None
    if "--summary" in args:
        i = args.index("--summary")
        out = args[i + 1]
        del args[i:i + 2]
    workdir = None
    if "--workdir" in args:
        i = args.index("--workdir")
        workdir = Path(args[i + 1])
        del args[i:i + 2]
    if not args:
        print(__doc__, file=sys.stderr)
        return 2
    failed, md = False, []
    for a in args:
        p = Path(a)
        try:
            listing = lib.load_listing(p)
            errs = lib.schema_errors(listing)
            if not errs and p.parent.name != listing["id"]:
                errs.append(f"the folder apps/{p.parent.name}/ must be named after the id {listing['id']!r}")
            if errs:
                md.append(f"### {a}\n\n" + "\n".join(f"- FAIL: {e}" for e in errs) + "\n")
                failed = True
                continue
            with lib.tmpdir() as tmp:
                work = tmp
                if workdir:
                    work = workdir / listing["id"]
                    work.mkdir(parents=True, exist_ok=True)
                res = lib.inspect(listing, work)
                md.append(summarize(listing, res, res["problems"]))
                failed |= bool(res["problems"])
        except lib.Problem as e:
            md.append(f"### {a}\n\n- FAIL: {e}\n")
            failed = True
    text = "\n".join(md)
    print(text)
    if out:
        Path(out).write_text(text)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
