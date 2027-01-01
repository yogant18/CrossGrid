<h1 align="center">CrossGrid</h1>

<p align="center">
  <a href="https://crossgrid-five.vercel.app/"><img src="docs/media/crossgrid-3d.webp" width="460" alt="The words CROSS and GRID crossing at the letter R, made of turning 3D letter cubes"></a>
</p>

<p align="center"><b>Real news goes in. A crossword comes out. Three AI readers play it, and the puzzle maker tries to learn.</b></p>

<h3 align="center"><a href="https://crossgrid-five.vercel.app/">▶ Play it now: crossgrid-five.vercel.app</a></h3>

<p align="center">
  <a href="https://crossgrid-five.vercel.app/"><img src="docs/media/demo-3d.webp" width="860" alt="The CrossGrid website on a turning laptop and phone: solving a puzzle, the finish animation, the AI replay and the learning charts"></a>
</p>

<p align="center"><sub>The real website, played by a script. Spoiler: it shows the answers of the 31 December puzzle.</sub></p>

On the website you can play the 3 final crosswords, race the three AI readers and replay their guesses, and see how the puzzle maker learned.

## The idea

Two agents in plain Python:

- The **creator** turns one day's news into a 9x9 crossword with 8 connected words. After each round it changes its own settings.
- The **player** plays each puzzle as three personas: a sports fan, an entertainment fan and a current affairs fan. It never changes and never sees the answers.

**The loop:** news → creator makes a puzzle → player tries it → scores → creator changes its settings → next day

Target: each persona solves 5 or 6 of the 8 words.

## Did it learn?

| Average distance from the target (lower is better) | Learned settings | Starting settings |
|---|---|---|
| 3 unseen days | 0.667 | **0.556** |

**No, not in the real test.** Scores moved closer to the target in training (distance 2.0 in round 1, 0.667 in round 5), but on 3 unseen days (29 to 31 December) the learned settings did slightly worse than the starting ones. On 31 December alone they did better: all three personas solved 5. See [docs/ONE_PAGE_FACTS.md](docs/ONE_PAGE_FACTS.md).

## Where to look

| What | Where |
|---|---|
| The 3 final puzzles | `final/final-1.json`, `final/final-2.json`, `final/final-3.json` |
| Improvement log, written by the code | `runs/train/improvement_log.md` and `.json` |
| Every version of the policy | `runs/train/policy_v0.json` to `policy_v5.json` |
| Starting policy on the final days | `runs/compare/` |
| The earlier final puzzles, for 28 to 30 December | `runs/archive/submission-2026-12-31/` |
| All runs, choices and problems | `docs/` |

## Website

Live at https://crossgrid-five.vercel.app/. `python build_web.py` makes it again as a static site in `web/`. It needs no keys and no server. To open it on your computer: `python -m http.server -d web 8000`, then go to http://localhost:8000.

## Setup

You need Python 3.10 or newer. There is nothing to install.

1. Copy `.env.example` to `.env`.
2. Put two free keys in `.env`: `GEMINI_API_KEY` (Google AI Studio) and `NEWS_API_KEY` (freenewsapi.ai).
3. Turn on the check that stops keys from being committed: `git config core.hooksPath hooks`

## Check it without keys

```
python -m unittest discover tests
python brief/check_puzzle.py final/final-1.json final/final-2.json final/final-3.json
```

The tests use fake news and fake LLM answers. They take about a minute.

## Run it

```
python run.py archive    # move our saved results out of the way first
python run.py estimate   # requests needed and requests left today
python run.py train      # all 5 rounds
python run.py final      # the 3 final puzzles, with the learned policy frozen
python run.py compare    # the starting policy on the same 3 days
```

- The free news key only searches the last 30 days. For a later run, change the dates in `config.json`.
- At a daily limit or a long network problem, the program saves and stops. Run the same command to continue.
- If code, prompts or settings change, a started run refuses to continue.

## How it works

```
news.py     one day of news -> fixed set of articles, each with a topic
creator.py  words from every article -> code checks -> words that fit the policy
grid.py     many random tries -> best valid grid
creator.py  two clues for each word -> fact check
player.py   sees only clues, lengths, known letters and its own reading
game.py     turns, misses, giving up and scores
learner.py  counts results -> LLM proposes changes -> code limits them -> next policy
llm.py      every Gemini call: fixed models, waiting, cache, daily limits
run.py      the commands
```

## Known limits

- Three final days and one play each is a small test.
- Articles are cut to 1,500 characters. The brief says personas read full articles.
- The player model already knows many facts, so it is stronger than a normal reader.
- Free news arrives 24 hours late, so the last two final days were incomplete.
- Article text is not in this repo, because it is not ours to publish. Every clue links to its source.
