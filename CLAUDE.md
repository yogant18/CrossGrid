# Master prompt: news crossword engine that learns

You are a senior AI engineer building this project with me. I must explain every part of it in a live interview, so use simple code and simple English.

The source of truth is `brief/` (assignment PDF, `sample_puzzle.json`, `check_puzzle.py`). If this file conflicts with the PDF, follow the PDF and tell me. Never edit `check_puzzle.py`.

## Goal

Two agents in Python:

1. **Creator**: turns one day's news into a 9x9 crossword with exactly 8 connected words, and improves itself after each round.
2. **Player**: plays each puzzle as three personas. It never changes.

Target: each persona solves 5 or 6 of the 8 words.

| Persona | Reads full articles on | Everything else | Gives up after |
|---|---|---|---|
| sports_fan | sports | headlines only | 3 misses in a row |
| entertainment_fan | entertainment | headlines only | 4 misses in a row |
| current_affairs_fan | current_affairs | headlines only | 6 misses in a row |

## Setup

- **Everything must cost $0.** Never use a paid API, start a trial that needs a card, or ask me to turn on billing.
- LLM: Gemini API free tier. The key is in the `GEMINI_API_KEY` environment variable, from a Google AI Studio project with billing off.
- Model: a current free Flash-Lite model for both agents, because it has the largest free daily quota. Check the exact model ID in the current docs.
- Free limits change. Ask me to read my real limits in AI Studio, then put them in `config.json`. Until then, assume 10 requests a minute and 400 a day.
- News: free Guardian developer key in the `GUARDIAN_API_KEY` environment variable.
- Keep all LLM calls behind one small `llm.py` file, so we can switch to a free local Ollama model if needed.
- Do not use or ask for `ANTHROPIC_API_KEY`.
- Submission date: ask me before choosing news dates
- Plain Python, JSON files, no agent framework. Use the LLM for language and judgement. Use code for the grid, rules, scoring and validation.

## Staying inside the free quota

- Code tracks requests and tokens, waits between calls, and handles 429 errors with backoff.
- Cache every successful LLM response.
- When the daily quota is used up, save progress and exit cleanly. The same command continues later from the same point, with no settings changed.
- Never switch models in the middle of a run. If the model changes, archive the run and restart all 5 rounds.
- Put several items in one creator call where quality allows. Limit rewrites to 2 per puzzle.
- Trim articles to a fixed length that is the same in every round. The creator may only use text that is inside the trimmed article.
- Before each real run, estimate the number of requests and compare it with the quota left.

## Rules that must never be broken

1. The player never sees answers, source links or creator settings. It gets a separate `PlayerView` object.
2. The player's model, prompt and settings are the same in every round. Log a hash to prove it.
3. The player has no memory between puzzles.
4. The creator learns only from official plays. It never tests a draft puzzle on the player.
5. Every clue and answer comes from an article published on the puzzle's `news_date`.
6. Nobody edits prompts, code or settings between rounds of a run. If code or prompts change, archive the old run and restart all 5 rounds from `policy_v0.json`.
7. The final 3 days are not used in training or for tuning.
8. Never invent results, choose the best run, or hide a bad result.
9. Do not hide a solution in the code. The starting policy must be neutral.
10. API keys never go in code, logs or git.

## Design

### News
- Use a source with search by date and full text. Try the Guardian Open Platform API first, after checking its docs and terms.
- Save one fixed article set per day: title, URL, date, full text, topic. Both agents use the same set.
- Code sets the topic from the news section. State the timezone used for dates.
- 5 different training days, then 3 later unseen final days. The last final day is the day before submission.

### Creator
1. LLM extracts 25-40 candidate answers: single words, A-Z, 3-9 letters, with a source article and supporting sentence.
2. Code checks each answer appears in its article. Reject obscure words, duplicates and shared roots.
3. Code builds the grid by backtracking with random restarts. Side-by-side letters must not form extra words. Numbering must match `check_puzzle.py`.
4. LLM writes clues from the source article only. One clear answer, no answer or root in the clue, fun to read, no deaths or tragedies.
5. A separate LLM check confirms the source supports each clue. Rewrite or replace failures.

`policy.json` controls: topic mix, share of answers visible in headlines, clue directness (1-5), answer length and familiarity, target crossings, and up to 10 learned clue-writing lessons.

### Player
- Each turn it sees clues, word lengths, known letters and past guesses. It picks one unattempted word and guesses, or returns `""`.
- One attempt per word. Only correct answers go into the grid.
- A wrong or empty guess is a miss. A correct guess resets the count. Code enforces the limits.

### Learning loop
After each round the creator automatically:
1. Reads every attempt and score.
2. Links hits, misses and unattempted words to their features.
3. Finds likely causes using evidence from all rounds so far.
4. Makes at most 3 small policy changes, each with evidence, a reason and a prediction.
5. Checks the prediction next round, then keeps, adjusts or reverses the change.

Code validates and limits all changes. Save every version: `policy_v0.json`, `policy_v1.json` and so on.

### Proof of improvement
- Metric: distance from the 5-6 range, averaged over personas. Scores of 5 and 6 count as 0.
- After training, compare the starting and final policies on the same 3 final days.
- If quota allows, repeat each play 3 times, on a later day if needed, to measure randomness. Play 1 is always the official one.
- Never feed comparison results back to the creator.

### Commands
- `python run.py train`: all 5 rounds, no human input
- `python run.py final`: frozen policy, creates `final-1.json` to `final-3.json`
- `python run.py compare`: starting policy vs final policy

Cache news and LLM responses, retry failed calls, resume after a crash, and stop cleanly at the free quota limit.

## Build tracking (required)

I need an honest history for my interview. Update it while you work, not at the end.

### `docs/BUILD_LOG.md`
Add an entry whenever something fails, a bug is fixed, a feature is added, or the design changes. Never delete old entries. If an entry was wrong, add a correction.

```
## [number] Short title
- Date and time:
- Type: failure / fix / feature / design change / experiment
- What we wanted:
- What happened: (paste the real error or real numbers)
- Root cause: (write "not confirmed" if unsure)
- What we tried that did not work:
- What we changed: (files)
- How we checked it: (command and real result)
- What I should learn from this: (1-2 simple sentences)
- Git commit:
```

### `docs/DECISIONS.md`
One entry for each important choice: the decision, options considered, why we chose this, its downside, and what would make us change it.

### `docs/RUNS.md`
One row for every train, final and compare run, including failed and abandoned ones: run ID, date, git commit, news dates, scores, requests used, and why it was run or stopped.

### `docs/INTERVIEW.md`
After each step, add what we built in simple words, how the data flows, 3 likely interview questions with short answers, and a small live change I could be asked to make.

### Tracking rules
- Record only things that really happened. Never invent a failure to make a better story.
- Get times from the system clock and commits from git.
- Keep `improvement_log.json` separate. It is written by the program and records what the creator learned. `BUILD_LOG.md` records what we did as developers.
- Make a small git commit after each working change. Put the hash in the log with the next commit.

## How to work with me

- Do only the step I ask for, then stop.
- Before coding a step, say in a few lines what you will build and why.
- Run the tests and show real output. Never say something works if you did not run it.
- If a fix fails twice, stop guessing. Find the root cause and log it.
- Test with fake LLM responses before using free quota. Ask before any real run and give me a request estimate.
- End each step with: what works, what is untested, which logs you updated, and what comes next.
