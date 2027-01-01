import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import build_web
from common import read_json


class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = Path(tempfile.mkdtemp()) / "web"
        build_web.build(cls.out)
        cls.text = (cls.out / "data.js").read_text(encoding="utf-8")
        cls.data = json.loads(cls.text[cls.text.index("{"):cls.text.rindex(";")])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.out.parent)

    def test_answers_headlines_and_guesses_are_not_readable(self):
        for n in (1, 2, 3):
            puzzle = read_json(ROOT / "final" / f"final-{n}.json")
            for word in puzzle["words"]:
                self.assertIsNone(re.search(rf"\b{word['answer']}\b", self.text), word["answer"])
                self.assertNotIn(word["source"]["title"], self.text)
                self.assertNotIn(word["source"]["url"], self.text)

    def test_nothing_was_changed(self):
        for puzzle in self.data["puzzles"]:
            real = read_json(ROOT / "final" / f"{puzzle['id']}.json")
            secret = build_web.unscramble(puzzle["secret"])
            self.assertEqual(secret["plays"], real["plays"])
            self.assertEqual([(w["id"], w["clue"], secret["answers"][w["id"]], secret["sources"][w["id"]]["url"]) for w in puzzle["words"]],
                             [(w["id"], w["clue"], w["answer"], w["source"]["url"]) for w in real["words"]])

    def test_real_results_are_shown(self):
        log = read_json(ROOT / "runs" / "train" / "improvement_log.json")
        self.assertEqual([r["scores"] for r in self.data["rounds"]], [e["scores"] for e in log])
        self.assertEqual((self.data["final"]["learned"], self.data["final"]["starting"]), (0.667, 0.556))
        self.assertIn("The learned settings lost to the starting settings", (self.out / "app.js").read_text(encoding="utf-8"))
        checked = [c["came_true"] for r in self.data["rounds"] for c in r["changes"] if c["came_true"] is not None]
        self.assertEqual((sum(checked), len(checked)), (5, 12))

    def test_keys_and_article_text_are_found(self):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder)
        (folder / "a.js").write_text("k='" + "AI" + "za" + "FAKE" * 9 + "'")
        news = folder / "root" / "data" / "news"
        news.mkdir(parents=True)
        story = "This is a made-up story about a very quiet village and its brass band. " * 3
        (news / "d.json").write_text(json.dumps({"articles": [{"title": "Band", "text": story}]}))
        site = folder / "site"
        site.mkdir()
        (site / "b.html").write_text(f"<p>{story}</p>")
        self.assertIn("API key", build_web.find_problems(folder, folder)[0])
        self.assertEqual(build_web.find_problems(site, folder / "root"), ["b.html: contains article text"])

    def test_web_folder_is_up_to_date(self):
        names = lambda folder: {p.relative_to(folder).as_posix(): p.read_bytes().replace(b"\r\n", b"\n") for p in folder.rglob("*")
                                if p.is_file() and ".vercel" not in p.parts and p.name != ".gitignore"}
        self.assertEqual(names(ROOT / "web"), names(self.out), "run: python build_web.py")

    @unittest.skipUnless(shutil.which("node"), "Node is not installed")
    def test_game_rules(self):
        result = subprocess.run(["node", "--test", str(ROOT / "tests" / "test_game.js")], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout)


if __name__ == "__main__":
    unittest.main()
