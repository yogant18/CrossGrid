"""The learning step. After each round it reads the plays and changes the policy.

The LLM reads the evidence and proposes changes. Code does the counting,
checks last round's predictions, and limits every change.
"""
import copy
import re

from player import PERSONAS

TARGET = (5, 6)
TOPICS = ("sports", "entertainment", "current_affairs")
MAX_CHANGES, MAX_LESSONS, LESSON_LENGTH = 3, 10, 200

# setting: (lowest, highest, biggest change in one round, meaning)
SETTINGS = {
    **{f"topic_mix.{t}": (0.15, 0.6, 0.15, f"share of the 8 answers that come from {t} stories") for t in TOPICS},
    **{f"clue_directness.{t}": (1, 5, 1, f"how direct clues for {t} answers are: 1 very indirect, 5 very direct")
       for t in TOPICS},
    "headline_share": (0, 1, 0.25, "share of the 8 answers that can be seen in a headline; everybody sees all headlines"),
    "familiarity": (2, 5, 1, "how well known the answers are: 1 almost nobody knows the word, 5 everybody does"),
    "max_length": (5, 9, 2, "longest answer allowed, in letters"),
    "target_crossings": (7, 11, 2, "wanted number of crossing letters; crossings give letters to the solver"),
}

LEARN_SYSTEM = """You improve a news crossword creator after each round.
Three personas play every puzzle. Each one reads full stories on its own topic and only headlines on the rest.
Goal: every persona solves 5 or 6 of the 8 words. Fewer means too hard, more means too easy.
You cannot change the player. You can only change the creator's settings and its clue-writing lessons.

Read the evidence from all rounds. Work out which kinds of words each persona solved, missed or never tried, and why.
Then check "last_predictions": keep, adjust or reverse each earlier change, based on what really happened.
Then propose at most 3 small changes for the next round. Propose none if all scores are already 5 or 6.
Different news and luck also move the scores, so do not trust one single result too much.

For each change give:
- "setting": one name from "settings", or "add_lesson", or "remove_lesson"
- "number": the new value of the setting (use 0 for lessons)
- "lesson": for add_lesson, one short general rule for writing clues; for remove_lesson, the exact old lesson; else ""
- "evidence": the exact results that support it
- "reason": why the change should help
- "prediction": the persona it affects most, and the lowest and highest score you expect next round.
Lessons must be general. Never name an answer, a person or a story in a lesson."""


# ---------- counting ----------

def distance(score):
    """How far a score is from 5-6. Scores of 5 and 6 count as 0."""
    return max(TARGET[0] - score, 0, score - TARGET[1])


def average_distance(scores):
    return round(sum(distance(s) for s in scores.values()) / len(scores), 3)


def scores_of(puzzle):
    return {p["persona"]: p["words_solved"] for p in puzzle["plays"]}


def word_results(puzzle, info):
    """Join each word's features with what every persona did."""
    rows = []
    for word in info["words"]:
        results = {}
        for play in puzzle["plays"]:
            guess = next((a["guess"] for a in play["attempts"] if a["word"] == word["id"]), None)
            results[play["persona"]] = ("not tried" if guess is None else "solved" if guess == word["answer"]
                                        else "no guess" if guess == "" else f"wrong: {guess}")
        rows.append({**word, "results": results})
    return rows


def solve_rates(rounds):
    """For each persona and feature: solved / all words, over all rounds so far."""
    table = {}
    for persona in PERSONAS:
        counts = {}
        for r in rounds:
            for w in r["words"]:
                for feature in (f"topic={w['topic']}", f"in_headline={w['in_headline']}",
                                f"familiarity={w['familiarity']}", f"directness={w['directness']}",
                                f"topic={w['topic']}, in_headline={w['in_headline']}"):
                    solved, total = counts.get(feature, (0, 0))
                    counts[feature] = (solved + (w["results"][persona] == "solved"), total + 1)
        table[persona] = {f: f"{s} of {n}" for f, (s, n) in sorted(counts.items())}
    return table


def check_predictions(changes, scores):
    """Compare last round's predictions with the new scores."""
    checked = []
    for change in changes:
        p = change["prediction"]
        actual = scores[p["persona"]]
        checked.append({"setting": change["setting"], "old": change["old"], "new": change["new"],
                        "prediction": p, "actual": actual, "came_true": p["low"] <= actual <= p["high"]})
    return checked


# ---------- changing the policy safely ----------

def get_setting(policy, name):
    top, _, topic = name.partition(".")
    return policy[top][topic] if topic else policy[top]


def set_setting(policy, name, value):
    top, _, topic = name.partition(".")
    if top == "topic_mix":  # the three shares must always add up to 1
        others = [t for t in TOPICS if t != topic]
        rest = sum(policy[top][t] for t in others)
        for t in others:
            policy[top][t] = round(policy[top][t] / rest * (1 - value), 4)
    if topic:
        policy[top][topic] = value
    else:
        policy[top] = value


def lesson_problem(lesson, policy, banned):
    if not 10 <= len(lesson) <= LESSON_LENGTH:
        return "lesson too short or too long"
    if lesson in policy["lessons"] or len(policy["lessons"]) >= MAX_LESSONS:
        return "lesson already there, or no room"
    # Only words written like a name or an answer count, not normal small words.
    named = {w.upper() for w in re.findall(r"\b[A-Z][A-Za-z]+\b", lesson[1:])}
    if named & banned:
        return "lesson names an old answer"
    return None


def apply_changes(policy, proposed, banned_words=()):
    """Return (new policy, applied changes, rejected changes)."""
    new, applied, rejected = copy.deepcopy(policy), [], []
    new["version"] += 1
    banned = {w.upper() for w in banned_words}
    touched = set()
    for change in proposed:
        name, p = change["setting"], change["prediction"]
        why = None
        if len(applied) >= MAX_CHANGES:
            why = "more than 3 changes"
        elif not all(str(change[k]).strip() for k in ("evidence", "reason")):
            why = "no evidence or reason"
        elif p["persona"] not in PERSONAS or not 0 <= p["low"] <= p["high"] <= 8:
            why = "prediction cannot be checked"
        elif name.partition(".")[0] in touched and name.partition(".")[0] == "topic_mix":
            why = "only one topic_mix change per round"
        elif name in touched:
            why = "same setting changed twice"
        elif name == "add_lesson":
            why = lesson_problem(change["lesson"], new, banned)
        elif name == "remove_lesson":
            why = None if change["lesson"] in new["lessons"] else "no such lesson"
        elif name not in SETTINGS:
            why = "unknown setting"
        if why:
            rejected.append({"setting": name, "why": why, "asked": change["lesson"] or change["number"]})
            continue

        done = {k: change[k] for k in ("setting", "evidence", "reason", "prediction")}
        if name == "add_lesson":
            new["lessons"].append(change["lesson"])
            done.update(old=None, new=change["lesson"])
        elif name == "remove_lesson":
            new["lessons"].remove(change["lesson"])
            done.update(old=change["lesson"], new=None)
        else:
            low, high, step, _ = SETTINGS[name]
            old = get_setting(new, name)
            value = max(low, min(high, max(old - step, min(old + step, change["number"]))))
            value = round(value, 4) if step < 1 else int(round(value))
            if value == old:
                rejected.append({"setting": name, "why": "no real change", "asked": change["number"]})
                continue
            set_setting(new, name, value)
            done.update(old=old, new=value)
            if value != change["number"]:
                done["asked"] = change["number"]  # code limited the size of the change
        touched |= {name, name.partition(".")[0]} if "topic_mix" in name else set() if "lesson" in name else {name}
        applied.append(done)
    return new, applied, rejected


# ---------- the learning step ----------

def learn(policy, rounds, last_changes, llm):
    """rounds: every round so far, oldest first. Returns (new policy, log entry parts)."""
    checked = check_predictions(last_changes, rounds[-1]["scores"])
    data = {
        "personas": {name: {"reads_full_stories_on": p["reads"], "gives_up_after_misses_in_a_row": p["gives_up_after"]}
                     for name, p in PERSONAS.items()},
        "settings": {name: {"now": get_setting(policy, name), "lowest": low, "highest": high,
                            "biggest_change": step, "meaning": meaning}
                     for name, (low, high, step, meaning) in SETTINGS.items()},
        "lessons_now": policy["lessons"],
        "solve_rates_all_rounds": solve_rates(rounds),
        "last_predictions": checked,
        "rounds": rounds,
    }
    text = {"type": "string"}
    change = {"type": "object",
              "required": ["setting", "number", "lesson", "evidence", "reason", "prediction"],
              "properties": {
                  "setting": {"type": "string", "enum": [*SETTINGS, "add_lesson", "remove_lesson"]},
                  "number": {"type": "number"}, "lesson": text, "evidence": text, "reason": text,
                  "prediction": {"type": "object", "required": ["persona", "low", "high"], "properties": {
                      "persona": {"type": "string", "enum": list(PERSONAS)},
                      "low": {"type": "integer"}, "high": {"type": "integer"}}}}}
    schema = {"type": "object", "required": ["what_happened", "review_of_last_changes", "changes"], "properties": {
        "what_happened": text, "review_of_last_changes": text, "changes": {"type": "array", "items": change}}}
    answer = llm.ask("learn", LEARN_SYSTEM, data, schema)
    old_answers = [w["answer"] for r in rounds for w in r["words"]]
    new_policy, applied, rejected = apply_changes(policy, answer["changes"], old_answers)
    return new_policy, {"what_happened": answer["what_happened"], "last_predictions": checked,
                        "review_of_last_changes": answer["review_of_last_changes"],
                        "changes": applied, "rejected_changes": rejected}


# ---------- the improvement log ----------

def log_as_markdown(entries):
    lines = ["# Improvement log", "", "Written by the program. Target: every persona solves 5 or 6 of 8.", "",
             "| Round | News date | Policy | " + " | ".join(PERSONAS) + " | Average distance from 5-6 |",
             "|---|---|---|" + "---|" * (len(PERSONAS) + 1)]
    for e in entries:
        lines.append(f"| {e['round']} | {e['news_date']} | v{e['policy_used']} | "
                     + " | ".join(str(e["scores"][p]) for p in PERSONAS) + f" | {e['distance']} |")
    for e in entries:
        lines += ["", f"## Round {e['round']}: news of {e['news_date']}", "",
                  f"- Player hash: `{e['player_hash']}`", f"- What happened: {e['what_happened']}"]
        for p in e["last_predictions"]:
            q = p["prediction"]
            lines.append(f"- Last prediction ({p['setting']}): {q['persona']} scores {q['low']}-{q['high']}. "
                         f"Real score: {p['actual']}. {'Came true' if p['came_true'] else 'Did not come true'}.")
        lines.append(f"- Review of the last changes: {e['review_of_last_changes']}")
        for c in e["changes"]:
            q = c["prediction"]
            lines += [f"- **Changed {c['setting']}**: {c['old']} -> {c['new']}", f"  - Evidence: {c['evidence']}",
                      f"  - Reason: {c['reason']}",
                      f"  - Prediction: {q['persona']} scores {q['low']}-{q['high']} next round"]
        if not e["changes"]:
            lines.append("- No change to the policy.")
        for c in e["rejected_changes"]:
            lines.append(f"- Rejected by code: {c['setting']} ({c['why']})")
    return "\n".join(lines) + "\n"
