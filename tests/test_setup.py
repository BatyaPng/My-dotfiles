"""Exercise deployment with a temporary HOME and the real GNU Stow."""
import os
from pathlib import Path
import shutil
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
        for name in (".bashrc", ".gitconfig", "dot-codex/config.toml",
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
        self.assertEqual((self.home / ".codex/config.toml").resolve(), self.repo / "dot-codex/config.toml")

    def test_existing_vault(self):
        vault = self.home / "Obsidian/.obsidian"
        vault.mkdir(parents=True)
        (vault / "private").write_text("local")
        self.deploy("--links-only")
        self.assertFalse(vault.is_symlink())
        self.assertTrue((vault / "app.json").is_symlink())
        self.assertEqual((vault / "private").read_text(), "local")

    def test_plan(self):
        before = set(self.home.iterdir())
        plan = self.deploy("--dry-run", "--full")
        self.assertIn("spectacle-warm install", plan)
        self.assertIn("kanata.service", plan)
        self.assertIn("docker.service", plan)
        self.assertEqual(set(self.home.iterdir()), before)


if __name__ == "__main__":
    unittest.main()
