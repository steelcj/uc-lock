# Configure uc-lock

- **Version:** 0.1.0
- **Date:** 2026-11-26

## Description

This is the second of three steps: install, configure, then check and lock.

`uc lock` knows the standard private folders by itself: `~/.ssh`, GnuPG's home and `~/.config/uc`. Your own private folders, such as a folder of secrets or a folder of client material, go in a configuration file, `~/.config/uc/lock.yml`, so the tool never carries your layout.

This guide gives a starting configuration for Linux, macOS and Windows, to copy and paste, then explains what an entry holds and how to check the result. The configuration needs PyYAML, as described in [Install uc-lock](1-install-uc-lock.md#requirements).

## Contents

- [How the starting configurations work](#how-the-starting-configurations-work)
- [Linux](#linux)
- [macOS](#macos)
- [Windows](#windows)
- [Make it yours](#make-it-yours)
- [What an entry holds](#what-an-entry-holds)
- [Next: check and lock](#next-check-and-lock)
- [Changelog](#changelog)

## How the starting configurations work

Each block below is a command. Paste it into a terminal, and it writes `~/.config/uc/lock.yml` and makes it readable by you alone. If the file is already there, it says so and changes nothing, so it never overwrites a configuration you have.

Each configuration holds:

- two example folders, `~/.topsecret` and `~/.nevershare`, to replace with your own;
- one counts-only folder, whose paths are never printed;
- the common places where tools keep credentials, commented out, to switch on where they apply.

## Linux

```sh
mkdir -p ~/.config/uc
test -e ~/.config/uc/lock.yml && echo "already there: edit it instead" || cat > ~/.config/uc/lock.yml <<'EOF'
version: 1

folders:
  # Your own private folders. These names are examples: use yours.
  - path: ~/.topsecret
  - path: ~/.nevershare

  # ssh public keys may stay readable, which some setups expect.
  - path: ~/.ssh
    patterns:
      "*.pub": "0644"

  # Common credential stores.
  # - path: ~/.password-store        # pass
  # - path: ~/.local/share/keyrings  # GNOME Keyring
  # - path: ~/.config/rclone         # rclone remotes and tokens
  # - path: ~/.config/gh             # GitHub CLI token
  # - path: ~/.aws                   # AWS CLI credentials
  # - path: ~/.kube                  # Kubernetes configs and tokens
  # - path: ~/.docker                # Docker registry logins
  # - path: ~/.netrc                 # a file: logins for ftp, curl and others

  # A folder others may read, such as a site a web server serves under another account.
  # - path: ~/public/site
  #   folder_mode: "0755"
  #   file_mode: "0644"

# Folders whose problems are counted, but whose paths are never printed.
counts_only:
  - ~/.nevershare/personal
EOF
chmod 600 ~/.config/uc/lock.yml
```

## macOS

Leave `~/Library` out: macOS manages its own permissions there, the Keychain included.

```sh
mkdir -p ~/.config/uc
test -e ~/.config/uc/lock.yml && echo "already there: edit it instead" || cat > ~/.config/uc/lock.yml <<'EOF'
version: 1

folders:
  # Your own private folders. These names are examples: use yours.
  - path: ~/.topsecret
  - path: ~/.nevershare

  # ssh public keys may stay readable, which some setups expect.
  - path: ~/.ssh
    patterns:
      "*.pub": "0644"

  # Common credential stores.
  # - path: ~/.password-store        # pass
  # - path: ~/.config/rclone         # rclone remotes and tokens
  # - path: ~/.config/gh             # GitHub CLI token, when not kept in the Keychain
  # - path: ~/.aws                   # AWS CLI credentials
  # - path: ~/.kube                  # Kubernetes configs and tokens
  # - path: ~/.docker                # Docker registry logins
  # - path: ~/.netrc                 # a file: logins for ftp, curl and others

# Folders whose problems are counted, but whose paths are never printed.
counts_only:
  - ~/.nevershare/personal
EOF
chmod 600 ~/.config/uc/lock.yml
```

## Windows

In PowerShell. On Windows, `uc lock` checks each folder's access list with `icacls` instead of modes, so the configuration's modes are not used, and `--force` is not supported. This branch is untested: try it on one folder first. GnuPG's built-in home there is `AppData\Roaming\gnupg`.

```powershell
New-Item -ItemType Directory -Force "$HOME\.config\uc" | Out-Null
$f = "$HOME\.config\uc\lock.yml"
if (Test-Path $f) { "already there: edit it instead" } else {
@'
version: 1

folders:
  # Your own private folders. These names are examples: use yours.
  - path: ~/.topsecret
  - path: ~/.nevershare

  # Common credential stores.
  # - path: ~/AppData/Roaming/GitHub CLI   # GitHub CLI token
  # - path: ~/AppData/Roaming/rclone       # rclone remotes and tokens
  # - path: ~/.aws                         # AWS CLI credentials
  # - path: ~/.kube                        # Kubernetes configs and tokens
  # - path: ~/.docker                      # Docker registry logins

# Folders whose problems are counted, but whose paths are never printed.
counts_only:
  - ~/.nevershare/personal
'@ | Set-Content -Encoding utf8 $f }
```

Paths stay written from `~` with forward slashes, as above.

## Make it yours

Open `~/.config/uc/lock.yml` in your editor, then:

1. Replace `~/.topsecret` and `~/.nevershare` with your own private folders, and the `counts_only` entry with yours, or remove it.
2. Look through the commented entries. For each that exists on your system, and that nothing under another account needs to read, remove the `#` at the start of its line.
3. Leave out anything you are not sure about. You can add it later.

## What an entry holds

| Key | Meaning | Default |
| :-- | :-- | :-- |
| `path` | A folder, or a single file such as `~/.netrc`, under your home and not your home itself | Required |
| `folder_mode` | The most its folders may allow group and others, as quoted text such as `"0755"` | `"0700"`: nothing for group or others |
| `file_mode` | The most its files may allow group and others, such as `"0644"` | Nothing for group or others |
| `patterns` | File names, such as `"*.pub"`, each with its own most-allowed mode | None |

`counts_only` lists folders whose problems are counted but whose paths are never printed.

The rules for entries:

- Write modes as quoted text, `"0644"`. YAML reads a bare `0644` as a different number, so a bare number is refused.
- A mode that lets everyone write, such as `"0666"`, is refused.
- `~/.ssh` and GnuPG's home stay strict. Their entries may only add `patterns`.
- A mode is the most a file may keep, never what it gets. `uc lock` removes permissions beyond it and never adds any, and your own permissions are always kept.

## Next: check and lock

If the file has a problem, `uc lock` says what it is, shows with the built-in folders only, and refuses `--apply` until the file is fixed. A broken configuration never leaves a folder you listed unlocked without telling you.

Continue with [Check and Lock](3-check-and-lock.md), which starts by listing what your configuration covers.

## Changelog

| Version | Date | Change |
| :-- | :-- | :-- |
| 0.1.0 | 2026-11-26 | First version: starting configurations for Linux, macOS and Windows to copy and paste, making them yours, what an entry holds, and the step to checking and locking |
