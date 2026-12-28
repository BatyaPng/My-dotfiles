"""Exercise deployment with a temporary HOME and the real GNU Stow."""
import os
from pathlib import Path
import runpy
import shutil
import sys
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("stow"), "requires GNU Stow")
class SetupTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.repo = self.home / ".dotfiles"
        self.repo.mkdir()
        self.env = dict(os.environ, HOME=str(self.home), XDG_CONFIG_HOME=str(self.home / ".config"))
        for name in ("setup", ".stow-local-ignore", ".stowrc"):
            shutil.copy(ROOT / name, self.repo / name)
        codex = "dot-codex" if "--dotfiles" in (self.repo / ".stowrc").read_text() else ".codex"
        self.codex = self.repo / codex / "config.toml"
        for name in (".bashrc", ".gitconfig", f"{codex}/config.toml",
                     "Obsidian/.obsidian/app.json", ".config/spectaclerc"):
            file = self.repo / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text("# test\n")
        for args in (["init", "-q"], ["add", "-f", "."]):
            subprocess.run(["git", *args], cwd=self.repo, env=self.env, check=True)

    def deploy(self, *args):
        return subprocess.run([self.repo / "setup", *args], cwd=self.home,
                              env=self.env, capture_output=True, text=True, check=True).stdout

    def test_repeat_and_backups(self):
        for name in (".bashrc", ".gitconfig"):
            (self.home / name).write_text("# local\n")
        self.deploy("--links-only")
        self.deploy("--links-only")
        backups = list((self.home / ".local/state/dotfiles").glob("backup-*"))
        self.assertEqual(len(backups), 1)
        for name in (".bashrc", ".gitconfig"):
            self.assertEqual((backups[0] / name).read_text(), "# local\n")
            self.assertEqual((self.home / name).resolve(), self.repo / name)
        self.assertTrue((self.home / "Obsidian/.obsidian/app.json").is_symlink())
        self.assertFalse((self.home / "setup").exists())
        self.assertEqual((self.home / ".codex/config.toml").resolve(), self.codex)

    def test_removed_source_leaves_local_file_alone(self):
        (self.repo / ".bashrc").unlink()
        local = self.home / ".bashrc"
        local.write_text("local")
        self.deploy("--links-only")
        self.assertEqual(local.read_text(), "local")

    def test_existing_vault(self):
        vault = self.home / "Obsidian/.obsidian"
        vault.mkdir(parents=True)
        (vault / "private").write_text("local")
        self.deploy("--links-only")
        self.assertFalse(vault.is_symlink())
        self.assertTrue((vault / "app.json").is_symlink())
        self.assertEqual((vault / "private").read_text(), "local")

    def fake_desktop(self, distro="fedora"):
        # Keep subprocess tests independent of host packages, services and privileges.
        tools = self.home / "tools"
        tools.mkdir()
        self.env["PATH"] = str(tools) + os.pathsep + self.env["PATH"]
        setup = runpy.run_path(str(self.repo / "setup"))
        packages = setup["packages_for"](distro == "fedora", True)
        commands = {
            "rpm": "printf '%s\\n' " + " ".join(packages),
            "dpkg-query": "printf 'installed %s\\n' " + " ".join(packages),
            "sudo": 'echo "$@" >> "$HOME/sudo.log"; exit 1',
            "flatpak": 'test "$1" = info',
            "systemctl": 'test "$2" = is-enabled || test "$2" = is-active',
            "code": "exit 1",
        }
        for name, body in commands.items():
            tool = tools / name
            tool.write_text("#!/bin/sh\n" + body + "\n")
            tool.chmod(0o755)
        self.distro = distro

    def review(self, answer="", *args):
        command = ("import platform, runpy; "
                   f"platform.freedesktop_os_release = lambda: {{'ID': '{self.distro}'}}; "
                   "runpy.run_path('setup', run_name='__main__')")
        return subprocess.run([sys.executable, "-B", "-c", command, *args], cwd=self.repo,
                              env=self.env, input=answer, capture_output=True, text=True)

    def test_layout_review(self):
        self.fake_desktop()
        name = ".config/plasma-org.kde.plasma.desktop-appletsrc"
        template = self.repo / (name + ".template")
        template.write_text("[Containments][1]\nlaunchers=browser\n")
        live = self.home / name
        for args in (("no\n",), ("", "--check")):
            result = self.review(*args)
            self.assertIn("Initialize the local Plasma layout", result.stdout)
            self.assertFalse(live.exists())
        result = self.review("yes\n")
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual(live.read_bytes(), template.read_bytes())
        live.write_text("launchers=local\n")
        self.assertEqual(self.review("", "--check").returncode, 0)
        self.assertEqual(live.read_text(), "launchers=local\n")

    def test_review_decline_check_and_repair(self):
        self.fake_desktop()
        local = self.home / ".bashrc"
        local.write_text("local")
        for answer in ("", "\n", "no\n"):
            result = self.review(answer)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Apply all proposed fixes? [y/N]", result.stdout)
            self.assertIn(str(local), result.stdout)
            self.assertEqual(local.read_text(), "local")
            self.assertFalse((self.home / ".gitconfig").exists())
            self.assertFalse((self.home / ".local").exists())
        check = self.review("yes\n", "--check")
        self.assertEqual(check.returncode, 1)
        self.assertNotIn("[y/N]", check.stdout)
        self.assertFalse(local.is_symlink())
        result = self.review("YES\n")
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual(local.resolve(), self.repo / ".bashrc")
        self.assertEqual(next((self.home / ".local/state/dotfiles").glob("backup-*/.bashrc")).read_text(), "local")
        for args in ((), ("--check",)):
            clean = self.review("", *args)
            self.assertEqual(clean.returncode, 0, clean.stderr + clean.stdout)
            self.assertNotIn("[y/N]", clean.stdout)
        self.assertFalse((self.home / "sudo.log").exists())

    def test_review_installs_only_missing_packages(self):
        self.fake_desktop()
        self.deploy("--links-only")
        tools = self.home / "tools"
        rpm = tools / "rpm"
        rpm.write_text(rpm.read_text().replace(" fzf ", " ") +
                       'if test -f "$HOME/sudo.log"; then echo fzf; fi\n')
        (tools / "sudo").write_text('#!/bin/sh\necho "$@" >> "$HOME/sudo.log"\n')
        self.assertIn("fzf", self.review("n\n").stdout)
        self.assertFalse((self.home / "sudo.log").exists())
        result = self.review("yes\n")
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual((self.home / "sudo.log").read_text().strip(), "dnf install -y fzf")

    def test_legacy_spectacle(self):
        setup = runpy.run_path(str(self.repo / "setup"))
        ready = setup["spectacle_binary_ready"]
        ready.__globals__["STATE"] = self.home
        digest = setup["LEGACY_SPECTACLE_DIGEST"]
        binary = self.home / "spectacle"
        binary.write_text("#!/bin/sh\necho spectacle 6.8.4\n")
        binary.chmod(0o755)
        self.assertFalse(ready(binary, digest))
        binary.write_text(binary.read_text() + "# preparedOverlay\n")
        self.assertTrue(ready(binary, digest))
        self.assertFalse(ready(binary, "updated"))
        binary.write_text(binary.read_text().replace("6.8.4", "6.8.3"))
        self.assertFalse(ready(binary, digest))
        binary.write_text(binary.read_text().replace("6.8.3", "6.8.4"))
        (self.home / "spectacle-build").write_text("outdated")
        self.assertFalse(ready(binary, digest))

    def installed_waypipe(self, distro):
        self.fake_desktop(distro)
        ignore = self.repo / ".stow-local-ignore"
        ignore.write_text(ignore.read_text().split("# Desktop-specific")[0])
        patch = self.repo / ".local/share/waypipe/clipboard.patch"
        patch.parent.mkdir(parents=True)
        patch.write_bytes(b"one")
        self.deploy("--links-only")
        self.assertIn("Waypipe", self.review().stdout)
        binary = self.home / ".local/bin/waypipe-clipboard"
        binary.parent.mkdir(parents=True)
        binary.touch(mode=0o755)
        stamp = self.home / ".local/state/dotfiles/waypipe-build"
        stamp.parent.mkdir(parents=True)
        digest = runpy.run_path(str(self.repo / "setup"))["waypipe_digest"]
        stamp.write_text(digest())
        return binary, patch

    def test_review_waypipe(self):
        binary, patch = self.installed_waypipe("linuxmint")
        result = self.review("y\n")
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual(binary.with_name("waypipe").resolve(), binary)
        patch.write_bytes(b"two")
        self.assertIn("Waypipe", self.review().stdout)
        self.assertFalse((self.home / "sudo.log").exists())

    def test_migrate_waypipe(self):
        binary, _ = self.installed_waypipe("fedora")
        link = binary.with_name("waypipe")
        legacy = self.home / ".local/opt/waypipe/usr/bin/waypipe"
        legacy.parent.mkdir(parents=True)
        legacy.write_bytes(b"old installation")
        legacy.chmod(0o755)
        link.symlink_to("../opt/waypipe/usr/bin/waypipe")
        state = self.home / ".local/state/dotfiles"
        for args in (("", "--check"), ("n\n",)):
            self.assertIn("Back up the old Waypipe", self.review(*args).stdout)
            self.assertEqual(link.resolve(), legacy)
            self.assertFalse(list(state.glob("backup-*")))
        result = self.review("y\n")
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual(link.resolve(), binary)
        self.assertEqual(legacy.read_bytes(), b"old installation")
        self.assertEqual(self.review("y\n").returncode, 0)
        backup, = state.glob("backup-*")
        saved = backup / ".local/bin/waypipe"
        self.assertEqual(saved.readlink(), Path("../opt/waypipe/usr/bin/waypipe"))
        self.assertEqual(saved.resolve(), backup / legacy.relative_to(self.home))
        self.assertEqual(saved.read_bytes(), legacy.read_bytes())
        self.assertFalse((self.home / "sudo.log").exists())

    def test_keep_custom_waypipe(self):
        binary, _ = self.installed_waypipe("fedora")
        link = binary.with_name("waypipe")
        link.write_bytes(b"custom")
        self.assertIn("Review", self.review("y\n").stdout)
        self.assertEqual(link.read_bytes(), b"custom")
        link.unlink()
        link.symlink_to("custom-waypipe")
        self.assertIn("Review", self.review("y\n").stdout)
        self.assertEqual(link.readlink(), Path("custom-waypipe"))
        (link.parent / "custom-waypipe").write_bytes(b"custom")
        self.assertIn("Review", self.review("y\n").stdout)
        self.assertEqual(link.readlink(), Path("custom-waypipe"))
        self.assertFalse(list((self.home / ".local/state/dotfiles").glob("backup-*")))

    def test_keep_mint_waypipe(self):
        binary, _ = self.installed_waypipe("linuxmint")
        link = binary.with_name("waypipe")
        custom = self.home / ".local/opt/waypipe/usr/bin/waypipe"
        custom.parent.mkdir(parents=True)
        custom.write_bytes(b"custom")
        link.symlink_to("../opt/waypipe/usr/bin/waypipe")
        self.assertIn("Review", self.review("y\n").stdout)
        self.assertEqual(link.resolve(), custom)
        self.assertFalse(list((self.home / ".local/state/dotfiles").glob("backup-*")))

    def test_plan(self):
        before = set(self.home.iterdir())
        helper = self.repo / ".local/bin/spectacle-warm"
        helper.parent.mkdir(parents=True)
        helper.touch()
        ignore = self.repo / ".stow-local-ignore"
        ignore.write_text(ignore.read_text().split("# Desktop-specific")[0])
        plan = self.deploy("--dry-run", "--full", "--preview-os", "fedora")
        self.assertIn("python3-pyqt6", plan)
        self.assertIn("spectacle-warm install", plan)
        self.assertIn("waypipe", plan)
        self.assertIn("kanata.service", plan)
        self.assertIn("docker.service", plan)
        self.assertEqual(set(self.home.iterdir()), before)


    def test_mint_plasma(self):
        ignore = self.repo / ".stow-local-ignore"
        ignore.write_text(ignore.read_text().split("# Desktop-specific")[0])
        plan = self.deploy("--dry-run", "--full", "--preview-os", "linuxmint")
        for required in ("apt-get install", "plasma-desktop", "kwin-wayland", "kde-spectacle", "waypipe"):
            self.assertIn(required, plan)
        for forbidden in ("dnf", "rpm", "spectacle-warm", "clip-bridge.service", "bt-duo-combine.service"):
            self.assertNotIn(forbidden, plan)
        self.deploy("--links-only")
        self.assertTrue((self.home / ".config/spectaclerc").is_symlink())

    def test_shared_mint(self):
        ignore = self.repo / ".stow-local-ignore"
        if "# Desktop-specific" not in ignore.read_text():
            self.skipTest("KDE device branch")
        local = self.home / ".config/spectaclerc"
        local.parent.mkdir()
        local.write_text("local")
        plan = self.deploy("--dry-run", "--full", "--preview-os", "linuxmint")
        self.assertIn("apt-get install", plan)
        for forbidden in ("dnf", "rpm", "spectacle", "clip-bridge", "bt-duo", "kanata", "docker", "dolphin"):
            self.assertNotIn(forbidden, plan)
        self.deploy("--links-only")
        self.assertFalse(local.is_symlink())
        self.assertEqual(local.read_text(), "local")
        self.assertFalse((self.home / ".local/state/dotfiles").exists())

    def test_waypipe_server(self):
        patch = Path(".local/share/waypipe/clipboard.patch")
        (self.repo / patch).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / patch, self.repo / patch)
        for distro, dep in (("linuxmint", "libgbm-dev"), ("fedora", "mesa-libgbm-devel")):
            plan = self.deploy("--dry-run", "--preview-os", distro, "--waypipe-server")
            for required in (dep, "git apply", "cargo test", "waypipe-clipboard"):
                self.assertIn(required, plan)
            self.assertNotIn("cargo build", self.deploy("--dry-run", "--preview-os", distro))
        self.deploy("--links-only")
        self.deploy("--links-only")
        self.assertEqual((self.home / patch).resolve(), self.repo / patch)
        self.assertFalse((self.home / ".local/bin/waypipe").exists())

    def test_plasma_shortcut_review(self):
        try:
            from PyQt6.QtGui import QKeySequence
        except ImportError:
            self.skipTest("requires PyQt6")
        self.fake_desktop("linuxmint")
        ignore = self.repo / ".stow-local-ignore"
        ignore.write_text(ignore.read_text().split("# Desktop-specific")[0])
        config = self.repo / ".config/kglobalshortcutsrc.template"
        config.write_text(
            "[plasmashell]\nactivate application launcher=Meta\\tAlt+F1,Meta,Launcher\n"
            "previous activity=none,none,Previous\n"
            "[services][org.kde.spectacle.desktop]\n_launch=Print\n"
            "FullScreenScreenShot=Meta+Shift+X\\tShift+Print\n"
            "RectangularRegionScreenShot=Meta+Shift+S\n")
        self.deploy("--links-only")
        live = self.home / ".config/kglobalshortcutsrc"
        self.assertFalse(live.is_symlink())
        self.assertEqual(live.read_bytes(), config.read_bytes())
        live.write_text("[plasmashell]\nactivate application launcher=Alt+F1,,Launcher\n")
        self.deploy("--links-only")
        self.assertNotEqual(live.read_bytes(), config.read_bytes())
        self.env.update(DBUS_SESSION_BUS_ADDRESS="fake", PYTHONPATH=str(self.home / "tools"))
        (self.home / "tools/dbus.py").write_text("""
import json
from pathlib import Path
state = Path.home() / 'keys'
DBusException = OSError
class SessionBus:
    def name_has_owner(self, service):
        return True
    def get_object(self, service, path):
        return self
def Interface(bus, service):
    import sys
    return sys.modules[__name__]
def shortcutKeys(action):
    return [([key, 0, 0, 0],) for key in json.loads(state.read_text()).get(action[1], [])]
def getGlobalShortcutsByKey(key):
    for action, keys in json.loads(state.read_text()).items():
        if key in keys:
            component = 'org.kde.spectacle.desktop' if action == '_launch' else 'plasmashell'
            return [(action, '', component)]
    return []
def setForeignShortcutKeys(action, values):
    data = json.loads(state.read_text())
    data[action[1]] = [keys[0] for keys, in values if keys[0]]
    state.write_text(json.dumps(data))
""")
        import json
        state = self.home / "keys"

        def keys(*names):
            return [QKeySequence(name)[0].toCombined() for name in names]

        original = {"previous activity": keys("Meta+Shift+X", "Ctrl+F2"),
                    "_launch": keys("Print", "Meta+Shift+S"), "custom": keys("Meta")}
        state.write_text(json.dumps(original))
        conflict = self.review("yes\n")
        self.assertIn("already belongs", conflict.stderr)
        self.assertEqual(json.loads(state.read_text()), original)
        original["custom"] = keys("Ctrl+F3")
        state.write_text(json.dumps(original))
        for args in (("no\n",), ("", "--check")):
            result = self.review(*args)
            self.assertIn("Sync Plasma shortcuts", result.stdout)
            self.assertEqual(json.loads(state.read_text()), original)
        result = self.review("yes\n")
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual(json.loads(state.read_text()), {
            "activate application launcher": keys("Meta", "Alt+F1"),
            "previous activity": keys("Ctrl+F2"), "custom": keys("Ctrl+F3"),
            "_launch": keys("Print"), "FullScreenScreenShot": keys("Meta+Shift+X", "Shift+Print"),
            "RectangularRegionScreenShot": keys("Meta+Shift+S")})
        reordered = json.loads(state.read_text())
        reordered["FullScreenScreenShot"].reverse()
        state.write_text(json.dumps(reordered))
        self.assertEqual(self.review("", "--check").returncode, 0)

    def test_preview_cannot_install(self):
        with self.assertRaises(subprocess.CalledProcessError):
            self.deploy("--preview-os", "linuxmint")


if __name__ == "__main__":
    unittest.main()
