"""Usage: python check_puzzle.py puzzle.json [more.json ...]   (standard library only)"""
import json, re, sys
from datetime import date
SIZE, WORDS = 9, 8
LIMIT = {"sports_fan": 3, "entertainment_fan": 4, "current_affairs_fan": 6}
TOPICS = {"sports", "entertainment", "current_affairs", "other"}

def check(p):
    e = []
    g = p["grid"]
    if len(g) != SIZE or any(len(r) != SIZE or not re.fullmatch(r"[A-Z#]+", r) for r in g):
        return ["grid must be 9 strings of 9 characters, A-Z or #"]
    at = lambda r, c: g[r][c] if 0 <= r < SIZE and 0 <= c < SIZE else "#"
    runs, n = {}, 0
    for r in range(SIZE):
        for c in range(SIZE):
            if at(r, c) == "#": continue
            starts = []
            for d, dr, dc in (("across", 0, 1), ("down", 1, 0)):
                if at(r-dr, c-dc) == "#" and at(r+dr, c+dc) != "#":
                    w, y, x = "", r, c
                    while at(y, x) != "#": w += at(y, x); y += dr; x += dc
                    starts.append((d, w))
            if starts:
                n += 1
                for d, w in starts: runs[f"{n}{d[0].upper()}"] = (d, r+1, c+1, w)
    words = {w["id"]: w for w in p["words"]}
    if len(p["words"]) != WORDS or len(words) != WORDS: e.append(f"need exactly {WORDS} words with unique ids")
    if len({w["answer"] for w in p["words"]}) != len(p["words"]): e.append("duplicate answer")
    listed = {k: (w["direction"], w["row"], w["col"], w["answer"]) for k, w in words.items()}
    for k in runs.keys() | listed.keys():
        if runs.get(k) != listed.get(k): e.append(f"{k}: grid has {runs.get(k)}, words has {listed.get(k)}")
    cells = {(r, c) for r in range(SIZE) for c in range(SIZE) if g[r][c] != "#"}
    seen, todo = set(), list(cells)[:1]
    while todo:
        r, c = todo.pop()
        if (r, c) in seen or (r, c) not in cells: continue
        seen.add((r, c)); todo += [(r+1, c), (r-1, c), (r, c+1), (r, c-1)]
    if seen != cells: e.append("words are not all connected")
    date.fromisoformat(p["news_date"])
    if not p["puzzle_id"]: e.append("puzzle_id is empty")
    for k, w in words.items():
        if len(w["answer"]) < 3: e.append(f"{k}: answer shorter than 3 letters")
        if w["topic"] not in TOPICS: e.append(f"{k}: unknown topic")
        if w["answer"].lower() in re.sub(r"[^a-z]", "", w["clue"].lower()): e.append(f"{k}: clue contains the answer")
        s = w["source"]
        if not s["url"].startswith("http"): e.append(f"{k}: bad source url")
        if s["published_date"] != p["news_date"]: e.append(f"{k}: source is not from news_date")
    if sorted(x["persona"] for x in p["plays"]) != sorted(LIMIT): e.append("need one play per persona")
    for x in p["plays"]:
        who, streak, solved = x["persona"], 0, set()
        if who not in LIMIT: continue
        for i, a in enumerate(x["attempts"]):
            if a["word"] not in words: e.append(f"{who}: unknown word {a['word']}"); continue
            if streak >= LIMIT[who]: e.append(f"{who}: kept playing after giving up"); break
            if a["guess"] == words[a["word"]]["answer"]: solved.add(a["word"]); streak = 0
            else: streak += 1
        if x["gave_up"] != (streak >= LIMIT[who]): e.append(f"{who}: gave_up does not match attempts")
        if x["words_solved"] != len(solved): e.append(f"{who}: words_solved should be {len(solved)}")
    return e

if __name__ == "__main__":
    bad = False
    for f in sys.argv[1:]:
        try: errs = check(json.load(open(f, encoding="utf-8")))
        except (KeyError, TypeError, ValueError, AttributeError) as x: errs = [f"bad format: {type(x).__name__}: {x}"]
        bad |= bool(errs)
        print(f"{'FAIL' if errs else 'PASS'} {f}"); [print("  -", m) for m in errs]
    sys.exit(bad)
