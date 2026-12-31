import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from common import StopRun, read_json
from llm import LLM
from news import clean_text, get_news, is_complete, prepare, topic_from_rules

CONFIG = read_json(ROOT / "config.json")
SCHEMA = {"type": "object"}


def reply(answer, status="completed"):
    return 200, {"status": status, "usage": {"total_tokens": 5}, "steps": [
        {"type": "thought"}, {"type": "model_output", "content": [{"type": "text", "text": answer}]}]}


def error(status, code):
    return status, {"error": {"code": code, "message": "x"}}


class LLMTests(unittest.TestCase):
    def make(self, *replies):
        self.sent, self.slept = [], []
        replies = iter(replies)

        def send(body):
            self.sent.append(body)
            return next(replies)
        self.folder = Path(tempfile.mkdtemp())
        return LLM(CONFIG, self.folder, send, self.slept.append)

    def test_uses_the_fixed_model_and_caches(self):
        llm = self.make(reply('{"a": 1}'))
        self.assertEqual(llm.ask("clues", "s", {}, SCHEMA), {"a": 1})
        self.assertEqual(llm.ask("clues", "s", {}, SCHEMA), {"a": 1})  # from the cache
        self.assertEqual([b["model"] for b in self.sent], ["gemini-helium"])

    def test_tag_makes_a_separate_play(self):
        llm = self.make(reply('{"a": 1}'), reply('{"a": 2}'))
        llm.ask("player", "s", {}, SCHEMA)
        self.assertEqual(llm.ask("player", "s", {}, SCHEMA, tag="play2"), {"a": 2})

    def test_retries_busy_and_broken_answers_and_counts_them(self):
        llm = self.make(error(503, "service_unavailable"), reply("not json"), reply("{}", "incomplete"),
                        error(429, "rate_limit_exceeded"), reply('{"ok": true}'))
        self.assertEqual(llm.ask("player", "s", {}, SCHEMA), {"ok": True})
        self.assertEqual(llm.used_today("gemini-3.5-flash-lite"), 5)

    def test_daily_quota_error_stops_at_once(self):
        llm = self.make(error(429, "quota_exceeded"))
        self.assertRaises(StopRun, llm.ask, "clues", "s", {}, SCHEMA)

    def test_our_own_daily_limit(self):
        llm = self.make(*[reply("{}")] * 25)
        for n in range(20):
            llm.ask("learn", "s", {"n": n}, SCHEMA)
        self.assertRaises(StopRun, llm.ask, "learn", "s", {"n": 99}, SCHEMA)
        self.assertEqual(len(self.sent), 20)

    def test_waits_between_calls(self):
        llm = self.make(reply("{}"), reply("{}"))
        llm.ask("clues", "s", {"n": 1}, SCHEMA)
        llm.ask("clues", "s", {"n": 2}, SCHEMA)
        self.assertAlmostEqual(self.slept[-1], 15, delta=0.5)

    def test_log_has_no_text(self):
        llm = self.make(reply('{"secret": "ANSWER"}'))
        llm.ask("clues", "s", {"text": "ARTICLE"}, SCHEMA)
        log = (self.folder / "logs" / "llm.jsonl").read_text()
        self.assertNotIn("ANSWER", log)
        self.assertNotIn("ARTICLE", log)


def raw(n, **changes):
    return {"id": f"{n:03}", "host": "argusenglish.in", "url": f"https://argusenglish.in/india/story-{n}",
            "title": f"Story number {n}", "text": "A full sentence here. " * 30,
            "published_at": "2026-12-23T10:00:00Z", **changes}


class FakeTopics:
    def ask(self, job, system, data, schema, tag=""):
        return {"topics": [{"id": h["id"], "topic": "current_affairs"} for h in data["headlines"]]}


class NewsTests(unittest.TestCase):
    def titles(self, *items):
        return [a["title"] for a in prepare(items, "2026-12-23", CONFIG, FakeTopics())]

    def test_indian_date_is_checked(self):
        # 18:30 UTC is midnight in India, so the first item is already the next day.
        self.assertEqual(self.titles(raw(1, published_at="2026-12-23T18:30:00Z"),
                                     raw(2, published_at="2026-12-22T18:30:00Z")), ["Story number 2"])

    def test_bad_items_are_dropped(self):
        self.assertEqual(self.titles(
            raw(1), raw(2, title="Story number 1"), raw(3, text=None), raw(4, text="short"),
            raw(5, title="Horoscope today"), raw(6, host="www.newsx.com")), ["Story number 1"])

    def test_site_name_is_removed_from_the_headline(self):
        self.assertEqual(self.titles(raw(1, title="Senate votes | Common Dreams")), ["Senate votes"])

    def test_wire_copy_is_dropped_for_voa(self):
        text = "Some information came from Reuters. " * 20
        self.assertEqual(self.titles(raw(1, host="www.voanews.com", text=text)), [])

    def test_topic_rules(self):
        self.assertEqual(topic_from_rules("https://a.in/sports/x", "Big day", None), "sports")
        self.assertEqual(topic_from_rules("https://a.in/india/x", "Minister speaks", None), "current_affairs")
        self.assertIsNone(topic_from_rules("https://a.in/india/x", "A quiet day", None))
        self.assertEqual(topic_from_rules("https://a.in/x", "Minister speaks", "sports"), "sports")

    def test_text_is_cut_at_a_sentence_and_links_removed(self):
        self.assertEqual(clean_text("One two three four. Five six https://x.com/a seven.", 30),
                         "One two three four.")
        self.assertNotIn("http", clean_text("See https://x.com now", 100))

    def test_day_is_complete_24_hours_after_it_ends(self):
        self.assertFalse(is_complete("2026-12-30", datetime(2026, 12, 31, 18, 29, tzinfo=timezone.utc)))
        self.assertTrue(is_complete("2026-12-30", datetime(2026, 12, 31, 18, 30, tzinfo=timezone.utc)))

    def test_too_few_articles_stops_and_saved_day_is_reused(self):
        folder = Path(tempfile.mkdtemp())
        self.assertRaises(StopRun, get_news, "2026-12-23", CONFIG, FakeTopics(), folder, lambda d, h: [])
        items = [raw(n, url=f"https://a.in/{s}/{n}") for n, s in
                 enumerate(["sports"] * 5 + ["movies"] * 5 + ["politics"] * 5)]
        first = get_news("2026-12-23", CONFIG, FakeTopics(), folder,
                         lambda d, h: items if h == "argusenglish.in" else [])
        self.assertEqual(first["counts"]["sports"], 5)
        self.assertEqual(get_news("2026-12-23", CONFIG, None, folder, None), first)


if __name__ == "__main__":
    unittest.main()
