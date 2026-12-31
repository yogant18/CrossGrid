"""Build the static game site. Usage: python build_web.py

Reads final/, runs/train/ and runs/compare/. Copies web_src/ and writes web/.
It changes no results. It stops if a key or article text would end up in web/.
"""
import base64
import json
import shutil
import sys

from common import ROOT, read_json

sys.path.insert(0, str(ROOT / "hooks"))
from check_secrets import PATTERNS, real_keys

SCRAMBLE = b"eight-down"  # hides answers from a quick look; it is not real security
SETTING_NAMES = {
    "headline_share": "Share of answers that appear in headlines", "familiarity": "How well known the answers are",
    "max_length": "Longest answer", "target_crossings": "Crossing letters",
    "add_lesson": "New clue-writing rule", "remove_lesson": "Dropped clue-writing rule",
}


def scramble(data):
    raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
    return base64.b64encode(bytes(b ^ SCRAMBLE[i % len(SCRAMBLE)] for i, b in enumerate(raw))).decode("ascii")


def unscramble(text):
    raw = base64.b64decode(text)
    return json.loads(bytes(b ^ SCRAMBLE[i % len(SCRAMBLE)] for i, b in enumerate(raw)).decode("utf-8"))


def puzzle_data(puzzle):
    """Open part: clues and word positions. Scrambled part: answers, sources and AI plays."""
    words = [{"id": w["id"], "dir": w["direction"], "row": w["row"], "col": w["col"],
              "length": len(w["answer"]), "clue": w["clue"], "topic": w["topic"]} for w in puzzle["words"]]
    secret = {"answers": {w["id"]: w["answer"] for w in puzzle["words"]},
              "sources": {w["id"]: {"title": w["source"]["title"], "url": w["source"]["url"]} for w in puzzle["words"]},
              "plays": puzzle["plays"]}
    return {"id": puzzle["puzzle_id"], "date": puzzle["news_date"], "words": words,
            "best": max(p["words_solved"] for p in puzzle["plays"]), "secret": scramble(secret)}


def setting_name(setting):
    top, _, topic = setting.partition(".")
    if topic:
        return {"clue_directness": "How direct the clues are", "topic_mix": "Share of answers"}[top] + ": " + topic.replace("_", " ")
    return SETTING_NAMES[setting]


def round_data(entry, next_entry):
    """One training round. The result of each prediction is known only after the next round."""
    results = next_entry["last_predictions"] if next_entry else [None] * len(entry["changes"])
    return {"round": entry["round"], "date": entry["news_date"], "scores": entry["scores"], "distance": entry["distance"],
            "changes": [{"name": setting_name(c["setting"]), "old": c["old"], "new": c["new"], "reason": c["reason"],
                         "prediction": c["prediction"], "actual": r and r["actual"], "came_true": r and r["came_true"]}
                        for c, r in zip(entry["changes"], results)]}


def site_data(root=ROOT):
    log = read_json(root / "runs" / "train" / "improvement_log.json")
    learned = read_json(root / "final" / "results.json")["puzzles"]
    starting = read_json(root / "runs" / "compare" / "results.json")["puzzles"]
    days = [{"date": learned[n]["news_date"], "learned": learned[n], "starting": starting[n]} for n in sorted(learned)]
    return {
        "puzzles": [puzzle_data(read_json(root / "final" / f"final-{n}.json")) for n in (3, 2, 1)],  # newest first
        "rounds": [round_data(e, n) for e, n in zip(log, log[1:] + [None])],
        "final": {"days": days,
                  "learned": round(sum(d["learned"]["distance"] for d in days) / len(days), 3),
                  "starting": round(sum(d["starting"]["distance"] for d in days) / len(days), 3)}}


def article_texts(root=ROOT):
    """Every 60-letter piece of saved article text that is not just the headline."""
    pieces = set()
    for path in (root / "data" / "news").glob("*.json"):
        for article in read_json(path)["articles"]:
            text = article["text"]
            body = text[len(article["title"]):] if text.startswith(article["title"]) else text
            pieces |= {body[i:i + 60] for i in range(0, len(body) - 60, 30)}
    return pieces


def find_problems(folder, root=ROOT):
    """Look for keys and article text in everything that would be published."""
    problems, keys, pieces = [], real_keys(), article_texts(root)
    for path in sorted(p for p in folder.rglob("*") if p.is_file() and ".vercel" not in p.parts):
        content = path.read_bytes()
        name = path.relative_to(folder).as_posix()
        if name.startswith(".env") or any(p.search(content) for p in PATTERNS) or any(k in content for k in keys):
            problems.append(f"{name}: looks like it contains an API key")
        if path.suffix in (".js", ".html", ".css", ".json", ".svg", ".txt"):
            text = content.decode("utf-8")
            if path.name == "data.js":  # also look inside the scrambled parts
                data = json.loads(text[text.index("{"):text.rindex("}") + 1])
                text = json.dumps([data, [unscramble(p["secret"]) for p in data["puzzles"]]], ensure_ascii=False)
            if any(piece in text for piece in pieces):
                problems.append(f"{name}: contains article text")
    return problems


def build(out=ROOT / "web", root=ROOT):
    out.mkdir(exist_ok=True)
    for old in out.iterdir():
        if old.name not in (".vercel", ".gitignore"):  # made by the Vercel tool
            shutil.rmtree(old) if old.is_dir() else old.unlink()
    shutil.copytree(ROOT / "web_src", out, dirs_exist_ok=True)
    data = json.dumps(site_data(root), ensure_ascii=False, separators=(",", ":"))
    (out / "data.js").write_text(f"window.EIGHT_DOWN={data};\n", encoding="utf-8", newline="\n")
    problems = find_problems(out, root)
    if problems:
        sys.exit("STOPPED. Do not publish web/:\n" + "\n".join(problems))
    files = [p for p in out.rglob("*") if p.is_file() and ".vercel" not in p.parts]
    print(f"Built {out.name}/: {len(files)} files, {sum(p.stat().st_size for p in files) // 1024} KB. "
          "No keys and no article text found.")


if __name__ == "__main__":
    build()
