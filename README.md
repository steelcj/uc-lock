# uc-lock

`uc lock` shows which of your private folders and files are open to other accounts, and locks them when you ask. It comes with `uc`, a small command that runs uc tools by name, the way `git` runs its subcommands.

By default it changes nothing: it lists what is too open, with the current mode and the mode it should have. With `--apply` it removes the permissions that are too open, and only ever removes them.

It knows the standard private folders, `~/.ssh`, GnuPG's home and its own `~/.config/uc`, and any others you list in a configuration file, with the permissions each may keep. Your own layout stays in your configuration, never in the tool.

```text
$ uc lock
problem: ~/.ssh: folder mode is 0755, should be 0700
problem: ~/.ssh/id_ed25519: file mode is 0644, should be 0600
checked 9, problems 2, fixed 0
nothing changed; run with --apply to lock what can be locked

$ uc lock --apply
fixed: ~/.ssh: folder mode 0755 set to 0700
fixed: ~/.ssh/id_ed25519: file mode 0644 set to 0600
checked 9, problems 0, fixed 2
```

## What it checks

| Rule | Why |
| :-- | :-- |
| Folders are `0700`, unless your config allows more | Only you can list or enter them |
| Files and sockets have no group or other permissions, unless your config allows more | Ssh and gpg agents keep sockets in these folders |
| Your own permissions are never removed | Scripts and git hooks stay executable, and `0400` stays as it is |
| Everything is owned by you | Reported, never changed |
| No symlinks | Reported, never followed or removed |
| Your home folder is not writable by group or others | Otherwise someone could replace the folders themselves |

### Known folders

| Folder | Where it comes from |
| :-- | :-- |
| `~/.ssh` | Built in. Your config may add file patterns, such as `*.pub` at `0644`, but not loosen the folder |
| GnuPG's home: `$GNUPGHOME`, else `~/.gnupg`, or `AppData\Roaming\gnupg` on Windows | Built in, as for `~/.ssh` |
| `~/.config/uc` | Built in, so your configuration file is locked too |
| Anything else | Listed in `~/.config/uc/lock.yml` |

### The configuration file

`~/.config/uc/lock.yml` lists your own private folders, the most each may keep for group and others, and folders whose paths are never printed. [Configure uc-lock](en/docs/guides/2-configure-uc-lock.md) has a starting configuration for Linux, macOS and Windows, to copy and paste, each listing common places where tools keep credentials, commented out, to switch on if they apply. In short:

```yaml
version: 1
folders:
  - path: ~/.topsecret
  - path: ~/public/site
    folder_mode: "0755"
    file_mode: "0644"
  - path: ~/.ssh
    patterns:
      "*.pub": "0644"
counts_only:
  - ~/.topsecret/personal
```

Modes are written as quoted text. A folder listed without modes is strict. `uc lock --policy` lists the known folders and what each may keep. The configuration needs PyYAML, which most Linux systems have. If it is missing, or the file is malformed or writable by others, `uc lock` shows with the built-in folders only and refuses `--apply` until the file is fixed.

## Safety

- It reads no file's contents. It only looks at modes and owners, and never follows a symlink.
- It prints paths as `~/…`, never your home folder's real path, and never a value.
- Showing changes nothing, so it works on any path.
- `--apply` locks only inside the known folders. A config entry never adds a permission, and never allows writing by everyone. Another folder under your home needs `--apply --force`, which shows how much would change, warns, and asks you to type `yes`. It never runs unattended.
- Your home folder itself, anything outside it, a path through a symlink, and anything at all when run as root are never locked, even with `--force` or a config entry.
- There is no undo: `uc lock` does not record the modes it changed.

## Usage

```text
uc lock                        show what is too open in the known folders, change nothing
uc lock PATH ...               show what is too open in those paths, anywhere
uc lock --apply                lock the known folders
uc lock --apply PATH ...       lock only those paths, inside a known folder
uc lock --apply --force PATH   lock another folder under your home, after a warning and a typed yes
uc lock --policy               list the known folders and what each may keep
uc lock --summary              print counts only, no paths
uc help                        list the uc tools on PATH
```

The exit status is 0 when nothing is open, 1 when something is, and 2 when the command was refused or failed.

## Install, configure, check and lock

Three guides, one per step, each pointing to the next:

1. [Install uc-lock](en/docs/guides/1-install-uc-lock.md): from a release, with its checksum checked, or from a clone.
2. [Configure uc-lock](en/docs/guides/2-configure-uc-lock.md): a starting configuration for Linux, macOS or Windows to copy and paste, then made yours.
3. [Check and Lock](en/docs/guides/3-check-and-lock.md): check what is covered, look at what is open, lock it, and confirm.

In short, on Linux or macOS, from a release or a clone:

```sh
mkdir -p ~/.local/bin
install -m 700 bin/uc bin/uc-lock ~/.local/bin/
uc lock --policy
uc lock
```

## Layout

| Path | What it holds |
| :-- | :-- |
| `bin/uc` | The dispatcher: `uc <tool>` runs `uc-<tool>` from PATH |
| `bin/uc-lock` | The lock tool |
| `tests/` | Tests for both, run with `python3 -m unittest discover -s tests` |
| `VERSION` | The repository's version |
| `CHANGELOG.md` | What changed in each release |
| `ROADMAP.md` | Planned and possible work |
| `CONTRIBUTORS.md` | How changes, tests, versions and releases are handled |
| `scripts/` | The release scripts |
| `en/docs/guides/` | The three step-by-step guides, and the release guides |

Each tool also carries its own version, shown by `--version`, apart from the repository's.

## Platforms

Linux and macOS use the same code, with POSIX modes. On Windows, `uc lock` checks and fixes each known folder's access list through `icacls`, as a best effort that is not yet tested. The modes in the configuration are not used there, and `--force` is not supported.

## Releases

Releases are cut and published with the scripts in `scripts/`, as described in [Cut and Publish a Release](en/docs/guides/releases/cut-and-publish-a-release.md).

## License

SPDX-License-Identifier: AGPL-3.0-or-later

This program is free software: you can redistribute it and/or modify it under the terms of the GNU Affero General Public License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version. See [LICENSE](LICENSE).
