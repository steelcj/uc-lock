# Check and Lock

- **Version:** 0.1.0
- **Date:** 2026-11-26

## Description

This is the third of three steps: install, configure, then check and lock. It assumes `uc lock` is installed, as [Install uc-lock](1-install-uc-lock.md) describes, and configured, as [Configure uc-lock](2-configure-uc-lock.md) describes. It checks what `uc lock` will look after, shows what is too open, locks it, and confirms the result. Then it covers keeping git repositories private, using `uc lock` from a session, and what to do when something is refused.

## Contents

- [Check the policy](#check-the-policy)
- [Look first](#look-first)
- [Lock](#lock)
- [Another folder](#another-folder)
- [Keep git repositories private](#keep-git-repositories-private)
- [From a session](#from-a-session)
- [When something goes wrong](#when-something-goes-wrong)
- [Changelog](#changelog)

## Check the policy

```sh
uc lock --policy
```

It lists every known folder, built in or from your configuration, with what each may keep, and says whether your configuration was read. If it says `config ignored`, fix what the message says first: until then `--apply` is refused.

## Look first

```sh
uc lock
```

This changes nothing. It lists every folder and file in the known folders, the built-in ones and those in your configuration, that is open to other accounts, with its current mode and the mode it should have. Read the list before locking.

On many desktops the default umask makes new folders `0775` or `0755` and new files `0664` or `0644`, so a first run often finds several.

## Lock

```sh
uc lock --apply
uc lock
```

The second command should end with `problems 0`. Anything still listed is something `uc lock` will not change for you: a symlink, a file owned by another account, or something that is neither a file, a folder nor a socket. Each line says what it is.

## Another folder

To look at any folder, name it:

```sh
uc lock ~/Documents/clients
```

To lock a folder you have not listed in your configuration, add `--apply --force`. `uc lock` shows how many items it would change, warns that anything sharing those files with another account or service will lose access, and asks you to type `yes`. There is no undo.

## Keep git repositories private

Inside a private folder, git normally creates its own files readable by everyone, which `uc lock` then reports after every commit. Run this once in each private repository, so git creates them private:

```sh
git config core.sharedRepository 0600
```

Files you create yourself still follow your umask. Run `uc lock --apply` after adding files, or work in a shell with `umask 077`.

## From a session

When a script or a Claude Code session runs `uc lock`, use `--summary`. It prints counts only, so no path, and so no batch or client name, reaches the session's output:

```sh
uc lock --summary
```

## When something goes wrong

| What you see | Cause | What to do |
| :-- | :-- | :-- |
| `refused: run as root` | `uc lock --apply` was run with `sudo` or as root | Run it as yourself |
| `refused: … is not a known folder` | `--apply` on a folder that is neither built in nor in your configuration | Look at it without `--apply`, add it to `~/.config/uc/lock.yml`, or lock it once with `--apply --force` |
| `config ignored: … is writable by group or others` | The configuration file is too open | `chmod 600 ~/.config/uc/lock.yml` |
| `config ignored: … a mode must be quoted octal text` | A mode written as a bare number | Write it in quotes, such as `"0644"` |
| `refused: fix the config before --apply` | Any configuration problem, with `--apply` | Fix what the line above it says, then run again |
| `refused: --force needs someone at a terminal` | `--force` was run from a script or with no terminal | Run it yourself, at a terminal |
| `is a symlink` | A symlink inside a known folder | Replace it with the real file or folder, or remove it |
| `is owned by another account` | A file was created by another account, often with `sudo` | Change its owner yourself, after checking why it is there |
| A tool says "Permission denied" after locking | Something read those files under another account | Restore that file's mode by hand with `chmod`, and leave it out of the folders you lock |

## Changelog

| Version | Date | Change |
| :-- | :-- | :-- |
| 0.1.0 | 2026-11-26 | First version, from the first run, git repositories, use from a session and troubleshooting in Install uc-lock 0.2.0, with a new first step that checks the policy |
