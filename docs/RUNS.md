# Runs

Every train, final and compare run, including failed and abandoned ones.
Scores are in this order: sports_fan, entertainment_fan, current_affairs_fan.

| Run | Date | Git commit | News dates | Scores | Requests used | Why run or stopped |
|---|---|---|---|---|---|---|
| train | 2026-12-31 16:50 IST | 3a3337c | 2026-12-23 to 2026-12-27 | R1 8/8/8, R2 7/8/8, R3 4/3/2, R4 7/6/7, R5 5/4/4 | Flash-Lite 125, Helium 10 | The real training run. Finished all 5 rounds in one go. |
| final | 2026-12-31 | d3e55b4 | 2026-12-28 to 2026-12-30 | 7/6/5, 3/5/2, 7/6/6 | Flash-Lite 83, Helium 4 | Learned policy v5, frozen. These are the 3 puzzles to submit. |
| compare | 2026-12-31 | d3e55b4 | 2026-12-28 to 2026-12-30 | 7/6/6, 7/7/6, 6/5/6 | Flash-Lite 76, Helium 3 | Starting policy v0 on the same 3 days. |

Notes on the train run:
- Average distance from 5-6: 2.0, 1.667, 2.0, 0.667, 0.667.
- Only 2 of 15 scores were inside 5-6 (one in round 4, one in round 5).
- 5 of the 12 predictions came true.
- The player hash was the same in all 5 rounds: c75ce5a739b7880d.
- The candidate, clue and check requests for round 1 were saved during testing before the run, with the same code and prompts. No persona had played that puzzle.
- The final policy (v5) was made after round 5, so no puzzle has tested it yet.

Notes on the final and compare runs:
- Average distance from 5-6: **learned policy 0.778, starting policy 0.333. The learned policy did worse.**
- Scores inside 5-6: learned 5 of 9, starting 6 of 9.
- Average words solved: learned 5.2, starting 6.2.
- By day (learned / starting): 0.333 / 0.333, 1.667 / 0.667, 0.333 / 0.0.
- News for 2026-12-30 was incomplete. It was saved at about 17:20 IST, so stories published after that time on 30 December were not available.
- Nothing was run again. The code, prompts and player hash were the same as in training.
- Requests include 4 failed ones (error 503, service busy) that were retried.

Note: commit hashes changed twice: when the author email was changed, and when the commit messages were changed. `runs/train/run.json` still shows the old hash `c6815ae`. That commit is now `3a3337c`, with the same files.
