<p align="center">
  <a href="https://ownwing.app/apps/"><img src="art/banner.png" alt="OwnWing Community apps: built by people and their agents, for a home of their own" width="820"></a>
</p>

<p align="center">
  <a href="https://ownwing.app/apps/">Browse the apps</a> ·
  <a href="CONTRIBUTING.md">Publish yours</a> ·
  <a href="https://github.com/ownwing-app/ownwing">OwnWing</a> ·
  <a href="https://discord.gg/jek3qUzUzv">Discord</a>
</p>

Every home is missing some small app: recipes, chores, a budget, a reading list. People build theirs for
[OwnWing](https://github.com/ownwing-app/ownwing), mostly with a coding agent, and share it here. Anyone
can add it to their own server in one command.

## Apps

| | App | What it does | Source |
|---|---|---|---|
| <img src="https://raw.githubusercontent.com/ownwing-app/ownwing-nutrition/main/icon.svg" width="44" alt=""> | [**Nutrition**](https://ownwing.app/apps/nutrition/) | Track food, calories and nutrients privately, with a coach that adapts | [ownwing-nutrition](https://github.com/ownwing-app/ownwing-nutrition) |
| <img src="https://raw.githubusercontent.com/ownwing-app/ownwing/main/extensions/pomodoro/icon.svg" width="44" alt=""> | [**Pomodoro**](https://ownwing.app/apps/pomodoro/) | A focus timer with tasks, goals and stats, on every device | [ownwing](https://github.com/ownwing-app/ownwing/tree/main/extensions/pomodoro) |

The table is kept by hand; [ownwing.app/apps](https://ownwing.app/apps/) is the full list, with pictures.

## Add an app

On the machine that runs your OwnWing:

```sh
./ownwing ext search food        # find one
./ownwing ext info nutrition     # what it is, what it asks for, its licence and source
./ownwing ext add nutrition      # add it
```

`ext add` shows what the app asks of your machine and of OwnWing, and asks before it changes anything.
Its screens then appear on the web, iPhone and Android with no app update. Its source is in
`extensions/<id>/`, yours to read and edit; `./ownwing ext update <id>` moves to the newest version listed here
and refuses to overwrite your edits. Or tell your agent: *add Nutrition from Community apps*.

## Publish yours

```sh
./ownwing ext publish extensions/<id>
```

opens a pull request here with your `apps/<id>/app.yml`: one small file naming your public repository and an
exact commit. [CONTRIBUTING.md](CONTRIBUTING.md) has the format and the rules.

A bot checks every pull request: the file, the manifest, the licence, what the compose file asks for
(published ports and privileged containers fail; the Docker socket, host folders and GPU must be declared in
`needs` and are shown in red), and that the images build. A person reads it and merges. Apps are pinned to a
commit, so what was reviewed is what you get.

## Private

No tracking, no accounts, no download counts. The list is a static file
(`https://store.ownwing.app/index.json`) that your OwnWing fetches and keeps for an hour. Adding an app is a
`git clone` of its public repository, so nobody learns who uses what. Every app runs on your server, keeps its
data in your data folder and signs in with your OwnWing account.

## For maintainers

```sh
pip install pyyaml jsonschema
python3 scripts/validate.py apps/<id>/app.yml     # what the check runs on a pull request
python3 scripts/build-index.py                    # writes site/index.json and site/index.html
```

On every push to `main` (and nightly) the `publish` workflow builds the index and puts `site/` on GitHub Pages.
The index is `{"version": 1, "generated": ..., "apps": [...]}`; each app holds its file plus what was read from
its manifest: `version`, `color`, `icon` (a data URL), `roles`, `scopes`, `platforms`, `requests` and `updated`.
The banner is drawn by OwnWing's `docs/brand/system/community.mjs`.

MIT licensed. See [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
