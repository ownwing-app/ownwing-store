# OwnWing Store

Community apps for [OwnWing](https://github.com/anasdorbani/ownwing), your agentic private cloud.

People build their own apps for OwnWing (recipes, chores, a budget, a reading list), mostly with
their coding agent. The Store is where they share them. Anyone can find one and add it to their own
server in one command.

**Browse the catalog: https://ownwing.app/apps/**

## Install an app

On your OwnWing server:

```sh
./ownwing ext search recipes     # find one
./ownwing ext info links         # what it is, what it asks for, its licence and source
./ownwing ext add links          # install it
```

`ext add` shows what the app asks of your machine and of OwnWing ID, and asks before it changes
anything. Its screens then appear on the web, iPhone and Android with no app update. Its source is
in `extensions/<id>/`, yours to read and edit; `./ownwing ext update <id>` moves to a newer listing
and refuses to overwrite your edits. Or tell your agent: *add Links from the OwnWing Store*.

## List yours

```sh
./ownwing ext publish extensions/<id>
```

opens a pull request here with your `apps/<id>/app.yml`, or write the file yourself and open the
pull request by hand. [CONTRIBUTING.md](CONTRIBUTING.md) has the file format and the checklist.

A listing is one small file naming your public repository and an exact commit:

```yaml
id: links
name: Links
summary: Bookmarks for the household, and your own
description: |
  ...
repo: https://github.com/anasdorbani/ownwing
ref: 8fe287c8f896304a56d1f342114d9f8238728cca
path: extensions/example
author: { name: OwnWing, github: anasdorbani }
license: MIT
categories: [productivity]
```

## Review

A bot checks every pull request: the listing's schema, the manifest, the licence, what the compose
file asks for (published ports and privileged containers fail; the Docker socket, host mounts and
GPU must be declared in `needs` and are shown in red), and that the images build. It posts a summary
of what the app asks for. A maintainer reads it and merges. Apps are pinned to a commit, so what was
reviewed is what installs.

## Privacy

No tracking, no accounts, no download counts. The catalog is a static file
(`https://anasdorbani.github.io/ownwing-store/index.json`) that your OwnWing fetches and caches for
an hour. Installing is a `git clone` of the app's public repository. The Store never learns who
installs what. Every app runs on your server, keeps its data in your data folder and signs in with
your OwnWing ID.

## Apps

| App | What | Source |
|---|---|---|
| Links | Bookmarks for the household, and your own | [OwnWing repository](https://github.com/anasdorbani/ownwing/tree/main/extensions/example) |

The table is kept by hand; the catalog on ownwing.app is the full list.

## About the Links listing

Links lives in the OwnWing repository (`extensions/example`). That repository is republished with a
fresh history at launch, so the listing's `ref` stops existing and is bumped to the new commit
then. Until then, `validate.py` and `build-index.py` fall back to the head of OwnWing's `main` for
that repository only (with a warning) so the index keeps building.

## For maintainers

```sh
pip install pyyaml jsonschema
python3 scripts/validate.py apps/<id>/app.yml     # what CI runs on a pull request
python3 scripts/build-index.py                    # writes site/index.json and site/index.html
```

On every push to `main` (and nightly) the `publish` workflow builds the index and deploys `site/` to
GitHub Pages. The index format is `{"version": 1, "generated": ..., "apps": [...]}`; each app holds
the listing plus what was read from its manifest: `version`, `color`, `icon` (a data URL), `roles`,
`scopes`, `platforms`, `requests` and `updated`.

MIT licensed. See [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
