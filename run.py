"""Commands:
  python run.py estimate   requests needed and left today
  python run.py train      all 5 rounds; run it again to continue after a stop
  python run.py final      the 3 final puzzles, with the learned policy frozen
  python run.py compare    the starting policy on the same 3 final days
  python run.py archive    move a finished or broken run out of the way
"""
import hashlib
import json
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from common import ROOT, StopRun, read_json, write_json
from creator import CreatorFailed, create_puzzle
from game import play
from learner import average_distance, learn, log_as_markdown, scores_of, word_results
from llm import LLM
from news import get_news
from player import PERSONAS, player_hash

sys.path.insert(0, str(ROOT / "brief"))
import check_puzzle

CODE = ("common.py", "creator.py", "game.py", "grid.py", "learner.py", "llm.py", "news.py", "player.py",
        "run.py", "policy_v0.json")


def final_dates(config):
    last = date.fromisoformat(config["submission_date"])
    return [(last - timedelta(days=n)).isoformat() for n in (3, 2, 1)]


def check_dates(config):
    training, final = config["training_dates"], final_dates(config)
    if len(set(training)) != 5:
        raise StopRun("There must be 5 different training days.")
    if max(training) >= min(final):
        raise StopRun("Final days must come after all training days.")


def fingerprint(config):
    """Changes if any code, prompt, model or setting changes. Only submission_date may move."""
    parts = [(ROOT / name).read_text(encoding="utf-8") for name in CODE]
    parts.append({k: v for k, v in config.items() if k != "submission_date"})
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:16]


def open_run(folder, config):
    """Start a run, or make sure nothing changed since it started."""
    path, now = folder / "run.json", fingerprint(config)
    if not path.exists():
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                                capture_output=True, text=True).stdout.strip()
        write_json(path, {"started": datetime.now().isoformat(timespec="seconds"), "git_commit": commit,
                          "fingerprint": now, "player_hash": player_hash(config), "models": config["models"]})
    if read_json(path)["fingerprint"] != now:
        raise StopRun("Code, prompts or settings changed since this run started. "
                      "Run 'python run.py archive' and start again from round 1.")


def make_and_play(puzzle_id, news, policy, llm, folder):
    """Create one puzzle, let all personas play it, and save after every step."""
    path, info_path = folder / f"{puzzle_id}.json", folder / f"{puzzle_id}.details.json"
    if not path.exists():
        print(f"  creating {puzzle_id} from the news of {news['news_date']}", flush=True)
        puzzle, info = create_puzzle(puzzle_id, news, policy, llm)
        write_json(info_path, info)
        write_json(path, puzzle)
    puzzle, info = read_json(path), read_json(info_path)
    if puzzle["news_date"] != news["news_date"]:
        raise StopRun(f"{path.name} was made for another date. Archive the old final puzzles first.")
    done = {p["persona"] for p in puzzle["plays"]}
    for persona in PERSONAS:
        if persona not in done:
            puzzle["plays"].append(play(puzzle, news["articles"], persona, llm))
            write_json(path, puzzle)
            print(f"  {persona} solved {puzzle['plays'][-1]['words_solved']}", flush=True)
    errors = check_puzzle.check(puzzle)
    if errors:
        raise StopRun(f"The official checker found problems in {path.name}: {errors}")
    return puzzle, info


def train(config, llm, folder=ROOT / "runs" / "train", news_for=get_news):
    check_dates(config)
    open_run(folder, config)
    log_path = folder / "improvement_log.json"
    if not (folder / "policy_v0.json").exists():
        write_json(folder / "policy_v0.json", read_json(ROOT / "policy_v0.json"))
    for number, day in enumerate(config["training_dates"], start=1):
        entries = read_json(log_path) if log_path.exists() else []
        if len(entries) >= number:
            continue  # this round is finished
        print(f"Round {number}: {day}", flush=True)
        policy = read_json(folder / f"policy_v{number - 1}.json")
        make_and_play(f"train-{number}", news_for(day, config, llm), policy, llm, folder)

        rounds = []  # evidence from every official play so far
        for n in range(1, number + 1):
            old = read_json(folder / f"train-{n}.json")
            info = read_json(folder / f"train-{n}.details.json")
            used = read_json(folder / f"policy_v{n - 1}.json")
            rounds.append({"round": n, "scores": scores_of(old), "policy": used,
                           "words": word_results(old, info)})
        last_changes = entries[-1]["changes"] if entries else []
        new_policy, notes = learn(policy, rounds, last_changes, llm)

        scores = rounds[-1]["scores"]
        entries.append({"round": number, "news_date": day, "policy_used": policy["version"],
                        "player_hash": player_hash(config), "scores": scores,
                        "distance": average_distance(scores), **notes, "new_policy": new_policy})
        write_json(folder / f"policy_v{number}.json", new_policy)
        write_json(log_path, entries)
        (folder / "improvement_log.md").write_text(log_as_markdown(entries), encoding="utf-8")
        print(f"  distance from 5-6: {entries[-1]['distance']}, changes: "
              f"{[c['setting'] for c in notes['changes']]}", flush=True)
    return read_json(log_path)


def play_final_days(config, llm, policy, folder, news_for):
    results = {}
    for number, day in enumerate(final_dates(config), start=1):
        print(f"Final day {number}: {day}", flush=True)
        puzzle, _ = make_and_play(f"final-{number}", news_for(day, config, llm), policy, llm, folder)
        scores = scores_of(puzzle)
        results[f"final-{number}"] = {"news_date": day, "scores": scores, "distance": average_distance(scores)}
    write_json(folder / "results.json", {"policy_version": policy["version"], "puzzles": results})
    return results


def final(config, llm, train_folder=ROOT / "runs" / "train", folder=ROOT / "final", news_for=get_news):
    check_dates(config)
    if not (train_folder / "policy_v5.json").exists():
        raise StopRun("Finish training first.")
    open_run(train_folder, config)  # also proves that nothing changed since training
    return play_final_days(config, llm, read_json(train_folder / "policy_v5.json"), folder, news_for)


def compare(config, llm, train_folder=ROOT / "runs" / "train", final_folder=ROOT / "final",
            folder=ROOT / "runs" / "compare", news_for=get_news):
    """Play the starting policy on the final days. The creator never sees this result."""
    if not (final_folder / "results.json").exists():
        raise StopRun("Run 'python run.py final' first.")
    open_run(train_folder, config)
    start = play_final_days(config, llm, read_json(train_folder / "policy_v0.json"), folder, news_for)
    learned = read_json(final_folder / "results.json")["puzzles"]
    for name in start:
        print(f"{name}: starting policy {start[name]['scores']} distance {start[name]['distance']} | "
              f"learned policy {learned[name]['scores']} distance {learned[name]['distance']}")
    for label, result in (("starting", start), ("learned", learned)):
        print(f"average distance, {label} policy: {sum(r['distance'] for r in result.values()) / 3:.3f}")
    return start


def estimate(config, llm):
    """Player: at most 3 personas x 8 turns. Creator: 1 candidate, 1 check and 1 clue request per grid."""
    lite, helium = config["models"]["player"], config["models"]["clues"]
    print(f"{'':10}{lite:>24}{helium:>16}")
    for name, puzzles, extra_lite, learning in (("train", 5, 0, 5), ("final", 3, 1, 0), ("compare", 3, 0, 0)):
        print(f"{name:10}{puzzles * (24 + 2 + extra_lite):>24}{puzzles + learning:>16}")
        print(f"{'  worst':10}{puzzles * (24 + 4 + extra_lite):>24}{puzzles * 3 + learning:>16}")
    print(f"{'left today':10}{llm.left_today(lite):>24}{llm.left_today(helium):>16}")
    print("'worst' means every puzzle needs 3 grids. Failed requests come on top.")


def archive():
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    for folder in (ROOT / "runs" / "train", ROOT / "runs" / "compare", ROOT / "final"):
        if folder.exists():
            target = ROOT / "runs" / "archive" / stamp / folder.name
            target.parent.mkdir(parents=True, exist_ok=True)
            folder.rename(target)
            print(f"moved {folder.name} to {target.relative_to(ROOT)}")


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    config = read_json(ROOT / "config.json")
    llm = LLM(config)
    commands = {"estimate": lambda: estimate(config, llm), "train": lambda: train(config, llm),
                "final": lambda: final(config, llm), "compare": lambda: compare(config, llm), "archive": archive}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    try:
        commands[sys.argv[1]]()
    except (StopRun, CreatorFailed) as stop:
        sys.exit(f"STOPPED: {stop}")


if __name__ == "__main__":
    main()
