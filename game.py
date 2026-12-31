"""The game rules. Code, not the LLM, decides turns, misses and scores."""
import re

from player import PERSONAS, PlayerView, next_guess

STEP = {"across": (0, 1), "down": (1, 0)}


def cells_of(word):
    dr, dc = STEP[word["direction"]]
    return [(word["row"] + dr * i, word["col"] + dc * i) for i in range(len(word["answer"]))]


def make_view(puzzle, articles, persona, attempts):
    """Build what the player may see: no answers, no source links, no settings."""
    words = {w["id"]: w for w in puzzle["words"]}
    known, past = {}, []
    for attempt in attempts:
        word = words[attempt["word"]]
        correct = attempt["guess"] == word["answer"]
        past.append({**attempt, "correct": correct})
        if correct:  # only correct answers go into the grid
            known.update(zip(cells_of(word), word["answer"]))
    tried = {a["word"] for a in attempts}
    left = [{"word": w["id"], "direction": w["direction"], "length": len(w["answer"]),
             "pattern": "".join(known.get(cell, "_") for cell in cells_of(w)), "clue": w["clue"]}
            for w in puzzle["words"] if w["id"] not in tried]
    own_topic = PERSONAS[persona]["reads"]
    return PlayerView(
        full_stories=[{"headline": a["title"], "text": a["text"]}
                      for a in articles if a["topic"] == own_topic],
        headlines_only=[a["title"] for a in articles if a["topic"] != own_topic],
        words_left=left, past_guesses=past)


def play(puzzle, articles, persona, llm, tag=""):
    """One persona plays one puzzle. Returns the play in the official format."""
    limit = PERSONAS[persona]["gives_up_after"]
    answers = {w["id"]: w["answer"] for w in puzzle["words"]}
    attempts, misses, solved = [], 0, 0
    while len(attempts) < len(answers) and misses < limit:
        view = make_view(puzzle, articles, persona, attempts)
        word, guess = next_guess(view, persona, llm, tag)
        left = [w["word"] for w in view.words_left]
        if word not in left:  # not a legal choice: counts as an empty guess
            word, guess = left[0], ""
        guess = re.sub(r"[^A-Z]", "", guess.upper())
        attempts.append({"word": word, "guess": guess})
        if guess == answers[word]:
            solved, misses = solved + 1, 0
        else:
            misses += 1
    return {"persona": persona, "attempts": attempts,
            "gave_up": misses >= limit, "words_solved": solved}
