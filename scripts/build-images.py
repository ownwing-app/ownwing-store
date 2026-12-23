#!/usr/bin/env python3
"""Build the images of checked listings: build-images.py apps/<id>/app.yml [...] --workdir DIR --ownwing DIR [--summary FILE]

--workdir is the one validate.py filled (DIR/<id>/ holds the repository at `ref`); --ownwing is a
clone of OwnWing. Each app is placed at extensions/<id> in that clone, the way `./ownwing ext add`
places it on a server (a listing that lives in the OwnWing repository too), because its build reads
OwnWing's packages/sdk. Exits 1 when an app's images don't build."""
import argparse
import json
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib  # noqa: E402


def place(listing, checkout, ownwing):
    """The listed commit's extension folder, without its .git, at extensions/<id>."""
    dest = ownwing / "extensions" / listing["id"]
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    path = listing.get("path", ".")
    tar = subprocess.run(["git", "archive", "HEAD" if path == "." else f"HEAD:{path}"], cwd=checkout, check=True, stdout=subprocess.PIPE)
    subprocess.run(["tar", "-x", "-C", str(dest)], input=tar.stdout, check=True)
    return dest


def build(listing, checkout, ownwing, log):
    """Build one app's images, its output in the file `log`; returns how many. `docker compose build` grants itself every path a
    compose file names, so Compose only writes the plan and bake builds it, allowed to read the
    OwnWing clone and nothing else of this machine."""
    dest = place(listing, checkout, ownwing)
    cf = lib.compose_file(dest)
    plan = subprocess.run(["docker", "compose", "-f", str(cf), "build", "--print"], cwd=dest, check=True, stdout=subprocess.PIPE, stderr=log).stdout
    targets = json.loads(plan or b"{}").get("target") or {}
    if targets:
        # cwd matters: bake may always read the folder it runs in
        subprocess.run(["docker", "buildx", "bake", "--progress", "plain", "--allow", f"fs.read={ownwing}", "-f", "-"], cwd=ownwing, input=plan, check=True, stdout=log, stderr=log)
    return len(targets)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("listings", nargs="+")
    p.add_argument("--workdir", type=Path, required=True)
    p.add_argument("--ownwing", type=Path, required=True)
    p.add_argument("--summary", type=Path)
    a = p.parse_args()
    ownwing = a.ownwing.resolve()
    lines, failed = [], False

    def attempt(listing):
        with open(a.workdir / f"{listing['id']}.log", "wb") as log:
            try:
                return build(listing, a.workdir / listing["id"], ownwing, log), None
            except (subprocess.CalledProcessError, OSError, ValueError) as e:
                return 0, e

    listings = [lib.load_listing(f) for f in a.listings]
    # two at a time: what a small runner carries
    with ThreadPoolExecutor(2) as pool:
        for f, listing, (n, error) in zip(a.listings, listings, pool.map(attempt, listings)):
            app = listing["id"]
            print(f"::group::{app}", flush=True)
            print((a.workdir / f"{app}.log").read_text(errors="replace"), flush=True)
            print("::endgroup::", flush=True)
            if error:
                failed = True
                lines.append(f"- FAIL: `{app}`: **its images do not build** (the log is in the job, under \"Build the images\")")
                print(f"::error file={f}::{app}: its images do not build", flush=True)
                print(error, flush=True)
            else:
                lines.append(f"- `{app}`: " + (f"{n} image{'s' * (n > 1)} built" if n else "nothing to build (ready-made images only)"))
                print(lines[-1], flush=True)
            if a.summary:
                a.summary.write_text("\n".join(lines) + "\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
