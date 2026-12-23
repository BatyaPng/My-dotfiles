"""Check the Plasma layout lifecycle with real Git and GNU Stow."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
LAYOUT = ".config/plasma-org.kde.plasma.desktop-appletsrc"


@unittest.skipUnless(shutil.which("stow"), "requires GNU Stow")
class LayoutTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.repo = self.home / ".dotfiles"
        self.live = self.home / LAYOUT
        self.old = self.repo / LAYOUT
        self.template = self.repo / (LAYOUT + ".template")
        self.old.parent.mkdir(parents=True)
        self.live.parent.mkdir()
        for name in ("setup", ".stowrc", ".stow-local-ignore"):
            shutil.copy(ROOT / name, self.repo / name)
        self.template.write_text("[Containments][1]\nactivityId=@ACTIVITY@\nlaunchers=browser\n")
        self.command("git", "init", "-q")
        self.command("git", "add", "-f", ".")

    def command(self, *args, check=True):
        return subprocess.run(args, cwd=self.repo, check=check, capture_output=True, text=True,
                              env=dict(os.environ, HOME=str(self.home), XDG_CONFIG_HOME=str(self.live.parent)))

    def test_seed_save_repeat(self):
        activity = "11111111-2222-3333-4444-555555555555"
        (self.live.parent / "kactivitymanagerdrc").write_text(f"[activities]\n{activity}=Default\n")
        self.command("stow", ".")
        self.assertFalse(self.live.is_symlink())
        self.assertFalse((self.home / (LAYOUT + ".template")).is_symlink())
        self.command("./setup", "--dry-run", "--links-only")
        self.assertFalse(self.live.exists())
        self.command("./setup", "--links-only")
        self.assertFalse(self.live.is_symlink())
        self.assertIn(activity, self.live.read_text())
        changed = (f"[Containments][1]\nactivityId={activity}\nlaunchers=terminal\n"
                   f"Image=file://{self.home}/Pictures/Обои.jpg\n")
        self.live.write_text(changed + "positions=private\n[ScreenMapping]\nscreenMapping=private\n")
        original = self.live.read_bytes()
        self.command("./setup", "--links-only")
        self.command("./setup", "--save-kde", "--dry-run")
        self.assertIn("launchers=browser", self.template.read_text())
        self.command("./setup", "--save-kde")
        self.assertEqual(original, self.live.read_bytes())
        self.assertNotIn("private", self.template.read_text())
        self.assertIn("@HOME@/Pictures/Обои.jpg", self.template.read_text())
        self.live.unlink()
        self.command("./setup", "--links-only")
        self.assertEqual(self.live.read_text(), changed)

    def test_save_both_profiles_and_preserve_other_bindings(self):
        shortcuts = self.live.parent / "kglobalshortcutsrc"
        template = self.old.parent / "kglobalshortcutsrc.template"
        template.write_text("[plasmashell]\nactivate application launcher=Meta,,Launcher\n")
        self.command("stow", ".")
        self.assertFalse(shortcuts.is_symlink())
        self.assertFalse((shortcuts.parent / template.name).is_symlink())
        self.command("./setup", "--links-only")
        self.assertEqual(shortcuts.read_bytes(), template.read_bytes())
        self.assertFalse(shortcuts.is_symlink())
        self.live.write_text("[Containments][1]\nlaunchers=editor\n")
        original = self.template.read_bytes()
        shortcuts.unlink()
        self.assertNotEqual(self.command("./setup", "--save-kde", check=False).returncode, 0)
        self.assertEqual(self.template.read_bytes(), original)
        shortcuts.write_text(
            "[ActivityManager]\nswitch-to-activity-12345678-1111-2222-3333-444444444444=none,none,Default\n"
            "[plasmashell]\nactivate widget 12=none,none,Widget\nactivate widget 13=Ctrl+J,none,Custom\n"
            "[services][org.kde.spectacle.desktop]\nFullScreenScreenShot=Meta+Shift+A\\tShift+Print\n")
        live_data = shortcuts.read_bytes()
        self.command("./setup", "--links-only")
        self.command("./setup", "--save-kde", "--dry-run")
        self.assertIn("Launcher", template.read_text())
        self.command("./setup", "--save-kde")
        self.assertEqual(self.template.read_bytes(), self.live.read_bytes())
        self.assertNotIn("switch-to-activity", template.read_text())
        self.assertNotIn("widget 12", template.read_text())
        self.assertIn("widget 13=Ctrl+J", template.read_text())
        self.assertIn("Meta+Shift+A\\tShift+Print", template.read_text())
        self.assertEqual(shortcuts.read_bytes(), live_data)
        before = template.stat().st_ino
        self.command("./setup", "--save-kde")
        self.assertEqual(before, template.stat().st_ino)

    def test_migrate_shortcuts_while_kwin_caches_old_path(self):
        old = self.old.parent / "kglobalshortcutsrc"
        live = self.live.parent / old.name
        template = old.with_suffix(".template")
        template.write_text("[kwin]\nOverview=Meta+W\n")
        old.write_text("[kwin]\nOverview=Meta+K\n")
        live.symlink_to(old)
        self.command("./setup", "--links-only")
        self.assertFalse(live.is_symlink())
        self.assertIn("Meta+K", live.read_text())
        old.write_text("[kwin]\nOverview=Meta+T\n")
        self.command("./setup", "--links-only")
        self.assertIn("Meta+T", live.read_text())
        self.assertIn("Meta+W", template.read_text())
        self.command("./setup", "--save-kde")
        self.assertIn("Meta+T", template.read_text())

    def test_migrate_stow_link(self):
        self.old.write_text("launchers=local\n")
        self.live.symlink_to(os.path.relpath(self.old, self.live.parent))
        self.command("./setup", "--links-only")
        self.assertFalse(self.live.is_symlink())
        self.assertEqual(self.old.read_bytes(), self.live.read_bytes())
        self.old.write_text("replacement")
        self.command("./setup", "--links-only")
        self.assertEqual(self.live.read_text(), "launchers=local\n")

    def test_dangling_link_and_external_link(self):
        self.live.symlink_to(self.old)
        self.command("./setup", "--links-only")
        self.assertFalse(self.live.is_symlink())
        self.assertIn("launchers=browser", self.live.read_text())
        self.live.unlink()
        self.live.symlink_to(self.home / "external")
        self.command("./setup", "--links-only")
        self.assertTrue(self.live.is_symlink())
        self.assertFalse(self.live.exists())

    def test_missing_source_and_shared_branch(self):
        original = self.template.read_bytes()
        for text in (None, ""):
            if text is not None:
                self.live.write_text(text)
            self.assertNotEqual(self.command("./setup", "--save-kde", check=False).returncode, 0)
            self.assertEqual(self.template.read_bytes(), original)
        self.template.unlink()
        self.live.write_text("local")
        self.command("./setup", "--links-only")
        self.assertNotEqual(self.command("./setup", "--save-kde", check=False).returncode, 0)
        self.assertEqual(self.live.read_text(), "local")
        self.assertFalse(self.template.exists())
