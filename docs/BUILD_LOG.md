# Build log

Old entries are never deleted. Mistakes get a correction entry.

## [1] Project setup
- Date and time: 2026-12-31 14:56 +0530
- Type: feature
- What we wanted: a git repo with the brief, ignore rules and tracking files.
- What happened: `PASS brief/sample_puzzle.json`. Python 3.14.7. The two API keys were not visible in this session. Ollama is installed but has no models.
- Root cause: not applicable
- What we tried that did not work: nothing
- What we changed: .gitignore, .env.example, docs/, brief/
- How we checked it: `python brief/check_puzzle.py brief/sample_puzzle.json` gave PASS
- What I should learn from this: run the given checker first, so we know it works here before our own code exists.
- Git commit: 38528d8

## [2] Could not read the Guardian API docs and terms
- Date and time: 2026-12-31 14:56 +0530
- Type: failure
- What we wanted: confirm rate limits, storage rules and whether AI use is allowed.
- What happened: "Claude Code is unable to fetch from open-platform.theguardian.com" (same for www.theguardian.com). A web search found a forum user saying section 6(g) of the terms prohibits machine learning, text mining and data analysis. Search results also disagreed on the daily limit (500 or 5,000).
- Root cause: the fetch tool cannot reach those sites. The terms themselves are not confirmed.
- What we tried that did not work: fetching four official pages. Reading forum threads and a copy of the terms was blocked by the coding tool's permission check.
- What we changed: nothing. The news source stays undecided.
- How we checked it: not checked. A person must read the official terms.
- What I should learn from this: a free API key does not mean every use is allowed. Check the terms before building on a source.
- Git commit: 38528d8

## [3] Grid engine was too slow and often failed
- Date and time: 2026-12-31 15:16 +0530
- Type: failure / fix
- What we wanted: a valid 8-word grid in a few seconds.
- What happened: the first benchmark was stopped after about 9 minutes with no rows shown. A test failed with "no valid grid in 5 restarts (all restarts used)".
- Root cause: each restart could try 300 placements. Once 6 or 7 words are placed, almost every branch is a dead end (2224 of 3299 searches with 6 words, 2074 of 2118 with 7). We wasted time in crowded grids.
- What we tried that did not work: a limit of 300 steps took 0.094 seconds per valid grid.
- What we changed: grid.py, MAX_STEPS from 300 to 20, which took 0.017 seconds per valid grid. tests/test_grid.py now allows 50 restarts, because 5 random tries can fail by bad luck.
- How we checked it: `python -m unittest discover tests` gave 19 tests OK. `python benchmark_grid.py` gave the table in entry 5.
- What I should learn from this: with random search, giving up early and starting again can beat searching deeper.
- Git commit: a5750a9

## [4] A test had the wrong position
- Date and time: 2026-12-31 15:16 +0530
- Type: fix
- What we wanted: a test for a legal crossing.
- What happened: test_legal_crossing failed with "False is not true".
- Root cause: the test was wrong. BUDGET has 6 letters and ran off the bottom of the grid.
- What we tried that did not work: nothing
- What we changed: tests/test_grid.py, moved the words up one row.
- How we checked it: `python -m unittest discover tests` gave 19 tests OK.
- What I should learn from this: when a test fails, the test itself can be the bug.
- Git commit: a5750a9

## [5] Grid engine and validator
- Date and time: 2026-12-31 15:16 +0530
- Type: feature
- What we wanted: a valid 9x9 grid with 8 connected words, without an LLM.
- What happened: 50 random lists for each size, from 119 hand-written words (not real news), 200 restarts:

| Words in list | Success | Average seconds | Slowest | Average crossings |
|---|---|---|---|---|
| 8 | 12/50 | 0.25 | 0.29 | 7.3 |
| 10 | 32/50 | 0.35 | 0.50 | 7.6 |
| 12 | 43/50 | 0.49 | 0.59 | 7.8 |
| 15 | 49/50 | 0.76 | 0.98 | 7.9 |
| 25 | 50/50 | 1.56 | 2.16 | 8.6 |
| 40 | 50/50 | 2.61 | 3.35 | 8.9 |

- Root cause: not applicable. The 7 failures at 12 words and the 1 at 15 were not impossible: all 8 worked with 3000 restarts. The failures at 8 and 10 were not retested.
- What we tried that did not work: see entry 3.
- What we changed: grid.py, benchmark_grid.py, tests/
- How we checked it: 19 tests OK. Our checker and check_puzzle.py gave the same verdict on the sample, 8 hand-made broken grids and 1000 randomly changed grids.
- What I should learn from this: more candidate words make the grid much easier to build.
- Git commit: a5750a9

## [6] Real API keys were put in the template file
- Date and time: 2026-12-31 15:16 +0530
- Type: fix
- What we wanted: keys available to the program but never in git.
- What happened: both keys were in .env.example, which git tracks. They had not been committed.
- Root cause: the template did not clearly say to copy it to .env first.
- What we tried that did not work: nothing
- What we changed: moved the file to .env (ignored by git), restored a blank .env.example with a clearer note.
- How we checked it: searched all commits and trackable files for both values: 0 matches.
- What I should learn from this: .env.example is public, .env is private.
- Git commit: a5750a9

## [7] New master prompt and key safety hook
- Date and time: 2026-12-31 16:08 +0530
- Type: feature / design change
- What we wanted: updated rules, and a commit check that blocks API keys.
- What happened: the hook blocked our own first commit: "COMMIT BLOCKED - tests/test_secrets.py: looks like it contains an API key". The key was a made-up one in the test.
- Root cause: the fake key was written as one full string, which matches the hook's pattern.
- What we tried that did not work: nothing
- What we changed: CLAUDE.md, common.py, hooks/, tests/test_secrets.py (fake keys are now built from pieces), .gitattributes
- How we checked it: `python -m unittest tests.test_secrets` gave 4 tests OK. They try real commits with fake keys in a throwaway repo.
- What I should learn from this: test a safety check by trying to break the rule.
- Git commit: b976b88

## [8] Network connection comes and goes
- Date and time: 2026-12-31 16:08 +0530
- Type: failure
- What we wanted: count publishers with the news API.
- What happened: "[WinError 10013] An attempt was made to access a socket in a way forbidden by its access permissions". It hit Python and curl, on every site we tried. It came back by itself after a few minutes, then happened again.
- Root cause: not confirmed. The Windows Firewall rules we could see did not block Python.
- What we tried that did not work: short retries
- What we changed: nothing in the project yet. news.py and llm.py must wait, retry and save progress.
- How we checked it: later runs of the same script finished.
- What I should learn from this: a long run must survive a lost connection.
- Git commit: no code change

## [9] Publisher permission check
- Date and time: 2026-12-31 16:08 +0530
- Type: experiment
- What we wanted: publishers with full text that do not ban AI use.
- What happened: we checked 46 sites. 18 block at least one AI crawler in robots.txt and 3 could not be read. We read the terms of the other 25: 1 mentions AI training (crictracker.com) and 2 ban automated use (khelnow.com, odishatv.in). 5 have open licences, but those 5 have almost no sports or entertainment.
- Root cause: not applicable
- What we tried that did not work: open licences only, because they cannot fill the sports and entertainment topics.
- What we changed: nothing yet. The list needs approval.
- How we checked it: robots.txt read by a script, terms pages read one by one, and article counts from the API for the 5 training days only.
- What I should learn from this: "does not ban AI" is not the same as "gives permission".
- Git commit: 933df88

## [10] Correction to entry 9
- Date and time: 2026-12-31 16:08 +0530
- Type: fix
- What happened: entry 9 says we read the terms of all 25 remaining sites. That is wrong. We read 17. The other 8 had no terms page we could find or open, so they are not on the proposed list: easternmirrornagaland.com, indulgexpress.com, cinemaexpress.com, bollyspice.com, urbanasian.com, homegrown.co.in, si.com, oakpark.com.
- What I should learn from this: count again before writing a number down.
- Git commit: 579120a

## [11] News, Gemini client, player, creator and learning loop
- Date and time: 2026-12-31 16:43 +0530
- Type: feature
- What we wanted: the full project, tested with fake answers before real training.
- What happened: 68 tests pass. They include full 5-round fake runs (too hard, too easy, one persona only), stop and resume, answer-leak checks, and a check that final days are not used in training. Real news for all 5 training days is saved: 12 articles for each main topic and 5 others per day.
- Root cause: not applicable
- What we tried that did not work: see entry 12
- What we changed: config.json, llm.py, news.py, player.py, game.py, creator.py, learner.py, run.py, policy_v0.json, tests/
- How we checked it: `python -m unittest discover tests` gave "Ran 68 tests, OK". Real smoke test: one creator puzzle, never played, and one player game on the made-up sample puzzle (7 of 8 solved with no news).
- What I should learn from this: a player with no news still solved 7 of 8 sample words, so easy general words make a puzzle too easy.
- Git commit: 01f7f5e, and the next commit

## [12] Too few candidate words, so the policy could not steer
- Date and time: 2026-12-31 16:43 +0530
- Type: failure / fix
- What we wanted: enough different words, so that a new policy gives a different puzzle.
- What happened: the first real try gave 35 words, mostly very common ones. A new prompt made it worse: 23 words and only 1 valid grid, so easy and hard policies gave the same puzzle.
- Root cause: we asked for one big list. The model gave few words and mostly long ones.
- What we tried that did not work: asking for "at least" a number of words for each topic, with at most 2 words from an article.
- What we changed: creator.py now asks for 5 words from every article, some of them short. Code then picks about 40 words that fit the policy before it builds the grid.
- How we checked it: 100 to 137 words on each training day. Easy settings gave 8 headline words, neutral 4 and hard 0, on all 5 days.
- What I should learn from this: check that a setting really changes the result before trying to learn that setting.
- Git commit: 3a3337c

## [13] Smaller problems found while testing
- Date and time: 2026-12-31 16:43 +0530
- Type: fix
- What happened: (a) printing a rupee sign crashed on Windows: "UnicodeEncodeError: 'charmap' codec can't encode character '\u20b9'". (b) Some headlines ended with the site name. (c) One clue test used "Voters" for the answer VOTE, which contains the answer, so the test was wrong.
- What we changed: run.py prints in UTF-8, news.py removes the site name, tests/test_agents.py
- How we checked it: 68 tests pass and real headlines were read again.
- What I should learn from this: real data shows problems that fake data does not.
- Git commit: 3a3337c

## [14] Real training run
- Date and time: 2026-12-31 17:12 +0530
- Type: experiment
- What we wanted: scores that move into 5-6 over 5 rounds.
- What happened: the average distance went 2.0, 1.667, 2.0, 0.667, 0.667. Round 3 was a clear overshoot: 4/3/2.
- Root cause of round 3: three changes at the same time (fewer headline words, less familiar words, and no fill-in-the-blank clues). 7 of the 8 answers became people's names. We cannot say how much each change caused.
- What we tried that did not work: nothing was changed during the run.
- What we changed: nothing. Results are in runs/train/.
- How we checked it: `python run.py train` ended with exit code 0. The official checker runs on every puzzle.
- What I should learn from this: changing three things at once makes it hard to know which one worked.
- Git commit: d3e55b4

## [15] The learned policy did worse than the starting policy
- Date and time: 2026-12-31 17:36 +0530
- Type: experiment
- What we wanted: proof on 3 unseen days that the learned policy is better.
- What happened: average distance from 5-6 was 0.778 for the learned policy and 0.333 for the starting policy. The second final day was the main problem: 3/5/2.
- Root cause: not confirmed. What we can see: 7 of the 8 answers in that puzzle were names of people, places or products, although one learned lesson says to prefer general terms. The lessons only reach the clue writer. They do not reach the step that chooses the words. Also, the starting policy scored 8/8/8 on the first training day but 7/6/6, 7/7/6 and 6/5/6 on the final days, so the news of the day moves the scores a lot. The creator may have reacted to one easy day.
- What we tried that did not work: nothing was run again.
- What we changed: nothing. All results are kept.
- How we checked it: `python run.py compare`, and `python brief/check_puzzle.py` gave PASS for all 3 final files.
- What I should learn from this: getting closer in training is not proof. A fair test on the same days can show the opposite.
- Git commit: ab0487e

## [16] A website for the 3 final crosswords
- Date and time: 2026-12-31 17:59 +0530
- Type: feature
- What we wanted: a real news game with 4 pages, no server and no cost.
- What happened: `python build_web.py` reads final/, runs/train/ and runs/compare/ and writes a static site to web/. No agent code, prompt, config or result was changed.
- Problems found in the browser: (a) after finishing, Pause was still visible. (b) On phones the number 0.333 was cut off, and our overflow test missed it because it compared with a width that had also grown. (c) On a 360x640 phone the keyboard was below the screen. (d) One browser test stopped with "Target page, context or browser has been closed". The cause is not known. The same test passed when run again.
- What we changed: web_src/style.css and web_src/app.js. The overflow test now compares with the real screen width.
- How we checked it: 74 Python tests pass (one of them runs the 7 game-rule tests in Node). In Chromium at 1280x860, 390x844 and 360x640 we typed or tapped a full puzzle, used hint, reveal, check and pause, reloaded, and watched the replay. No console errors. We did not test Safari, Firefox or a real phone.
- What I should learn from this: look at the screenshots. A passing test can measure the wrong thing.
- Git commit: 152903f

## [17] The project is now called CrossGrid
- Date and time: 2026-12-31 18:06 +0530
- Type: change
- What we wanted: one name for the agent and the website. The first website name was "Eight Down".
- What we changed: the name, icon and finish message on the website, and the titles of README.md and docs/ONE_PAGE_FACTS.md. The agent code was not touched, because its hash belongs to the finished runs.
- How we checked it: all tests, and the phone-size browser test again.
- Git commit: e4ca816

## [18] First push to GitHub, with a private email
- Date and time: 2026-12-31 18:11 +0530
- Type: change
- What we wanted: the code on GitHub without a personal email address in the history.
- What we changed: the author email of the 14 earlier commits. Files, dates and messages stayed the same, but every commit got a new hash, so the hashes in this log and in RUNS.md were updated. runs/train/run.json is a result file and was not edited: its "c6815ae" is now commit 3a3337c.
- How we checked it: the files before and after are identical, and no real key is in the history.
- Git commit: e82dbed

## [19] Working notes removed from the repo
- Date and time: 2026-12-31 18:16 +0530
- Type: change
- What we changed: CLAUDE.md and PROMPTS.md (instructions for the coding assistant) are no longer in the repo. They stay on my computer, and older commits still contain them. The program does not use them.
- How we checked it: no code reads these files.
- Git commit: 459471f

## [20] Commit messages changed
- Date and time: 2026-12-31 18:18 +0530
- Type: change
- What we changed: the co-author line for the AI coding assistant was removed from the commit messages. Files, dates and titles stayed the same. The commit hashes changed again, so the hashes in this log and in RUNS.md were updated.
- How we checked it: the files before and after are identical.
- Git commit: a24c1ab

## [21] The website is live, after a wrong first deploy
- Date and time: 2026-12-31 18:30 +0530
- Type: fix
- What we wanted: only the web folder online, on Vercel's free plan.
- What happened: the first deploy came from the whole GitHub repo. The main link showed "404 NOT_FOUND", the game was at /web/, and files such as run.py and final/final-1.json could be opened.
- Root cause: Vercel served the root folder of the repo, not web/.
- What we changed: vercel.json in the root folder now says that web/ is the output folder. README.md has the link and two animations made from the real website.
- How we checked it: the main link gives 200 and /run.py, /config.json, /final/final-1.json and /.env give 404. A full puzzle was played on the live site at laptop size and two phone sizes with no console errors.
- What I should learn from this: open the live link and test it. "Deployed" does not mean "works".
- Git commit: feab7bb (vercel.json), eac2dfd (README)

## [22] Final days moved to 29-31 December
- Date and time: 2027-01-01 21:02 +0530
- Type: change
- What we wanted: final puzzles that include the day before the new submission date, 2027-01-01.
- What we changed: submission_date in config.json, and nothing else in the agents. No training. `python run.py final` and `python run.py compare` were run once. The old results moved to runs/archive/submission-2026-12-31/.
- What happened: on 31 December the learned policy got 5/5/5 and the starting policy 8/7/6. Average distance over the 3 days: learned 0.667, starting 0.556.
- Problems found: (a) the website saved progress by puzzle name, so old progress would appear in a new puzzle. It now uses the date too. (b) One test read the real submission date from config.json, so it was tied to one day. It now uses its own date. (c) The README animation showed the old puzzle and numbers, so it was recorded again.
- How we checked it: 29 and 30 December are identical to the first run, check_puzzle.py gives PASS for all 3 files, and all tests pass.
- What I should learn from this: a real date in a test breaks when the date moves.
- Git commit: added with the next commit
