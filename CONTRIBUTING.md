# Publish your app in Community apps

An app here is an OwnWing extension (see [docs/extensions.md](https://github.com/ownwing-app/ownwing/blob/main/docs/extensions.md))
whose source is public. This repository holds one small file per app, `apps/<id>/app.yml`, that names
your repository and an exact commit. Everything else (icon, colour, roles, what it asks of the
machine) is read from your `ownwing-extension.json` at that commit.

## The easy way

In your OwnWing checkout, with your extension in `extensions/<id>/`:

```sh
./ownwing ext publish extensions/<id>
```

It checks the extension, then opens the pull request for you (with `gh`; without it, it prints the
steps).

## By hand

1. Push your extension to a public GitHub, GitLab or Codeberg repository, with a LICENSE file.
2. Fork this repository and add `apps/<id>/app.yml`:

   ```yaml
   id: recipes                 # = the id in ownwing-extension.json
   name: Recipes
   summary: Family recipes with shopping lists        # at most 80 characters
   description: |
     A few lines, Markdown allowed.
   repo: https://github.com/<owner>/<repo>
   ref: 3f2c1e0000000000000000000000000000000000      # full 40-character commit sha
   path: .                     # the extension's folder in the repo, if not the root
   author: { name: Your Name, github: your-handle }
   license: MIT                # SPDX id, OSI-approved
   categories: [home, food]    # home family finance food health media productivity education utilities developer other
   needs: []                   # docker-socket, host-mounts, gpu: only what your compose file really asks for
   ```

   Your app's presentation (the feature graphic, 4 to 8 captioned screenshots on the web, iPhone and
   Android, light and dark, and what's new) lives in your repository, in the extension's `store/` folder
   (`store/listing.json` and its WebP pictures), and is read at `ref`: your coding agent makes it with the
   app (OwnWing's `ownwing-app-listing` skill), and `./ownwing ext publish` writes this file from it.

3. Check it locally (Python 3 with PyYAML and jsonschema): `python3 scripts/validate.py apps/<id>/app.yml`
4. Open a pull request. CI validates the listing, fetches your repository at `ref`, validates the
   manifest, looks at your compose file, builds the images and comments what the app asks for.
   The images are built with your extension at `extensions/<id>/` in a clone of OwnWing's `main`, and
   can read that clone and nothing else; the check fails when they don't build.
   A maintainer reads it and merges.

To update your app, open a pull request that changes `ref` (and anything else that changed).

## Review rules

- Public source under an OSI-approved licence, and a LICENSE file that matches `license`.
- `ref` is a commit sha. We install exactly that, so what was reviewed is what runs.
- The manifest is valid and its id equals the listing id. Ids are first come, first served; the
  names of OwnWing's own apps are reserved.
- The compose file publishes no host port (the proxy is the way in) and is not privileged. The
  Docker socket, host paths outside the install's data folders and GPU devices are allowed only
  when `needs` says so; they are shown to people in red before they install.
- Sign-in is OwnWing's. No own passwords, no own accounts.
- No tracking, no ads, no calling home. Network access the app needs for its job (a recipe site, a
  weather API) should be described in the `description`.
- Be honest in the listing: what it does, what it asks for.
- A maintainer can decline or remove a listing, for example for malware, unmaintained and broken
  apps, or misleading descriptions.

## Checks you can run first

```sh
./ownwing ext check extensions/<id>
python3 scripts/validate.py apps/<id>/app.yml
```
