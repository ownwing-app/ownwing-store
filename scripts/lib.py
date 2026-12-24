"""Shared helpers for validate.py and build-index.py (python3 + PyYAML + jsonschema only)."""
import base64
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parent.parent
APP_SCHEMA = ROOT / "schema" / "app.schema.json"
OWNWING_REPO = "https://github.com/ownwing-app/ownwing"
MANIFEST_SCHEMA_URL = (
    "https://raw.githubusercontent.com/ownwing-app/ownwing/main/extensions/schema/ownwing-extension.schema.json"
)
COMPOSE_NAMES = ("compose.yaml", "compose.yml", "docker-compose.yaml", "docker-compose.yml")
# the stack's own folders: what OwnWing creates for every extension, not a host path of the author's
STACK_MOUNTS = re.compile(r"^\$\{(OWNWING_DATA|OWNWING_USERS)(:-[^}]*)?\}(/|$)")


class Problem(Exception):
    pass


def load_listing(path):
    path = Path(path)
    try:
        data = yaml.safe_load(path.read_text())
    except (OSError, yaml.YAMLError) as e:
        raise Problem(f"{path}: cannot read as YAML: {e}")
    if not isinstance(data, dict):
        raise Problem(f"{path}: must be a YAML mapping")
    return data


def schema_errors(data):
    schema = json.loads(APP_SCHEMA.read_text())
    v = jsonschema.Draft202012Validator(schema)
    return [
        (".".join(str(p) for p in e.absolute_path) or "(listing)") + ": " + e.message
        for e in sorted(v.iter_errors(data), key=lambda e: list(map(str, e.absolute_path)))
    ]


def _git(cwd, *args):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True)


def fetch(listing, dest):
    """Shallow-fetch listing['repo'] at listing['ref'] into dest. Returns (commit, iso date, warnings).

    The OwnWing repository is republished with a fresh history at launch, so a ref there that no
    longer exists falls back to the head of main with a warning (the listing is bumped afterwards)."""
    warnings = []
    _git(dest, "init", "-q")
    _git(dest, "remote", "add", "origin", listing["repo"])
    r = _git(dest, "fetch", "-q", "--depth", "1", "origin", listing["ref"])
    ref = listing["ref"]
    if r.returncode != 0:
        if listing["repo"].rstrip("/") == OWNWING_REPO:
            warnings.append(
                f"ref {ref[:12]} is not in {OWNWING_REPO} any more (its history is republished at launch); "
                "checked its main instead. The listing's ref must be bumped."
            )
            ref = "main"
            r = _git(dest, "fetch", "-q", "--depth", "1", "origin", ref)
        if r.returncode != 0:
            raise Problem(f"cannot fetch {listing['repo']} at {listing['ref']}: {r.stderr.strip()}")
    r = _git(dest, "checkout", "-q", "FETCH_HEAD")
    if r.returncode != 0:
        raise Problem(f"cannot check out {ref}: {r.stderr.strip()}")
    commit = _git(dest, "rev-parse", "HEAD").stdout.strip()
    date = _git(dest, "log", "-1", "--format=%cI").stdout.strip()
    return commit, date, warnings


def ext_dir(checkout, listing):
    path = listing.get("path", ".")
    d = (Path(checkout) / path).resolve()
    if not str(d).startswith(str(Path(checkout).resolve())):
        raise Problem(f"path {path} leaves the repository")
    if not d.is_dir():
        raise Problem(f"path {path} is not a folder in the repository")
    return d


def manifest_schema():
    local = os.environ.get("OWNWING_MANIFEST_SCHEMA")
    if local:
        return json.loads(Path(local).read_text())
    req = urllib.request.Request(MANIFEST_SCHEMA_URL, headers={"User-Agent": "ownwing-store"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def read_manifest(d, listing, problems):
    f = d / "ownwing-extension.json"
    if not f.is_file():
        problems.append(f"{listing.get('path', '.')}/ownwing-extension.json is missing")
        return None
    try:
        m = json.loads(f.read_text())
    except ValueError as e:
        problems.append(f"ownwing-extension.json is not valid JSON: {e}")
        return None
    v = jsonschema.Draft202012Validator(manifest_schema())
    for e in sorted(v.iter_errors(m), key=lambda e: list(map(str, e.absolute_path))):
        problems.append("ownwing-extension.json " + (".".join(str(p) for p in e.absolute_path) or "(root)") + ": " + e.message)
    if m.get("id") != listing.get("id"):
        problems.append(f"manifest id {m.get('id')!r} must equal the listing id {listing.get('id')!r}")
    icon = m.get("launcher", {}).get("icon", "icon.svg")
    if not (d / icon).is_file():
        problems.append(f"launcher icon {icon} is missing")
    return m


def find_license(checkout, d):
    for base in (d, Path(checkout)):
        for p in sorted(base.iterdir()):
            if p.is_file() and re.match(r"^(LICENSE|LICENCE|COPYING|UNLICENSE)([.-].*)?$", p.name, re.I):
                return p
    return None


LICENSE_WORDS = {
    "MIT": "permission is hereby granted, free of charge",
    "Apache-2.0": "apache license",
    "BSD-2-Clause": "redistribution and use in source and binary forms",
    "BSD-3-Clause": "redistribution and use in source and binary forms",
    "ISC": "permission to use, copy, modify",
    "MPL-2.0": "mozilla public license",
    "Unlicense": "unlicense",
}


def check_license(checkout, d, listing, problems, warnings):
    lic = find_license(checkout, d)
    if not lic:
        problems.append("no LICENSE file in the extension's folder or the repository root")
        return
    spdx = listing.get("license", "")
    text = lic.read_text(errors="replace").lower()
    words = LICENSE_WORDS.get(spdx)
    if spdx.startswith(("GPL", "LGPL", "AGPL")):
        words = {"GPL": "gnu general public license", "LGP": "gnu lesser general public license", "AGP": "gnu affero general public license"}[spdx[:3]]
    if words and words not in text:
        warnings.append(f"{lic.name} does not look like {spdx}: a maintainer will check it")


def compose_file(d):
    for n in COMPOSE_NAMES:
        if (d / n).is_file():
            return d / n
    return None


def _src(vol):
    if isinstance(vol, dict):
        return vol.get("type"), str(vol.get("source", ""))
    # short syntax src:dst[:mode]; a ${VAR:-default} in src holds colons of its own
    text, depth, parts, cur = str(vol), 0, [], ""
    for i, ch in enumerate(text):
        if text[i:i + 2] == "${":
            depth += 1
        elif ch == "}" and depth:
            depth -= 1
        if ch == ":" and not depth:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    parts.append(cur)
    return None, parts[0] if len(parts) > 1 else ""


def scan_compose(cf):
    """What the compose file asks of the machine: [(need, text)], where need is a needs[] value,
    'ports' or 'privileged' (never allowed), or None (information only)."""
    try:
        data = yaml.safe_load(cf.read_text()) or {}
    except yaml.YAMLError as e:
        raise Problem(f"{cf.name} is not valid YAML: {e}")
    out = []
    for name, svc in (data.get("services") or {}).items():
        svc = svc or {}
        out.append((None, f"`{name}`: " + ("built from its own Dockerfile" if "build" in svc else f"image `{svc.get('image', '?')}`")))
        if svc.get("privileged") in (True, "true"):
            out.append(("privileged", f"`{name}` is privileged: full control of the machine"))
        if svc.get("ports"):
            out.append(("ports", f"`{name}` publishes host ports ({', '.join(map(str, svc['ports']))}); an extension is reached through the proxy"))
        if svc.get("network_mode") == "host":
            out.append(("privileged", f"`{name}` uses the host's network"))
        if svc.get("pid") == "host":
            out.append(("privileged", f"`{name}` shares the host's process namespace"))
        for vol in svc.get("volumes") or []:
            kind, src = _src(vol)
            if "docker.sock" in src:
                out.append(("docker-socket", f"`{name}` mounts the Docker socket (`{src}`): full control of the machine"))
            elif STACK_MOUNTS.match(src):
                out.append((None, f"`{name}` mounts `{src}` (the install's own data folder)"))
            elif kind == "bind" or src.startswith(("/", ".", "~", "$")):
                if src.startswith("./") or src == ".":
                    out.append((None, f"`{name}` mounts its own folder `{src}`"))
                else:
                    out.append(("host-mounts", f"`{name}` mounts a host path `{src}`"))
        for dev in svc.get("devices") or []:
            gpu = re.search(r"nvidia|/dev/dri|kfd", str(dev))
            out.append(("gpu" if gpu else "host-mounts", f"`{name}` uses device `{dev}`"))
        res = ((svc.get("deploy") or {}).get("resources") or {}).get("reservations") or {}
        if res.get("devices"):
            out.append(("gpu", f"`{name}` reserves a device (GPU)"))
        if svc.get("cap_add"):
            out.append((None, f"`{name}` adds capabilities: {', '.join(svc['cap_add'])}"))
    return out


def asks_problems(asks, needs):
    problems = []
    declared = set(needs or [])
    seen = set()
    for need, text in asks:
        if need in ("ports", "privileged"):
            problems.append(text + " (not allowed in Community apps)")
        elif need and need not in declared:
            problems.append(f"{text}, but `needs` does not list `{need}`")
        if need:
            seen.add(need)
    for n in sorted(declared - seen):
        problems.append(f"`needs` lists `{n}`, but the compose file does not ask for it")
    return problems


def platforms(m):
    p = []
    if m.get("ui"):
        p += ["web", "iphone", "android"]
    if m.get("ios") and "iphone" not in p:
        p.append("iphone")
    return p


def icon_data_url(d, m):
    f = d / m.get("launcher", {}).get("icon", "icon.svg")
    if not f.is_file():
        return None
    return "data:image/svg+xml;base64," + base64.b64encode(f.read_bytes()).decode()


def inspect(listing, work):
    """Fetch and read one listing; returns dict(commit, date, manifest, asks, problems, warnings, dir)."""
    problems, warnings = [], []
    commit, date, w = fetch(listing, work)
    warnings += w
    d = ext_dir(work, listing)
    m = read_manifest(d, listing, problems)
    check_license(work, d, listing, problems, warnings)
    cf = compose_file(d)
    asks = []
    if not cf:
        problems.append("no compose.yaml in the extension's folder")
    else:
        asks = scan_compose(cf)
        problems += asks_problems(asks, listing.get("needs"))
        if m:
            svc = m.get("service", "").split(":")[0]
            names = list((yaml.safe_load(cf.read_text()) or {}).get("services") or {})
            if svc and svc not in names:
                problems.append(f"manifest service {svc!r} is not a service in {cf.name}")
    check_presentation(d, problems, warnings)
    return dict(commit=commit, date=date, manifest=m, asks=asks, problems=problems, warnings=warnings, dir=d, compose=cf)


def check_presentation(d, problems, warnings):
    """The app's presentation travels with it: store/listing.json and its pictures, at the listed commit (OwnWing's
    tools/agent/design/community-apps.md § The listing; its ownwing-app-listing skill makes them, ownwing.app shows them)."""
    f = d / "store" / "listing.json"
    if not f.is_file():
        warnings.append("no store/listing.json: its page will have no feature graphic, screenshots or what's new")
        return
    try:
        listing = json.loads(f.read_text())
    except ValueError as e:
        problems.append(f"store/listing.json is not valid JSON: {e}")
        return
    shots = listing.get("screenshots") if isinstance(listing, dict) else None
    if not isinstance(shots, list) or not 4 <= len(shots) <= 8:
        problems.append("store/listing.json: 4 to 8 screenshots")
        return
    names = [f"feature-{t}.webp" for t in ("light", "dark")] + [f"shot-{i}-{t}.webp" for i in range(1, len(shots) + 1) for t in ("light", "dark")]
    for n in names:
        p = d / "store" / n
        if not p.is_file():
            problems.append(f"store/{n} is missing (make the pictures again)")
        elif p.read_bytes()[8:12] != b"WEBP" or p.stat().st_size > 1_500_000:
            problems.append(f"store/{n}: a WebP picture of at most 1.5 MB")


def tmpdir():
    return tempfile.TemporaryDirectory(prefix="ownwing-store-")
