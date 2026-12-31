import copy
import json
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "brief"), str(ROOT / "tests")]

import check_puzzle
from grid import build_grid, can_place, check_grid, place, score_grid
from word_pool import WORDS

SAMPLE = json.loads((ROOT / "brief" / "sample_puzzle.json").read_text(encoding="utf-8"))


def as_puzzle(grid, words):
    """Add clean dummy fields, so the official checker only judges the grid."""
    day = "2026-01-01"
    source = {"title": "t", "url": "http://x", "published_date": day}
    return {
        "puzzle_id": "test", "news_date": day, "grid": grid,
        "words": [{**w, "clue": "?", "source": source} for w in words],
        "plays": [{"persona": p, "attempts": [], "gave_up": False, "words_solved": 0}
                  for p in check_puzzle.LIMIT],
    }


class BuildTests(unittest.TestCase):
    def test_many_grids_pass_both_checkers(self):
        for seed in range(30):
            result = build_grid(random.Random(seed).sample(WORDS, 30), seed, restarts=50)
            self.assertTrue(result["ok"], result)
            self.assertEqual(check_grid(result["grid"], result["words"]), [])
            self.assertEqual(check_puzzle.check(as_puzzle(result["grid"], result["words"])), [])

    def test_same_seed_same_grid(self):
        a, b = build_grid(WORDS[:40], 7, 10), build_grid(WORDS[:40], 7, 10)
        self.assertEqual(a["grid"], b["grid"])

    def test_too_few_words(self):
        result = build_grid(WORDS[:7])
        self.assertEqual(result["reason"], "only 7 usable words, need 8")

    def test_duplicates_and_bad_words_do_not_count(self):
        bad = [{"answer": a, "topic": "sports"} for a in ("AB", "TOOLONGWORD", "TWO WORDS", "lower")]
        result = build_grid(WORDS[:7] + WORDS[:7] + bad)
        self.assertEqual(result["reason"], "only 7 usable words, need 8")

    def test_impossible_words_with_no_shared_letters(self):
        words = [{"answer": c * 3, "topic": "sports"} for c in "ABCDEFGH"]
        result = build_grid(words, restarts=20)
        self.assertFalse(result["ok"])
        self.assertIn("all restarts used", result["reason"])

    def test_time_limit(self):
        result = build_grid(WORDS, time_limit=0)
        self.assertFalse(result["ok"])
        self.assertIn("time limit reached", result["reason"])

    def test_topic_mix_changes_the_words(self):
        def sports_words(mix):
            words = build_grid(WORDS, 1, 100, topic_mix=mix)["words"]
            return sum(w["topic"] == "sports" for w in words)
        self.assertGreater(sports_words({"sports": 1}), sports_words({"entertainment": 1}))


class PlacementTests(unittest.TestCase):
    def setUp(self):
        self.cells = place({}, "ALBUM", 3, 2, "across")

    def test_legal_crossing(self):
        self.assertTrue(can_place(self.cells, "BUDGET", 3, 4, "down"))

    def test_side_by_side_words(self):
        self.assertFalse(can_place(self.cells, "ACTOR", 4, 2, "across"))

    def test_touching_end_to_end(self):
        self.assertFalse(can_place(self.cells, "TAX", 4, 3, "down"))

    def test_wrong_letter(self):
        self.assertFalse(can_place(self.cells, "TAX", 3, 4, "down"))

    def test_outside_grid(self):
        self.assertFalse(can_place(self.cells, "MINISTER", 3, 6, "down"))

    def test_word_on_top_of_same_word(self):
        self.assertFalse(can_place(self.cells, "ALBUM", 3, 2, "across"))


class ScoreTests(unittest.TestCase):
    def test_crossings_and_target(self):
        words = [{"topic": "sports"}] * 8
        mix = {"sports": 1}
        self.assertEqual(score_grid(9, words, mix, None), 9)
        self.assertEqual(score_grid(9, words, mix, 7), -2)

    def test_wrong_topic_costs_one(self):
        words = [{"topic": "sports"}] * 7 + [{"topic": "other"}]
        self.assertEqual(score_grid(9, words, {"sports": 1}, None), 8)


class AgreementTests(unittest.TestCase):
    """Our checker and the official one must give the same verdict."""

    def verdicts(self, grid, words):
        ours = not check_grid(grid, words)
        official = not check_puzzle.check(as_puzzle(grid, words))
        self.assertEqual(ours, official, (grid, words))
        return ours

    def test_sample_is_valid(self):
        self.assertTrue(self.verdicts(SAMPLE["grid"], SAMPLE["words"]))

    def test_named_breaks(self):
        def broken(change):
            puzzle = copy.deepcopy(SAMPLE)
            change(puzzle["grid"], puzzle["words"])
            self.assertFalse(self.verdicts(puzzle["grid"], puzzle["words"]))

        def disconnect(g, w):
            g[5] = "E#G#A#TOR"

        def extra_word(g, w):
            g[0] = "TO####W##"

        def wrong_number(g, w):
            w[0]["id"] = "9D"

        def duplicate(g, w):
            w[1]["answer"] = w[0]["answer"]

        def missing_word(g, w):
            w.pop()

        def short_row(g, w):
            g[0] = "T#####W#"

        def lower_case(g, w):
            g[0] = "t#####W##"

        for change in (disconnect, extra_word, wrong_number, duplicate,
                       missing_word, short_row, lower_case):
            with self.subTest(change.__name__):
                broken(change)

    def test_separate_islands_fail_only_on_connection(self):
        rows = {0: "CAT###DOG", 2: "BAT###PIG", 4: "HAT###COW", 6: "RAT###HEN"}
        grid = [rows.get(r, "#" * 9) for r in range(9)]
        words, number = [], 0
        for r, row in rows.items():
            for c in (0, 6):
                number += 1
                words.append({"id": f"{number}A", "direction": "across", "row": r + 1,
                              "col": c + 1, "answer": row[c:c + 3], "topic": "other"})
        self.assertFalse(self.verdicts(grid, words))
        self.assertEqual(check_grid(grid, words), ["words are not all connected"])

    def test_random_damage(self):
        rng, results = random.Random(0), []
        for i in range(1000):
            if i % 50 == 0:
                built = build_grid(rng.sample(WORDS, 30), i, restarts=50)
            grid, words = list(built["grid"]), copy.deepcopy(built["words"])
            r, c, kind = rng.randrange(9), rng.randrange(9), rng.randrange(3)
            if kind == 0:  # change one cell (sometimes to the same value)
                grid[r] = grid[r][:c] + rng.choice("#AET") + grid[r][c + 1:]
            elif kind == 1:  # move one listed word
                rng.choice(words)[rng.choice(["row", "col"])] = r + 1
            else:  # swap two rows
                grid[r], grid[c] = grid[c], grid[r]
            results.append(self.verdicts(grid, words))
        self.assertIn(True, results)
        self.assertIn(False, results)


if __name__ == "__main__":
    unittest.main()
