# Prompts for Claude Code

`CLAUDE.md` is the master prompt. Claude Code reads it automatically when you start in the project folder.

## Before you start

1. Make a new folder, for example `crossword-engine`.
2. Put `CLAUDE.md` in it.
3. Make a folder inside it called `brief`. Put the PDF, `sample_puzzle.json` and `check_puzzle.py` there, with exactly those names for the last two.
4. Get two free keys:
   - Gemini key from Google AI Studio. Keep billing **off** for that project.
   - Guardian developer key from the Guardian Open Platform site.
5. Set them as environment variables named `GEMINI_API_KEY` and `GUARDIAN_API_KEY`. Do not paste them into the chat.
6. In AI Studio, open the rate limit page and note the limits for the Flash-Lite model.
7. Open a terminal in the project folder and run `claude`.

Paste one prompt at a time. Move on only when the current step works and you understand it.

---

## Prompt 1: Plan

```
Read CLAUDE.md and everything in brief/. Do not write project code yet.

1. Explain the assignment back to me in simple English.
2. List any place where CLAUDE.md and the PDF disagree.
3. Show the design, file structure, data flow, model choices and an estimate of LLM requests per run. Everything must cost $0.
4. List the 5 biggest risks and how we will handle each.
5. Ask me any blocking questions, including my submission date and my free rate limits.

Then set up git, .gitignore, .env.example and the four tracking files in docs/. Add the first real decisions to docs/DECISIONS.md. Stop and wait for my approval.
```

## Prompt 2: Grid engine

```
Build the grid engine and validator. No LLM calls.

- Input: a list of candidate words. Output: a valid 9x9 grid with exactly 8 connected words and correct numbering.
- Use backtracking with random restarts, a seed and a time limit.
- Score valid grids by crossings and topic balance, then return the best one.
- Return a clear failure if no grid is possible.
- Test connectivity, numbering, accidental extra words, duplicates and impossible word lists.
- Run brief/check_puzzle.py on the sample. Confirm our validator and the checker agree on both valid and broken grids.
- Run it on many different word lists. Report the real success rate and average time.

Update the tracking files, commit, and stop.
```

## Prompt 3: News

```
Build the news module.

- Check the current docs and terms of the news source first.
- Fetch one day's articles, set topics with code, clean the text and save one fixed file per day.
- Check every published date against news_date.
- Handle rate limits, missing text, duplicates and days with too few articles.
- Test with saved responses, then fetch one real training day.
- Show me the article count per topic and 3 sample headlines from each.

Do not fetch the final 3 days yet. Update the tracking files, commit, and stop.
```

## Prompt 4: Player agent

```
Build the player agent and the game engine.

- Build PlayerView so each persona gets only the reading it is allowed.
- Code must control turns, checking, known letters, miss limits, gave_up and words_solved.
- Save each play in the exact format used by sample_puzzle.json.
- Log the hash of the player's model, prompt and settings.
- Test all three miss limits, article access, no memory between puzzles, and no answers inside PlayerView or the final prompt text.
- Test with fake LLM responses first. Then ask me before one small real test.

Do not tune the player to reach 5 or 6. Update the tracking files, commit, and stop.
```

## Prompt 5: Creator agent

```
Build the creator agent, without learning yet.

- Follow the pipeline in CLAUDE.md: candidates, code checks, grid, clues, clue fact check.
- Read all settings from policy.json. Create a neutral policy_v0.json and explain each value.
- Replace weak words or clues automatically, with a retry limit.
- Test with fake LLM responses. Then ask me before making one real puzzle from a training day.
- Show me the grid, clues, answers and supporting sentences. Criticise each clue honestly.

Update the tracking files, commit, and stop.
```

## Prompt 6: Learning loop

```
Build the self-improvement loop and `python run.py train`.

- Follow the learning loop in CLAUDE.md.
- Write improvement_log.json and improvement_log.md from code. For each round include persona scores, evidence, old and new settings, reasons, predictions and whether the last prediction came true.
- Code must reject unsafe, too large or unsupported policy changes.
- Add crash resume, caching, and a clean stop and resume at the free quota limit.
- Test 5 full rounds with fake responses. Include cases where puzzles are too hard, too easy, and hard for only one persona.
- Prove with a test that a policy change really changes the next puzzle's inputs.

Do not start the real run. Update the tracking files, commit, and stop.
```

## Prompt 7: Review before the real run

```
Act as a strict senior reviewer who did not write this code. Try to prove this project is wrong.

Check for:
- answers leaking to the player
- the player changing between rounds
- the creator testing puzzles on the player before publishing
- a solution hidden in the prompts, code or starting policy
- final days used in training
- wrong dates, unsupported clues or logs that do not match the data

List problems from most to least serious, with file and line. Fix the serious ones with tests. Log each real problem in docs/BUILD_LOG.md. Then give me the request estimate for the real run and stop.
```

## Prompt 8: Real training run

```
I approve the real training run using free quota only. Commit everything, then run `python run.py train`, with no edits between rounds. If the daily quota runs out, stop and continue the same run later with the same command.

When it ends:
- Show a table of rounds, persona scores, average distance from 5-6, and policy changes.
- Tell me honestly whether it improved, and what could be only luck.
- Add the run to docs/RUNS.md, even if it failed.

If it fails or the results are bad, do not change anything yet. Explain the root cause and suggest a fix. If we change code or prompts, archive this run and restart all 5 rounds from policy_v0.json.
```

## Prompt 9: Final run and comparison

Use this on your submission day, because the last puzzle needs the news from the day before.

```
My submission date is [YYYY-MM-DD]. Check that the 3 final days are unseen, different from the training days, and that the last one is the day before this date. Give me the request estimate and wait for my yes.

After I approve:
1. Freeze the learned policy and run `python run.py final`.
2. Run brief/check_puzzle.py on all 3 files and show the real output.
3. Run `python run.py compare`.
4. Show me the clues and answers with their source links so I can check them.
5. Report whether the improvement is real, including any bad results.

Do not re-run to get better scores. If a real bug forces a re-run, keep the old results and log the reason in docs/RUNS.md. Update the tracking files, commit, and stop.
```

## Prompt 10: Submission package

```
Prepare the submission.

- Write README.md with setup, run steps, architecture and known limitations. Follow the steps in a clean folder to test them.
- Check the repo and its full git history for API keys and private data.
- Check that we can legally share any saved article text. If not, keep only titles, links and dates in the repo.
- Create docs/ONE_PAGE_FACTS.md using only real results: key choices, what we rejected, what the creator learned, whether it improved, and how the player differs from a real person.
- List everything the PDF asks me to send and mark each item done or missing.

I will write the final one-page note in my own words. Do not push or send anything.
```

## Prompt 11: Interview practice

```
Read the code, docs/ and the real run results. Be my interviewer from dubdub.

Ask one question at a time and wait for my answer. Cover the learning loop, design choices, failures, whether the improvement is real, and player limits. Ask at least 2 follow-ups that go into the code, and give me 1 small live coding change.

After each answer, tell me what was right, what was wrong or missing, and show me the file that proves it. Do not let me claim anything the logs do not support.
```

---

# Prompts to use at any time

## When something breaks

```
This failed: [paste the error or describe the problem]

Reproduce it first. Find the root cause before changing code. Make the smallest fix, add a test that would have caught it, and run all tests. Then add the full story to docs/BUILD_LOG.md, including what we tried that did not work.
```

## When you want a new feature

```
I want to add: [feature]

First tell me if it helps the assignment, what it could break, and whether we must restart training. Wait for my yes. Then build it, test it, and update docs/BUILD_LOG.md and docs/DECISIONS.md.
```

## When you do not understand something

```
Explain [file or function] in very simple English. Walk through one real example from our data, step by step. Then ask me 2 questions to check I understood.
```

## At the end of each session

```
Compare git log and git diff with the files in docs/. Add any real failure, fix, feature or decision that is missing. Do not invent anything. Then write "Where we stopped" and "Next step" at the end of docs/BUILD_LOG.md and commit.
```

## At the start of a new session

```
Read CLAUDE.md, docs/BUILD_LOG.md, docs/DECISIONS.md, docs/RUNS.md and the recent git log. Run the tests. Tell me in simple English where we are, what is broken and what comes next. Do not change anything yet.
```
