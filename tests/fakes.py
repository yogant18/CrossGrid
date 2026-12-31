"""Fake news and a fake LLM, so tests use no quota and no internet."""
import random

from common import StopRun
from news import TOPICS
from word_pool import POOL


def fake_news(day, config=None, llm=None):
    rng, articles = random.Random(day), []
    for topic in TOPICS[:3]:
        words = [w for w in POOL[topic].split() if len(w) <= 9]
        rng.shuffle(words)
        for n in range(12):
            a, b, c = words[n * 3:n * 3 + 3]
            articles.append({"id": f"{topic}-{n}", "topic": topic, "published_date": day, "host": "x.com",
                             "title": f"Big {a.lower()} story number {n}", "url": f"https://x.com/SECRETLINK/{topic}/{n}",
                             "text": f"The {b.lower()} was a surprise. Fans liked the {c.lower()} too."})
    return {"news_date": day, "articles": articles}


class FakeLLM:
    """solves(persona, turn, word) -> True if the fake player should get this word right."""

    def __init__(self, solves, stop_after=None, bad_clues=()):
        self.solves, self.stop_after, self.bad_clues = solves, stop_after, set(bad_clues)
        self.calls, self.answers, self.changes = [], {}, []

    def ask(self, job, system, data, schema, tag=""):
        if self.stop_after is not None and len(self.calls) >= self.stop_after:
            raise StopRun("fake daily limit")
        self.calls.append((job, system, data))
        return getattr(self, job)(system, data, schema)

    def candidates(self, system, data, schema):
        found = []
        for a in data["articles"]:
            for word in (a["headline"] + " " + a["text"]).upper().replace(".", "").split():
                if word in POOL[a["topic"]].split():
                    found.append({"answer": word, "article_id": a["id"], "familiarity": 2 + len(word) % 4})
        return {"candidates": found}

    def clues(self, system, data, schema):
        out = []
        for n, w in enumerate(data["words"]):
            clue = f"Puzzling thing seen in item {len(self.calls)}x{n} today"
            self.answers[clue] = w["answer"]
            out.append({"answer": w["answer"], "clue": f"It is {w['answer']} of course", "backup": clue})
        return {"clues": out}

    def fact_check(self, system, data, schema):
        return {"results": [{"id": c["id"], "reason": "", "ok": c["answer"] not in self.bad_clues}
                            for c in data["clues"]]}

    def player(self, system, data, schema):
        word = data["words_left"][0]
        persona = next(p for p in ("sports", "entertainment", "current affairs") if f"{p} fan" in system)
        right = self.solves(persona, len(data["past_guesses"]), word)
        return {"word": word["word"], "guess": self.answers[word["clue"]].lower() if right else ""}

    def learn(self, system, data, schema):
        """Change something every round, in the direction the scores ask for."""
        scores = data["rounds"][-1]["scores"]
        persona = max(scores, key=lambda p: max(5 - scores[p], scores[p] - 6))
        up = 1 if scores[persona] < 5 else -1
        now = data["settings"]["headline_share"]["now"]
        change = {"lesson": "", "evidence": f"{persona} scored {scores[persona]}", "reason": "test",
                  "prediction": {"persona": persona, "low": 5, "high": 6}}
        changes = [] if 5 <= scores[persona] <= 6 else [
            {**change, "setting": "headline_share", "number": now + 0.25 * up},
            {**change, "setting": "familiarity", "number": 99 * up}]
        return {"what_happened": "fake", "review_of_last_changes": "fake", "changes": changes}
