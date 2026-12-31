"""Measure how often the grid engine works. Usage: python benchmark_grid.py

The words are a hand-written test pool, not real news.
"""
import random
import sys

sys.path.insert(0, "tests")
from grid import build_grid
from word_pool import WORDS

LISTS = 50
print(f"{LISTS} random word lists per row, {len(WORDS)} words in the pool")
print("words  success  avg sec  max sec  avg crossings  timed out")
for size in (8, 10, 12, 15, 25, 40):
    results, times = [], []
    for seed in range(LISTS):
        result = build_grid(random.Random(seed).sample(WORDS, size), seed)
        results.append(result)
    good = [r for r in results if r["ok"]]
    times = [r["seconds"] for r in good] or [0]
    crossings = sum(r["crossings"] for r in good) / max(1, len(good))
    late = sum(r["timed_out"] for r in good)
    print(f"{size:5}  {len(good):3}/{LISTS}  {sum(times) / len(times):7.2f}"
          f"  {max(times):7.2f}  {crossings:13.1f}  {late:9}")
