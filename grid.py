"""Builds and checks 9x9 crossword grids. No LLM is used here.

How it works:
1. Put one random word near the middle.
2. Keep adding words that cross a word already in the grid.
3. If we get stuck, take the last word out and try another one (backtracking).
4. Start again many times with a different random order (restarts).
5. Score every valid grid and return the best one.
"""
import random
import re
import time

SIZE = 9
WORDS = 8
MAX_STEPS = 20  # placements tried in one restart; a crowded grid rarely recovers
STEP = {"across": (0, 1), "down": (1, 0)}
EVEN_MIX = {"sports": 1 / 3, "entertainment": 1 / 3, "current_affairs": 1 / 3}


# ---------- placing words ----------
# cells maps (row, col) -> (letter, set of directions using that cell)

def can_place(cells, answer, row, col, direction):
    """True if the word fits here without breaking a crossword rule."""
    dr, dc = STEP[direction]
    end_r, end_c = row + dr * (len(answer) - 1), col + dc * (len(answer) - 1)
    if row < 0 or col < 0 or end_r >= SIZE or end_c >= SIZE:
        return False
    # The cells just before and after the word must be empty.
    if (row - dr, col - dc) in cells or (end_r + dr, end_c + dc) in cells:
        return False
    for i, letter in enumerate(answer):
        r, c = row + dr * i, col + dc * i
        if (r, c) in cells:
            old_letter, directions = cells[(r, c)]
            if old_letter != letter or direction in directions:
                return False
        # A new letter must not touch letters at its sides,
        # because that would make an extra word.
        elif (r + dc, c + dr) in cells or (r - dc, c - dr) in cells:
            return False
    return True


def place(cells, answer, row, col, direction):
    """Return a new copy of the cells with this word added."""
    dr, dc = STEP[direction]
    new = dict(cells)
    for i, letter in enumerate(answer):
        spot = (row + dr * i, col + dc * i)
        old_directions = new[spot][1] if spot in new else set()
        new[spot] = (letter, old_directions | {direction})
    return new


def find_moves(cells, candidates, used):
    """List every legal way to add one unused word across an existing letter."""
    moves = set()
    for number, candidate in enumerate(candidates):
        if number in used:
            continue
        answer = candidate["answer"]
        for (r, c), (letter, directions) in cells.items():
            if len(directions) == 2:
                continue  # already a crossing
            direction = "down" if "across" in directions else "across"
            dr, dc = STEP[direction]
            for i, own_letter in enumerate(answer):
                if own_letter == letter:
                    row, col = r - dr * i, c - dc * i
                    if can_place(cells, answer, row, col, direction):
                        moves.add((number, row, col, direction))
    return sorted(moves)  # sorted, so the same seed gives the same result


def one_attempt(candidates, rng, deadline):
    """One restart. Returns (cells, placed words) or None."""
    steps = 0

    def add_words(cells, placed):
        nonlocal steps
        if len(placed) == WORDS:
            return cells, placed
        moves = find_moves(cells, candidates, {p[0] for p in placed})
        rng.shuffle(moves)
        for number, row, col, direction in moves:
            steps += 1
            if steps > MAX_STEPS or time.monotonic() > deadline:
                return None
            new_cells = place(cells, candidates[number]["answer"], row, col, direction)
            result = add_words(new_cells, placed + [(number, row, col, direction)])
            if result:
                return result
        return None  # stuck: the caller tries its next move

    number = rng.randrange(len(candidates))
    answer = candidates[number]["answer"]
    direction = rng.choice(["across", "down"])
    along = rng.randint(0, SIZE - len(answer))
    side = rng.randint(2, SIZE - 3)
    row, col = (side, along) if direction == "across" else (along, side)
    return add_words(place({}, answer, row, col, direction), [(number, row, col, direction)])


# ---------- numbering and checking ----------

def find_words(grid):
    """Read every word in the grid and number it like a normal crossword."""
    def at(r, c):
        return grid[r][c] if 0 <= r < SIZE and 0 <= c < SIZE else "#"

    found, number = {}, 0
    for r in range(SIZE):
        for c in range(SIZE):
            if at(r, c) == "#":
                continue
            starts = [d for d, (dr, dc) in STEP.items()
                      if at(r - dr, c - dc) == "#" and at(r + dr, c + dc) != "#"]
            if starts:
                number += 1
            for direction in starts:
                dr, dc = STEP[direction]
                answer, y, x = "", r, c
                while at(y, x) != "#":
                    answer += at(y, x)
                    y, x = y + dr, x + dc
                word_id = f"{number}{direction[0].upper()}"
                found[word_id] = (direction, r + 1, c + 1, answer)
    return found


def is_connected(grid):
    letters = {(r, c) for r in range(SIZE) for c in range(SIZE) if grid[r][c] != "#"}
    if not letters:
        return False
    todo, seen = [min(letters)], set()
    while todo:
        r, c = todo.pop()
        if (r, c) in letters and (r, c) not in seen:
            seen.add((r, c))
            todo += [(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)]
    return seen == letters


def check_grid(grid, words):
    """Return a list of problems. An empty list means the grid is valid."""
    if len(grid) != SIZE or any(not re.fullmatch(r"[A-Z#]{9}", row) for row in grid):
        return ["grid must be 9 rows of 9 characters, A-Z or #"]
    errors = []
    if len(words) != WORDS or len({w["id"] for w in words}) != WORDS:
        errors.append(f"need exactly {WORDS} words with unique ids")
    if len({w["answer"] for w in words}) != len(words):
        errors.append("duplicate answer")
    if any(len(w["answer"]) < 3 for w in words):
        errors.append("answer shorter than 3 letters")
    listed = {w["id"]: (w["direction"], w["row"], w["col"], w["answer"]) for w in words}
    found = find_words(grid)
    for word_id in sorted(found.keys() | listed.keys()):
        if found.get(word_id) != listed.get(word_id):
            errors.append(f"{word_id}: grid has {found.get(word_id)}, "
                          f"words has {listed.get(word_id)}")
    if not is_connected(grid):
        errors.append("words are not all connected")
    return errors


# ---------- scoring ----------

def topic_distance(words, topic_mix):
    """How many of the 8 words would need another topic to match the mix."""
    topics = set(topic_mix) | {w["topic"] for w in words}
    gap = 0
    for topic in topics:
        have = sum(w["topic"] == topic for w in words)
        gap += abs(have - WORDS * topic_mix.get(topic, 0))
    return gap / 2


def score_grid(crossings, words, topic_mix, target_crossings):
    """Higher is better. One wrong topic costs the same as one crossing."""
    if target_crossings is None:
        crossing_score = crossings  # no target: more crossings is better
    else:
        crossing_score = -abs(crossings - target_crossings)
    return crossing_score - topic_distance(words, topic_mix)


# ---------- the main function ----------

def build_grid(candidates, seed=0, restarts=200, time_limit=10.0,
               topic_mix=None, target_crossings=None, extra_score=None):
    """Return {"ok": True, "grid", "words", ...} or {"ok": False, "reason"}.

    candidates: list of dicts with at least "answer" and "topic".
    extra_score: optional function that gives points to a list of 8 words.
    The same seed gives the same grid, unless the time limit stops the search.
    """
    topic_mix = topic_mix or EVEN_MIX
    started = time.monotonic()
    deadline = started + time_limit

    usable, seen = [], set()
    for candidate in candidates:
        answer = candidate["answer"]
        if re.fullmatch(r"[A-Z]{3,9}", answer) and answer not in seen:
            seen.add(answer)
            usable.append(candidate)
    if len(usable) < WORDS:
        return {"ok": False, "reason": f"only {len(usable)} usable words, need {WORDS}"}

    rng = random.Random(seed)
    best, valid, tried = None, 0, 0
    while tried < restarts and time.monotonic() < deadline:
        tried += 1
        result = one_attempt(usable, rng, deadline)
        if result is None:
            continue
        cells, placed = result
        words_used = [usable[p[0]] for p in placed]
        crossings = sum(len(directions) == 2 for _, directions in cells.values())
        score = score_grid(crossings, words_used, topic_mix, target_crossings)
        if extra_score:
            score += extra_score(words_used)
        valid += 1
        if best is None or score > best["score"]:
            best = {"score": score, "crossings": crossings, "cells": cells}

    seconds = time.monotonic() - started
    timed_out = tried < restarts
    if best is None:
        why = "time limit reached" if timed_out else "all restarts used"
        return {"ok": False, "reason": f"no valid grid in {tried} restarts ({why})"}

    grid = ["".join(best["cells"].get((r, c), "#")[0] for c in range(SIZE))
            for r in range(SIZE)]
    by_answer = {c["answer"]: c for c in usable}
    words = [{**by_answer[answer], "id": word_id, "direction": direction,
              "row": row, "col": col}
             for word_id, (direction, row, col, answer) in find_words(grid).items()]
    errors = check_grid(grid, words)
    if errors:  # must never happen; a second check in case can_place has a bug
        return {"ok": False, "reason": f"internal error: {errors}"}
    return {"ok": True, "grid": grid, "words": words, "score": best["score"],
            "crossings": best["crossings"], "valid_grids": valid,
            "restarts": tried, "timed_out": timed_out, "seconds": seconds}
