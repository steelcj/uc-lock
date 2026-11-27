# Changelog

All notable changes to this repository are recorded here, in the format of [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). The repository follows [Semantic Versioning](https://semver.org/).

Write entries in the Unreleased section below as work happens. `scripts/cut-release.py` turns that section into a dated version section when a release is cut.

## [Unreleased]

## [0.1.0] - 2026-11-26

### First release

`uc lock` shows which of your private folders and files are open to other accounts, and locks them when you ask. `uc` runs uc tools by name, as `uc lock`.

- `uc lock` lists what is too open, with each item's current and expected mode, and changes nothing. It works on any path you name.
- `uc lock --apply` removes what is too open: folders become `0700`, and files and sockets lose group and other permissions, while your own are always kept, so scripts and git hooks stay executable.
- Built-in folders are the standard ones: `~/.ssh`, GnuPG's home (`$GNUPGHOME`, else `~/.gnupg`, or `AppData/Roaming/gnupg` on Windows) and `~/.config/uc`. Your own folders, the most each may keep for group and others, file patterns such as `*.pub`, and folders shown as counts only go in `~/.config/uc/lock.yml`.
- Three guides, one per step: `1-install-uc-lock.md`, `2-configure-uc-lock.md` and `3-check-and-lock.md`, in `en/docs/guides/`. The second has a starting configuration for Linux, macOS and Windows to copy and paste, each listing common credential stores, such as `~/.aws` and `~/.config/gh`, commented out to switch on.
- A configuration entry never adds a permission and never allows writing by everyone, and the built-in folders stay strict apart from patterns. A configuration that is malformed, writable by others, or unreadable without PyYAML is ignored when showing and refuses `--apply`.
- `uc lock --policy` lists the known folders and what each may keep.
- Symlinks and files owned by another account are reported, never followed or changed. A home folder writable by group or others is reported.
- Other folders under your home can be locked with `--apply --force`, after a count of what would change, a warning and a typed `yes`. Your home folder itself, anything outside it, a path through a symlink, and anything when run as root are never locked.
- `--summary` prints counts only, for scripts and sessions.
- On Windows, a best-effort check and fix of each known folder's access list through `icacls`, not yet tested.
- Tests in `tests/`, which also check every configuration the guides offer to copy.
