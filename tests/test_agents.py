import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "brief"), str(ROOT / "tests")]

import check_puzzle
import creator
import run
from common import StopRun, read_json, write_json
from creator import CreatorFailed, check_candidates, clue_problem, create_puzzle, same_family
from fakes import FakeLLM, fake_news
from game import make_view, play
from learner import apply_changes, average_distance, check_predictions, distance
from player import PERSONAS, player_hash

creator.RESTARTS = 10  # fewer than in a real run, to keep the tests fast
CONFIG = read_json(ROOT / "config.json")
POLICY = read_json(ROOT / "policy_v0.json")
SAMPLE = read_json(ROOT / "brief" / "sample_puzzle.json")
DAY = "2026-12-23"
ALWAYS = lambda persona, turn, word: True
NEVER = lambda persona, turn, word: False


def sample_llm(solves):
    llm = FakeLLM(solves)
    llm.answers = {w["clue"]: w["answer"] for w in SAMPLE["words"]}
    return llm


class PlayerTests(unittest.TestCase):
    def test_miss_limits(self):
        for persona, limit in (("sports_fan", 3), ("entertainment_fan", 4), ("current_affairs_fan", 6)):
            result = play(SAMPLE, [], persona, sample_llm(NEVER))
            self.assertEqual((len(result["attempts"]), result["gave_up"], result["words_solved"]), (limit, True, 0))

    def test_correct_guess_resets_misses(self):
        # Right on every third turn: the sports fan never misses 3 in a row.
        result = play(SAMPLE, [], "sports_fan", sample_llm(lambda p, turn, w: turn % 3 == 2))
        self.assertEqual((len(result["attempts"]), result["gave_up"], result["words_solved"]), (8, False, 2))

    def test_plays_pass_the_official_checker(self):
        for solves in (ALWAYS, NEVER, lambda p, turn, w: turn % 2 == 0, lambda p, turn, w: turn < 5):
            puzzle = copy.deepcopy(SAMPLE)
            puzzle["plays"] = [play(puzzle, [], p, sample_llm(solves)) for p in PERSONAS]
            self.assertEqual(check_puzzle.check(puzzle), [])

    def test_illegal_choice_is_a_miss(self):
        class Bad:
            def ask(self, *a, **k):
                return {"word": "99Z", "guess": "HELLO"}
        result = play(SAMPLE, [], "sports_fan", Bad())
        self.assertEqual([a["guess"] for a in result["attempts"]], ["", "", ""])

    def test_reading_access(self):
        articles = fake_news(DAY)["articles"]
        for persona, rules in PERSONAS.items():
            view = make_view(SAMPLE, articles, persona, [])
            own = [a for a in articles if a["topic"] == rules["reads"]]
            others = [a for a in articles if a["topic"] != rules["reads"]]
            self.assertEqual([s["text"] for s in view.full_stories], [a["text"] for a in own])
            self.assertEqual(view.headlines_only, [a["title"] for a in others])

    def test_only_correct_answers_give_letters(self):
        view = make_view(SAMPLE, [], "sports_fan", [{"word": "1D", "guess": "TRAILER"}, {"word": "2D", "guess": "TICKET"}])
        patterns = {w["word"]: w["pattern"] for w in view.words_left}
        self.assertEqual(patterns["3A"], "A____")  # crosses TRAILER
        self.assertEqual(patterns["7A"], "_____")  # crosses WICKET, which was not solved

    def test_nothing_secret_in_the_prompt(self):
        puzzle, _ = create_puzzle("t", fake_news(DAY), POLICY, FakeLLM(ALWAYS))
        llm = FakeLLM(NEVER)
        llm.answers = {w["clue"]: w["answer"] for w in puzzle["words"]}
        for persona in PERSONAS:
            play(puzzle, [], persona, llm)  # no articles, so any answer in the prompt is a leak
        self.assertEqual(len(llm.calls), 3 + 4 + 6)
        for _, system, data in llm.calls:
            text = (system + json.dumps(data)).upper()
            for word in puzzle["words"]:
                self.assertNotIn(word["answer"], text)
                self.assertNotIn(word["source"]["url"].upper(), text)
            for secret in ("SECRETLINK", "HTTP", "SOURCE", "DIRECTNESS", "FAMILIARITY", "HEADLINE_SHARE", "POLICY"):
                self.assertNotIn(secret, text)

    def test_links_never_reach_the_player_with_articles(self):
        view = make_view(SAMPLE, fake_news(DAY)["articles"], "sports_fan", [])
        self.assertNotIn("SECRETLINK", str(view))

    def test_no_memory_between_puzzles(self):
        first, second = sample_llm(ALWAYS), sample_llm(ALWAYS)
        play(SAMPLE, [], "sports_fan", first)
        other = copy.deepcopy(SAMPLE)
        other["words"][0]["clue"] = "another clue"
        first.answers["another clue"] = "TRAILER"
        play(other, [], "sports_fan", first)  # play something else in between
        before = len(first.calls)
        play(SAMPLE, [], "sports_fan", first)
        play(SAMPLE, [], "sports_fan", second)
        self.assertEqual(first.calls[before:], second.calls)

    def test_hash_changes_with_the_model(self):
        other = copy.deepcopy(CONFIG)
        other["models"]["player"] = "another-model"
        self.assertNotEqual(player_hash(CONFIG), player_hash(other))


class CreatorTests(unittest.TestCase):
    def test_puzzle_uses_the_days_news(self):
        news = fake_news(DAY)
        puzzle, info = create_puzzle("t", news, POLICY, FakeLLM(ALWAYS))
        by_url = {a["url"]: a for a in news["articles"]}
        for word in puzzle["words"]:
            article = by_url[word["source"]["url"]]
            self.assertIn(word["answer"].lower(), article["title"] + article["text"])
            self.assertEqual(word["topic"], article["topic"])
            self.assertIsNone(clue_problem(word["answer"], word["clue"]))  # the bad first clue was not used

    def test_word_without_a_good_clue_is_replaced(self):
        first, _ = create_puzzle("t", fake_news(DAY), POLICY, FakeLLM(ALWAYS))
        bad = first["words"][0]["answer"]
        second, info = create_puzzle("t", fake_news(DAY), POLICY, FakeLLM(ALWAYS, bad_clues=[bad]))
        self.assertNotIn(bad, [w["answer"] for w in second["words"]])
        self.assertEqual([d["answer"] for d in info["dropped"]], [bad])

    def test_gives_up_when_no_clue_is_ever_good(self):
        from word_pool import WORDS
        llm = FakeLLM(ALWAYS, bad_clues=[w["answer"] for w in WORDS])
        self.assertRaises(CreatorFailed, create_puzzle, "t", fake_news(DAY), POLICY, llm)

    def test_creator_never_calls_the_player(self):
        llm = FakeLLM(ALWAYS)
        create_puzzle("t", fake_news(DAY), POLICY, llm)
        self.assertEqual([c[0] for c in llm.calls], ["candidates", "clues", "fact_check"])

    def test_candidate_rules(self):
        article = {"id": "a", "topic": "sports", "title": "Captain wins the toss",
                   "text": "The bowler was happy. A fan died in a crash near the stadium. The bowlers cheered."}
        def keep(*answers):
            raw = [{"answer": a, "article_id": "a", "familiarity": 3} for a in answers]
            return [c["answer"] for c in check_candidates(raw, [article], POLICY)]
        self.assertEqual(keep("captain", "BOWLER", "BOWLERS", "WICKET", "STADIUM", "THE", "TWO WORDS"),
                         ["CAPTAIN", "BOWLER"])

    def test_clue_rules(self):
        self.assertEqual(clue_problem("VOTED", "Voters did this on a sunny Sunday"), "contains a word from the same family")
        self.assertEqual(clue_problem("TART", "They start to bake it slowly"), "contains the answer")
        self.assertEqual(clue_problem("OVEN", "He died near this hot kitchen box"), "sad topic")
        self.assertIsNone(clue_problem("THEATRE", "The place where plays are seen"))
        self.assertTrue(same_family("ELECT", "ELECTION"))
        self.assertFalse(same_family("ACTOR", "ACTION"))

    def test_policy_changes_the_next_puzzle(self):
        def headline_words(share):
            policy = {**POLICY, "headline_share": share}
            _, info = create_puzzle("t", fake_news(DAY), policy, FakeLLM(ALWAYS))
            return sum(w["in_headline"] for w in info["words"])
        self.assertGreater(headline_words(1.0), headline_words(0.0))

        def familiarity(wanted):
            _, info = create_puzzle("t", fake_news(DAY), {**POLICY, "familiarity": wanted}, FakeLLM(ALWAYS))
            return sum(w["familiarity"] for w in info["words"])
        self.assertGreater(familiarity(5), familiarity(2))

        llm = FakeLLM(ALWAYS)
        policy = {**POLICY, "lessons": ["Use one number from the story."], "max_length": 5, "familiarity": 5,
                  "clue_directness": {"sports": 5, "entertainment": 1, "current_affairs": 1}}
        puzzle, _ = create_puzzle("t", fake_news(DAY), policy, llm)
        data = {job: d for job, _, d in llm.calls}
        self.assertEqual(data["clues"]["lessons"], policy["lessons"])
        self.assertTrue(any("very direct" in w["directness"] for w in data["clues"]["words"]))
        self.assertEqual(data["candidates"]["max_length"], 5)
        self.assertLessEqual(max(len(w["answer"]) for w in puzzle["words"]), 5)


def change(setting, number=0, lesson="", **more):
    return {"setting": setting, "number": number, "lesson": lesson, "evidence": "e", "reason": "r",
            "prediction": {"persona": "sports_fan", "low": 5, "high": 6}, **more}


class LearnerTests(unittest.TestCase):
    def test_distance(self):
        self.assertEqual([distance(s) for s in range(9)], [5, 4, 3, 2, 1, 0, 0, 1, 2])
        self.assertEqual(average_distance({"a": 5, "b": 8, "c": 4}), 1.0)

    def test_changes_are_limited(self):
        new, applied, _ = apply_changes(POLICY, [change("familiarity", 5), change("headline_share", -9)])
        self.assertEqual((new["familiarity"], new["headline_share"], new["version"]), (4, 0.25, 1))
        self.assertEqual(applied[0]["asked"], 5)
        self.assertEqual(POLICY["familiarity"], 3)  # the old version is untouched

    def test_topic_mix_always_adds_up_to_one(self):
        new, _, rejected = apply_changes(POLICY, [change("topic_mix.sports", 0.6), change("topic_mix.entertainment", 0.6)])
        self.assertAlmostEqual(sum(new["topic_mix"].values()), 1, places=2)
        self.assertAlmostEqual(new["topic_mix"]["sports"], 0.4833)
        self.assertEqual(rejected[0]["why"], "only one topic_mix change per round")

    def test_bad_changes_are_rejected(self):
        cases = [change("player_prompt", 1), change("familiarity", 4, evidence=" "), change("familiarity", 3),
                 change("familiarity", 4, prediction={"persona": "me", "low": 5, "high": 6}),
                 change("add_lesson", lesson="Always write clues like the one for WICKET."),
                 change("add_lesson", lesson="x" * 500), change("remove_lesson", lesson="not there")]
        for case in cases:
            new, applied, rejected = apply_changes(POLICY, [case], ["WICKET"])
            self.assertEqual((applied, len(rejected)), ([], 1), case)

    def test_at_most_three_changes(self):
        four = [change("familiarity", 4), change("headline_share", 0.6), change("max_length", 8), change("target_crossings", 9)]
        _, applied, rejected = apply_changes(POLICY, four)
        self.assertEqual((len(applied), rejected[0]["why"]), (3, "more than 3 changes"))

    def test_lessons_can_be_added_and_removed(self):
        lesson = "Use one number from the story."
        new, _, _ = apply_changes(POLICY, [change("add_lesson", lesson=lesson)], ["NUMB"])
        self.assertEqual(new["lessons"], [lesson])
        self.assertEqual(apply_changes(new, [change("remove_lesson", lesson=lesson)])[0]["lessons"], [])

    def test_predictions_are_checked_by_code(self):
        made = [{"setting": "familiarity", "old": 3, "new": 4, "prediction": {"persona": "sports_fan", "low": 5, "high": 6}}]
        self.assertTrue(check_predictions(made, {"sports_fan": 5})[0]["came_true"])
        self.assertFalse(check_predictions(made, {"sports_fan": 7})[0]["came_true"])


class FullRunTests(unittest.TestCase):
    """The whole project with fake news and a fake LLM."""

    def setUp(self):
        self.base = Path(tempfile.mkdtemp())
        self.days = []

    def news(self, day, config, llm):
        self.days.append(day)
        return fake_news(day)

    def train(self, llm):
        return run.train(CONFIG, llm, self.base / "train", self.news)

    def test_five_rounds_too_hard_too_easy_and_one_persona(self):
        cases = {"hard": (NEVER, 1.0), "easy": (ALWAYS, 0.0),
                 "one": (lambda p, turn, w: turn < (5 if p != "sports" else 1), 1.0)}
        for name, (solves, last_share) in cases.items():
            with self.subTest(name):
                self.base = Path(tempfile.mkdtemp())
                entries = self.train(FakeLLM(solves))
                self.assertEqual([e["news_date"] for e in entries], CONFIG["training_dates"])
                self.assertEqual([e["policy_used"] for e in entries], [0, 1, 2, 3, 4])
                self.assertEqual(entries[-1]["new_policy"]["headline_share"], last_share)
                self.assertEqual(len({e["player_hash"] for e in entries}), 1)
                self.assertEqual(entries[0]["last_predictions"], [])
                self.assertEqual(len(entries[1]["last_predictions"]), len(entries[0]["changes"]))
                self.assertIn("Round 5", (self.base / "train" / "improvement_log.md").read_text(encoding="utf-8"))

    def test_no_change_when_on_target(self):
        entries = self.train(FakeLLM(lambda p, turn, w: turn < 5))
        self.assertEqual([e["distance"] for e in entries], [0] * 5)
        self.assertTrue(all(e["changes"] == [] for e in entries))

    def test_final_days_are_never_used_in_training(self):
        self.train(FakeLLM(ALWAYS))
        self.assertFalse(set(self.days) & set(run.final_dates(CONFIG)))
        self.assertEqual(run.final_dates({"submission_date": "2027-01-01"}), ["2026-12-29", "2026-12-30", "2026-12-31"])
        moved = {**CONFIG, "submission_date": "2026-12-29"}
        self.assertRaises(StopRun, run.check_dates, moved)

    def test_stop_and_resume_gives_the_same_result(self):
        whole = self.train(FakeLLM(ALWAYS))
        self.base = Path(tempfile.mkdtemp())
        answers = {}
        stops = 0
        for _ in range(40):  # a new "day" with 12 requests each time
            llm = FakeLLM(ALWAYS, stop_after=12)
            llm.answers = answers
            try:
                resumed = self.train(llm)
                break
            except StopRun:
                stops += 1
        self.assertGreater(stops, 5)
        self.assertEqual([e["new_policy"] for e in resumed], [e["new_policy"] for e in whole])

    def test_changed_settings_block_a_resume(self):
        self.train(FakeLLM(ALWAYS))
        changed = copy.deepcopy(CONFIG)
        changed["models"]["player"] = "another-model"
        self.assertRaises(StopRun, run.train, changed, FakeLLM(ALWAYS), self.base / "train", self.news)
        later = {**CONFIG, "submission_date": "2027-01-02"}  # allowed: only the final days move
        self.assertEqual(run.fingerprint(later), run.fingerprint(CONFIG))

    def test_final_and_compare(self):
        self.assertRaises(StopRun, run.final, CONFIG, None, self.base / "train", self.base / "final", self.news)
        self.train(FakeLLM(NEVER))
        llm = FakeLLM(lambda p, turn, w: turn < 5)
        run.final(CONFIG, llm, self.base / "train", self.base / "final", self.news)
        self.assertNotIn("learn", [c[0] for c in llm.calls])  # the policy is frozen
        for n in (1, 2, 3):
            puzzle = read_json(self.base / "final" / f"final-{n}.json")
            self.assertEqual(check_puzzle.check(puzzle), [])
            self.assertEqual(read_json(self.base / "final" / f"final-{n}.details.json")["policy_version"], 5)
        llm = FakeLLM(ALWAYS)
        run.compare(CONFIG, llm, self.base / "train", self.base / "final", self.base / "compare", self.news)
        self.assertNotIn("learn", [c[0] for c in llm.calls])
        self.assertEqual(read_json(self.base / "compare" / "results.json")["policy_version"], 0)


if __name__ == "__main__":
    unittest.main()
