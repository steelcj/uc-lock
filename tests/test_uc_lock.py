# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tests for uc and uc-lock.

Each test runs the tools as separate programs, with HOME set to a temporary folder,
so nothing outside that folder is ever read or changed. Folder names such as
~/.topsecret and ~/.nevershare are examples only.

Run from the repository root, as an ordinary user:
    python3 -m unittest discover -s tests -v

Tests that lock need an ordinary user, since uc lock refuses to lock as root. Run as
root, they are skipped, and only the root refusal is tested. Tests of the config
file need PyYAML, and are skipped without it.
"""

import os
import re
import socket
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "bin"
IS_ROOT = os.name != "nt" and os.geteuid() == 0
POSIX = os.name != "nt"
try:
    import yaml  # noqa: F401
    HAVE_YAML = True
except ImportError:
    HAVE_YAML = False

STRICT_CONFIG = """version: 1
folders:
  - path: ~/.topsecret
  - path: ~/.nevershare
counts_only:
  - ~/.nevershare/personal
"""


def mode(path):
    return stat.S_IMODE(os.lstat(path).st_mode)


class Home:
    """A temporary home folder with folders and files too open, as a loose umask makes them."""

    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name)
        os.chmod(self.path, 0o755)

    def make(self, relative, content="x", file_mode=0o644, dir_mode=0o755):
        path = self.path / relative
        for parent in reversed(path.relative_to(self.path).parents):
            folder = self.path / parent
            if folder != self.path and not folder.exists():
                folder.mkdir()
                os.chmod(folder, dir_mode)
        path.write_text(content)
        os.chmod(path, file_mode)
        return path

    def config(self, text, file_mode=0o600):
        path = self.path / ".config" / "uc" / "lock.yml"
        path.parent.mkdir(parents=True, exist_ok=True)
        os.chmod(path.parent.parent, 0o700)
        os.chmod(path.parent, 0o700)
        path.write_text(text)
        os.chmod(path, file_mode)
        return path

    def run(self, *args, stdin=subprocess.DEVNULL):
        env = dict(os.environ, HOME=str(self.path), PATH=f"{BIN}{os.pathsep}{os.environ.get('PATH', '')}")
        env.pop("GNUPGHOME", None)
        return subprocess.run([sys.executable, "-I", str(BIN / "uc"), *args], env=env, stdin=stdin,
                              capture_output=True, text=True)

    def close(self):
        self.tmp.cleanup()


class DispatcherTests(unittest.TestCase):
    def setUp(self):
        self.home = Home()

    def tearDown(self):
        self.home.close()

    def test_help_lists_lock(self):
        result = self.home.run("help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("lock", result.stdout)

    def test_unknown_tool(self):
        result = self.home.run("nope")
        self.assertEqual(result.returncode, 2)
        self.assertIn("no tool named nope", result.stderr)

    def test_path_as_tool_name_is_refused(self):
        result = self.home.run("../x")
        self.assertEqual(result.returncode, 2)
        self.assertIn("not a tool name", result.stderr)


@unittest.skipUnless(POSIX, "POSIX modes")
class ShowTests(unittest.TestCase):
    def setUp(self):
        self.home = Home()
        self.key = self.home.make(".ssh/id_ed25519", "example-private-key")

    def tearDown(self):
        self.home.close()

    def test_show_changes_nothing_and_exits_1(self):
        result = self.home.run("lock")
        self.assertEqual(result.returncode, 1)
        self.assertIn("~/.ssh: folder mode is 0755, should be 0700", result.stdout)
        self.assertIn("nothing changed", result.stdout)
        self.assertEqual(mode(self.key), 0o644)

    def test_show_never_prints_contents_or_home(self):
        result = self.home.run("lock")
        self.assertNotIn("example-private-key", result.stdout + result.stderr)
        self.assertNotIn(str(self.home.path), result.stdout + result.stderr)

    def test_summary_prints_counts_only(self):
        result = self.home.run("lock", "--summary")
        self.assertNotIn("~/", result.stdout)
        self.assertIn("problems", result.stdout)

    def test_show_works_on_any_path(self):
        self.home.make("web/index.html")
        result = self.home.run("lock", str(self.home.path / "web"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("~/web/index.html", result.stdout)

    def test_no_personal_layout_is_built_in(self):
        self.home.make(".topsecret/a")
        result = self.home.run("lock", "--policy")
        folders = sorted(line.split(":")[0] for line in result.stdout.splitlines() if line.startswith("~/"))
        self.assertEqual(folders, ["~/.config/uc", "~/.gnupg", "~/.ssh"])


@unittest.skipUnless(POSIX, "POSIX modes")
@unittest.skipIf(IS_ROOT, "uc lock refuses to lock as root; run the tests as an ordinary user")
class ApplyTests(unittest.TestCase):
    def setUp(self):
        self.home = Home()

    def tearDown(self):
        self.home.close()

    def test_apply_locks_builtin_folders(self):
        key = self.home.make(".ssh/id_ed25519")
        result = self.home.run("lock", "--apply")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(mode(key), 0o600)
        self.assertEqual(mode(self.home.path / ".ssh"), 0o700)
        self.assertEqual(self.home.run("lock").returncode, 0)

    def test_apply_keeps_owner_bits(self):
        hook = self.home.make(".ssh/hooks/pre-commit", "#!/bin/sh\n", 0o755)
        readonly = self.home.make(".ssh/object", "x", 0o444)
        self.home.run("lock", "--apply")
        self.assertEqual(mode(hook), 0o700)
        self.assertEqual(mode(readonly), 0o400)

    def test_apply_tightens_sockets(self):
        (self.home.path / ".gnupg").mkdir()
        path = self.home.path / ".gnupg" / "S.gpg-agent"
        sock = socket.socket(socket.AF_UNIX)
        try:
            sock.bind(str(path))
            os.chmod(path, 0o755)
            self.home.run("lock", "--apply")
            self.assertEqual(mode(path), 0o700)
        finally:
            sock.close()

    def test_symlink_is_reported_not_followed(self):
        outside = self.home.make("outside/file")
        (self.home.path / ".ssh").mkdir()
        os.symlink(self.home.path / "outside", self.home.path / ".ssh" / "link")
        result = self.home.run("lock", "--apply")
        self.assertEqual(result.returncode, 1)
        self.assertIn("is a symlink", result.stdout)
        self.assertEqual(mode(outside), 0o644)

    def test_path_through_symlink_is_refused(self):
        outside = self.home.make("outside/file")
        (self.home.path / ".ssh").mkdir()
        os.symlink(self.home.path / "outside", self.home.path / ".ssh" / "link")
        result = self.home.run("lock", "--apply", str(self.home.path / ".ssh" / "link" / "file"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("through a symlink", result.stderr)
        self.assertEqual(mode(outside), 0o644)

    def test_unknown_folder_needs_force(self):
        page = self.home.make("web/index.html")
        result = self.home.run("lock", "--apply", str(self.home.path / "web"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("not a known folder", result.stderr)
        self.assertEqual(mode(page), 0o644)

    def test_force_without_a_terminal_is_refused(self):
        page = self.home.make("web/index.html")
        result = self.home.run("lock", "--apply", "--force", str(self.home.path / "web"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("never runs unattended", result.stderr)
        self.assertEqual(mode(page), 0o644)

    def test_home_and_outside_are_never_locked(self):
        for target in (str(self.home.path), tempfile.gettempdir()):
            result = self.home.run("lock", "--apply", "--force", target)
            self.assertEqual(result.returncode, 2)
            self.assertIn("never locked", result.stderr)
        self.assertEqual(mode(self.home.path), 0o755)


@unittest.skipUnless(POSIX and HAVE_YAML, "POSIX modes and PyYAML")
@unittest.skipIf(IS_ROOT, "uc lock refuses to lock as root; run the tests as an ordinary user")
class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.home = Home()

    def tearDown(self):
        self.home.close()

    def test_config_adds_strict_folders(self):
        self.home.config(STRICT_CONFIG)
        secret = self.home.make(".topsecret/notes.txt")
        result = self.home.run("lock", "--apply")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(mode(secret), 0o600)
        self.assertEqual(mode(self.home.path / ".topsecret"), 0o700)

    def test_counts_only_hides_paths(self):
        self.home.config(STRICT_CONFIG)
        self.home.make(".nevershare/personal/diary.txt")
        result = self.home.run("lock")
        self.assertNotIn("diary", result.stdout)
        self.assertIn("counts-only", result.stdout)

    def test_config_modes_allow_group_and_other_read(self):
        self.home.config('version: 1\nfolders:\n  - path: ~/public/site\n'
                         '    folder_mode: "0755"\n    file_mode: "0644"\n')
        page = self.home.make("public/site/index.html", file_mode=0o664, dir_mode=0o775)
        result = self.home.run("lock", "--apply")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(mode(page), 0o644)
        self.assertEqual(mode(self.home.path / "public" / "site"), 0o755)

    def test_config_never_adds_permissions(self):
        self.home.config('version: 1\nfolders:\n  - path: ~/public/site\n    file_mode: "0644"\n')
        page = self.home.make("public/site/index.html", file_mode=0o600)
        self.home.run("lock", "--apply")
        self.assertEqual(mode(page), 0o600)

    def test_ssh_pub_pattern(self):
        self.home.config('version: 1\nfolders:\n  - path: ~/.ssh\n    patterns:\n      "*.pub": "0644"\n')
        key = self.home.make(".ssh/id_ed25519")
        pub = self.home.make(".ssh/id_ed25519.pub")
        result = self.home.run("lock", "--apply")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(mode(key), 0o600)
        self.assertEqual(mode(pub), 0o644)

    def test_builtin_modes_cannot_be_loosened(self):
        self.home.config('version: 1\nfolders:\n  - path: ~/.ssh\n    file_mode: "0644"\n')
        result = self.home.run("lock", "--apply")
        self.assertEqual(result.returncode, 2)
        self.assertIn("built in and stays strict", result.stderr)

    def test_world_writable_mode_is_refused(self):
        self.home.config('version: 1\nfolders:\n  - path: ~/shared\n    file_mode: "0666"\n')
        result = self.home.run("lock", "--apply")
        self.assertEqual(result.returncode, 2)
        self.assertIn("writable by everyone", result.stderr)

    def test_bare_number_mode_is_refused(self):
        self.home.config('version: 1\nfolders:\n  - path: ~/shared\n    file_mode: 0644\n')
        result = self.home.run("lock", "--apply")
        self.assertEqual(result.returncode, 2)
        self.assertIn("quoted octal text", result.stderr)

    def test_home_and_outside_are_refused_in_config(self):
        for path in ("~", "/tmp"):
            self.home.config(f"version: 1\nfolders:\n  - path: \"{path}\"\n")
            result = self.home.run("lock", "--apply")
            self.assertEqual(result.returncode, 2)
            self.assertIn("home folder or outside it", result.stderr)

    def test_open_config_is_ignored_and_apply_refused(self):
        self.home.config(STRICT_CONFIG, file_mode=0o666)
        secret = self.home.make(".topsecret/notes.txt")
        shown = self.home.run("lock")
        self.assertIn("config ignored", shown.stderr)
        applied = self.home.run("lock", "--apply")
        self.assertEqual(applied.returncode, 2)
        self.assertIn("fix the config", applied.stderr)
        self.assertEqual(mode(secret), 0o644)

    def test_policy_lists_config_folders(self):
        self.home.config(STRICT_CONFIG)
        result = self.home.run("lock", "--policy")
        self.assertEqual(result.returncode, 0)
        self.assertIn("~/.topsecret: folders 0700, files up to 0600 (your config)", result.stdout)
        self.assertIn("~/.nevershare/personal: counts only", result.stdout)


def guide_configs():
    """The configurations in the guides: the text between <<'EOF' and EOF, or @' and '@."""
    found = []
    for guide in sorted((ROOT / "en" / "docs" / "guides").glob("*.md")):
        text = guide.read_text()
        for match in re.finditer(r"<<'EOF'\n(.*?)\nEOF\n|@'\n(.*?)\n'@", text, re.S):
            found.append((guide.name, (match.group(1) or match.group(2)) + "\n"))
    return found


@unittest.skipUnless(HAVE_YAML, "PyYAML")
class GuideConfigTests(unittest.TestCase):
    """Every configuration a guide offers to copy is valid as written."""

    def test_guides_offer_three_configs(self):
        self.assertEqual(len(guide_configs()), 3)

    def test_guide_configs_are_valid(self):
        for number, (guide, config) in enumerate(guide_configs(), 1):
            with self.subTest(guide=guide, block=number):
                home = Home()
                try:
                    home.config(config)
                    result = home.run("lock", "--policy")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn("(read)", result.stdout)
                    self.assertIn("~/.topsecret", result.stdout)
                    self.assertNotIn("config ignored", result.stderr)
                finally:
                    home.close()

    def test_byte_order_mark_is_accepted(self):
        home = Home()
        try:
            path = home.config("")
            path.write_bytes(b"\xef\xbb\xbf" + guide_configs()[0][1].encode())
            result = home.run("lock", "--policy")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("(read)", result.stdout)
        finally:
            home.close()


@unittest.skipUnless(POSIX and IS_ROOT, "only as root")
class RootTests(unittest.TestCase):
    def test_apply_is_refused_as_root(self):
        home = Home()
        try:
            result = home.run("lock", "--apply")
            self.assertEqual(result.returncode, 2)
            self.assertIn("run as root", result.stderr)
        finally:
            home.close()


if __name__ == "__main__":
    unittest.main()
