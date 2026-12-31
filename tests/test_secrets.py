"""Try to commit fake keys in a throwaway repo and check that git refuses."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Built from pieces, so this file does not trigger the hook itself.
FAKE_GOOGLE = "AI" + "za" + "FAKE" * 9
FAKE_NEWS = "fna_" + "live_" + "FAKE" * 5


class HookTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        shutil.copytree(ROOT / "hooks", self.folder / "hooks",
                        ignore=shutil.ignore_patterns("__pycache__"))
        self.git("init", "-q")
        self.git("config", "core.hooksPath", "hooks")
        self.git("config", "user.name", "test")
        self.git("config", "user.email", "test@example.com")

    def tearDown(self):
        shutil.rmtree(self.folder, ignore_errors=True)

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.folder, capture_output=True, text=True)

    def commit(self, name, text):
        (self.folder / name).write_text(text, encoding="utf-8")
        self.git("add", "-f", name)
        return self.git("commit", "-m", "test")

    def test_clean_file_is_allowed(self):
        result = self.commit("ok.py", "print('hello')")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_fake_keys_are_blocked_and_not_printed(self):
        for key in (FAKE_GOOGLE, FAKE_NEWS):
            result = self.commit("bad.py", f"x = '{key}'")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("COMMIT BLOCKED", result.stderr)
            self.assertNotIn(key, result.stdout + result.stderr)

    def test_env_file_is_blocked(self):
        self.assertIn("COMMIT BLOCKED", self.commit(".env", "A=1").stderr)

    def test_value_from_env_is_blocked_in_any_format(self):
        (self.folder / ".env").write_text("NEWS_API_KEY=" + "strange-format-123", encoding="utf-8")
        result = self.commit("notes.md", "the key is strange-format-123")
        self.assertIn("COMMIT BLOCKED", result.stderr)


if __name__ == "__main__":
    unittest.main()
