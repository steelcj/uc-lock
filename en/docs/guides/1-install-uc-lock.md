# Install uc-lock

- **Version:** 0.3.0
- **Date:** 2026-11-26

## Description

This is the first of three steps: install, configure, then check and lock. This guide installs `uc` and `uc lock` for your own account, from a release or from a clone, and confirms they run. Nothing here changes any permissions.

Nothing here needs root, and `uc lock` refuses to change anything when run as root.

## Contents

- [Before you start](#before-you-start)
- [Install from a release](#install-from-a-release)
- [Install from a clone](#install-from-a-clone)
- [Confirm the install](#confirm-the-install)
- [Next: configure](#next-configure)
- [Update](#update)
- [Remove](#remove)
- [Windows](#windows)
- [When something goes wrong](#when-something-goes-wrong)
- [Changelog](#changelog)

## Before you start

### Requirements

- Linux or macOS. Windows is a best effort, see [Windows](#windows).
- Python 3.8 or later, as `python3`:

  ```sh
  python3 --version
  ```

- For a release: `curl` or a browser, and `sha256sum` (on macOS, `shasum -a 256`).
- For a configuration file: PyYAML for that `python3`. Check with `python3 -c "import yaml"`, which prints nothing when it is there. On Debian, Ubuntu and Linux Mint it is the package `python3-yaml`.

### Where it installs

Both tools go into `~/.local/bin`, a folder for programs that belong to your account. Most Linux desktops, Linux Mint included, add it to your PATH at login once it exists. Check with:

```sh
echo "$PATH" | tr ':' '\n' | grep -x "$HOME/.local/bin"
```

If that prints nothing, see [When something goes wrong](#when-something-goes-wrong).

## Install from a release

### Download and check

Replace `0.1.0` with the release you want, from the repository's Releases page:

```sh
version=0.1.0
mkdir -p ~/Downloads/uc-lock && cd ~/Downloads/uc-lock
curl -LO "https://github.com/steelcj/uc-lock/releases/download/v${version}/uc-lock-${version}.tar.gz"
curl -LO "https://github.com/steelcj/uc-lock/releases/download/v${version}/SHA256SUMS"
sha256sum -c SHA256SUMS
```

The last command must print:

```text
uc-lock-0.1.0.tar.gz: OK
```

If it prints anything else, stop: the download is not the published release.

### Unpack and install

```sh
tar -xzf "uc-lock-${version}.tar.gz"
mkdir -p ~/.local/bin
install -m 700 "uc-lock-${version}/bin/uc" "uc-lock-${version}/bin/uc-lock" ~/.local/bin/
```

`install -m 700` copies both files and makes them runnable by you alone.

## Install from a clone

```sh
git clone https://github.com/steelcj/uc-lock.git
cd uc-lock
python3 -m unittest discover -s tests
mkdir -p ~/.local/bin
install -m 700 bin/uc bin/uc-lock ~/.local/bin/
```

Run the tests as yourself, not as root: as root, the tests that lock are skipped.

## Confirm the install

```sh
uc help
uc lock --version
```

`uc help` lists `lock` among the tools it finds:

```text
usage: uc <tool> [args]    run uc-<tool>
       uc help [<tool>]    list tools, or show a tool's help
tools on PATH: lock
```

## Next: configure

`uc lock` knows the standard private folders by itself. To add your own, continue with [Configure uc-lock](2-configure-uc-lock.md).

## Update

Install the new release over the old one, as in [Install from a release](#install-from-a-release). `uc lock --version` shows the version installed.

## Remove

```sh
rm ~/.local/bin/uc ~/.local/bin/uc-lock
```

The modes `uc lock` set stay as they are.

## Windows

On Windows, modes mean little, so `uc lock` checks each known folder's access list with `icacls`, and `--apply` removes inherited entries and grants only your account. The modes in the configuration are not used there. GnuPG's built-in home is `AppData\Roaming\gnupg`, as GnuPG uses on Windows. [Configure uc-lock](2-configure-uc-lock.md#windows) has a Windows configuration to paste into PowerShell. This branch is not yet tested, and `--force` is not supported. Ansible runs under WSL on Windows, and WSL is Linux, so there the Linux instructions apply.

## When something goes wrong

| What you see | Cause | What to do |
| :-- | :-- | :-- |
| `uc: command not found` | `~/.local/bin` is not on your PATH yet | Log out and back in. If it is still missing, add `export PATH="$HOME/.local/bin:$PATH"` to `~/.profile` |
| `uc: no tool named lock` | `uc-lock` is not on your PATH, or not executable | Install both files together, with `install -m 700` |
| `config ignored: … needs PyYAML` | PyYAML is not installed for this `python3` | Install `python3-yaml`, or remove the configuration file |

## Changelog

| Version | Date | Change |
| :-- | :-- | :-- |
| 0.3.0 | 2026-11-26 | Split into three guides, one per step: this one now installs and confirms, configuring moved to 2-configure-uc-lock.md, and the first run, git repositories and use from a session moved to 3-check-and-lock.md |
| 0.2.0 | 2026-11-26 | The built-in folders are the standard ones, and your own go in a configuration file, with PyYAML in the requirements and troubleshooting rows for the configuration |
| 0.1.0 | 2026-11-26 | First version: requirements, installing from a release with a checksum check or from a clone, the first run, private git repositories, use from a session, updating, removing, Windows, and troubleshooting |
