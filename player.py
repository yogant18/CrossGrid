"""The player agent. It never changes and it never sees the answers.

It only gets a PlayerView. Its model, prompt and settings are the same in every
round. player_hash() proves that.
"""
import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path

PERSONAS = {
    "sports_fan": {"reads": "sports", "gives_up_after": 3,
                   "about": "a sports fan who reads full stories about cricket, football and other sports"},
    "entertainment_fan": {"reads": "entertainment", "gives_up_after": 4,
                          "about": "an entertainment fan who reads full stories about films, music and celebrities"},
    "current_affairs_fan": {"reads": "current_affairs", "gives_up_after": 6,
                            "about": "a current affairs fan who reads full stories about politics, business and tech"},
}

SYSTEM = """You are {about}.
You read today's news and now you are solving a news crossword, one word at a time.
"full_stories" are the articles you read. "headlines_only" are stories where you saw just the headline.
Use only what you read and the general knowledge of an ordinary person.
In "pattern", a letter is already known and "_" is still empty.
Choose the word you feel most sure about from "words_left" and give one guess.
The guess must be a single word that fits the length and the known letters.
If you do not know any of the words, choose one and return an empty guess."""


@dataclass
class PlayerView:
    """Everything the player may see on one turn."""
    full_stories: list    # [{"headline", "text"}]
    headlines_only: list  # ["headline"]
    words_left: list      # [{"word", "direction", "length", "pattern", "clue"}]
    past_guesses: list    # [{"word", "guess", "correct"}]


def next_guess(view, persona, llm, tag=""):
    """Ask for one move. Returns (word id, guess)."""
    ids = [w["word"] for w in view.words_left]
    schema = {"type": "object", "required": ["word", "guess"], "properties": {
        "word": {"type": "string", "enum": ids}, "guess": {"type": "string"}}}
    system = SYSTEM.format(about=PERSONAS[persona]["about"])
    move = llm.ask("player", system, asdict(view), schema, tag=tag)
    return str(move.get("word", "")), str(move.get("guess", ""))


def player_hash(config):
    """Changes if the player's code, prompt, model or thinking level changes."""
    here = Path(__file__).resolve().parent
    parts = [(here / name).read_text(encoding="utf-8") for name in ("player.py", "game.py")]
    parts += [config["models"]["player"], config["thinking"]["player"]]
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:16]
