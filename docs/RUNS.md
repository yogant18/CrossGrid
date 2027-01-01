# Runs

Every train, final and compare run, including failed and abandoned ones.
Scores are in this order: sports_fan, entertainment_fan, current_affairs_fan.

| Run | Date | Git commit | News dates | Scores | Requests used | Why run or stopped |
|---|---|---|---|---|---|---|
| train | 2026-12-31 16:50 IST | 3a3337c | 2026-12-23 to 2026-12-27 | R1 8/8/8, R2 7/8/8, R3 4/3/2, R4 7/6/7, R5 5/4/4 | Flash-Lite 125, Helium 10 | The real training run. Finished all 5 rounds in one go. |
| final | 2026-12-31 | d3e55b4 | 2026-12-28 to 2026-12-30 | 7/6/5, 3/5/2, 7/6/6 | Flash-Lite 83, Helium 4 | Learned policy v5, frozen. Replaced by the run with new dates below. |
| compare | 2026-12-31 | d3e55b4 | 2026-12-28 to 2026-12-30 | 7/6/6, 7/7/6, 6/5/6 | Flash-Lite 76, Helium 3 | Starting policy v0 on the same 3 days. |
| final, new dates | 2027-01-01 20:52 IST | 51b7098, only submission_date changed | 2026-12-29 to 2026-12-31 | 3/5/2, 7/6/6, 5/5/5 | both new runs together: Flash-Lite 55, Helium 2 | The submission date moved to 1 January, so the final days moved by one. Policy v5, no training. **These are the 3 puzzles to submit.** |
| compare, new dates | 2027-01-01 | 51b7098, only submission_date changed | 2026-12-29 to 2026-12-31 | 7/7/6, 6/5/6, 8/7/6 | see above | Starting policy v0 on the same 3 days. |

Notes on the runs with new dates:
- Average distance from 5-6: **learned policy 0.667, starting policy 0.556. The learned policy did slightly worse.**
- By day (learned / starting): 1.667 / 0.667, 0.333 / 0.0, 0.0 / 1.0.
- Scores inside 5-6: learned 6 of 9, starting 5 of 9. Average words solved: learned 4.9, starting 6.4.
- 29 and 30 December came from saved news and saved answers. The puzzles and plays are exactly the same as in the first final run.
- News for 2026-12-31 was incomplete: it was saved at 20:52 IST on 1 January, so stories after about that time on 31 December are missing.
- The first final and compare runs are kept in runs/archive/submission-2026-12-31/.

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
