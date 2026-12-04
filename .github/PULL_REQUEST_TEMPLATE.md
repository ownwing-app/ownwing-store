<!-- Adding or bumping an app? ./ownwing ext publish writes this for you. -->

## App

- Id and name:
- Repository and commit (full 40-character sha):
- What changed (new listing, or the version it moves to):

## Checklist

- [ ] The repository is public and the app is open source under an OSI licence, with a LICENSE file
- [ ] `ownwing-extension.json` is valid (`./ownwing ext check <folder>` passes) and its id equals the listing id
- [ ] `ref` is a full commit sha, not a branch or tag
- [ ] `needs` lists everything the compose file asks for (`docker-socket`, `host-mounts`, `gpu`), and it publishes no host port and is not privileged
- [ ] It keeps its data in its own folder under the install's data folder and signs in with OwnWing ID only
- [ ] No tracking, ads or phoning home to the author's servers without the user asking
- [ ] I read [CONTRIBUTING.md](../CONTRIBUTING.md)
