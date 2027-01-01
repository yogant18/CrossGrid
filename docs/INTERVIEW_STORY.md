# Interview story

Only true things go here. "Solved" means built and tested.

## Real problems and how we handled them

| # | Problem | What we did | Status |
|---|---|---|---|
| 1 | The Guardian's terms ban our AI use | Changed the news source before building the news part | Solved: news works for 5 real days |
| 2 | The first plan had a $10 API budget and I wanted $0 | Moved to Gemini's free tier | Solved: real calls work on the free tier limits |
| 3 | Helium allows only 20 requests a day | Split the work between two models | Solved: training used 10 Helium and 125 Flash-Lite requests |
| 4 | Free news arrives 24 hours late, which affects the last puzzle | The program warns when a day is incomplete | Solved: the warning appeared for 30 December, and the puzzle was still made. Its last hours of news are missing |
| 5 | Keys could reach GitHub by mistake | Keys stay in `.env`, and a hook blocks commits that contain keys | Solved: tested with fake keys |
| 6 | The first grid search was too slow | Give up early and restart, instead of searching deeper | Solved: tested on 300 word lists |
| 7 | Many news sites block AI crawlers | Checked robots.txt and terms for each site | Solved: nine publishers approved |
| 8 | The creator found too few words, so easy and hard settings made the same puzzle | Ask for 5 words from each article, then let code choose with the policy | Solved: checked on 5 real days |

## What happened in training

- Average distance from the 5-6 target: 2.0, 1.667, 2.0, 0.667, 0.667.
- Rounds 1 and 2 were too easy. Even off-topic personas solved almost everything.
- Round 3 was too hard. The creator made three changes at once and got 7 names out of 8 answers.
- Then it reversed the word familiarity, kept the useful lesson, and rounds 4 and 5 were closer.
- Only 2 of 15 scores were inside 5-6, and 5 of 12 predictions came true.
- *Is it learning?* "It moved closer, but each round had different news, so training alone cannot prove it. The comparison on the 3 final days is the better test, and it is still small."

## What happened on the 3 unseen days (29 to 31 December, the submitted puzzles)

- Learned policy: average distance 0.667. Starting policy: 0.556. The learned policy did slightly worse.
- 29 December was bad for the learned policy (3/5/2). 31 December was good (5/5/5, against 8/7/6 for the starting policy).
- *Why did the days change?* "The submission date moved to 1 January, so the last 3 days moved by one. I did not train again. The results for 29 and 30 December stayed exactly the same, and I kept the old files."

## The first final run (28 to 30 December)

- Learned policy: average distance 0.778. Starting policy: 0.333. The learned policy did worse.
- Most of the difference came from 29 December, where the scores were 3/5/2.
- 7 of the 8 answers in that puzzle were names. The creator had learned "prefer general terms", but that lesson only reaches the clue writer, not the word chooser. That is a design weakness. We have not proved it is the cause.
- *Did it improve?* "In training it moved closer. In the fair test it did not. I kept that result, and I can explain what I would change."
- *Why not run it again?* "Choosing the best of several runs would make the result look better than it is."
- *What would you change first?* "Send the lessons to the word-choosing step, and change one setting at a time."

## Why each model and tool

- **gemini-helium:** writes all 8 clues in one request and does the learning step. It has a small daily limit, so we use it only where language and reasoning matter most. We have not tested whether it writes better clues.
- **gemini-3.5-flash-lite:** does the many small jobs, because it allows 500 requests a day.
- **Normal code:** does the grid, rules and scoring, because these have exact answers.
- **freenewsapi.ai:** free, with full text and dates.

## Short spoken answers

- *Why did you drop the Guardian?* "I read the terms before building. They ban using the content with AI to generate content, so I changed the source."
- *Do you have permission from the publishers?* "Not explicit permission from all of them. I removed sites whose robots.txt or terms ban AI or automated use, I link to every article, and I do not publish the article text."
- *What was your first real bug?* "My grid search got stuck in crowded grids. I measured it, and giving up after 20 steps instead of 300 was about 5 times faster."

## Notes from each step

### Step 1: Plan and setup

**What we built:** a repo, tracking files and a design. There is no project code yet.

**How the data will flow:**

1. `news.py` saves one fixed set of articles for a day.
2. `creator.py` picks words, `grid.py` places 8 of them, then `creator.py` writes and checks clues.
3. `game.py` lets each persona play. `player.py` sees only a `PlayerView`, which has no answers.
4. `learner.py` reads the plays and writes the next `policy_vN.json`.
5. The next round starts with the new policy and a new day.

**Likely questions**

1. *What does "learning" mean here?* The model is not trained. The creator changes its settings file using evidence from the plays.
2. *Why not let the LLM build the grid?* A grid has exact rules. Code can check them and always gets the same result from the same seed.
3. *How do you know improvement is not luck?* Five rounds cannot prove it, because each day has different news. We compare the first and last policy on the same 3 unseen days and repeat the plays. Three days is still a small sample.

**Small live change to practise:** change the miss limit of one persona and explain which tests should fail.

### Step 2: Grid engine

**What we built:** `grid.py` turns a word list into a 9x9 grid with 8 connected words.

**How the data flows:** word list -> remove bad and repeated words -> try 200 random restarts -> score each valid grid -> number the best one -> check it again -> return it.

**Likely questions**

1. *What is backtracking?* Add a word. If you get stuck later, take it out and try another.
2. *Why restarts too?* A bad early choice makes a crowded grid that cannot be finished. Starting again was about 5 times faster than searching deeper.
3. *How do you stop accidental words?* A new letter may not touch letters at its sides, and the cells before and after a word must be empty. `check_grid` then reads the whole grid again.

**Small live change to practise:** make a crossing worth 2 points in `score_grid`. The two score tests should fail until you update them.

### Step 3: The two agents and the learning loop

**How the data flows:** saved news -> 100 or more candidate words -> about 40 that fit the policy -> best grid -> two clues for each word -> fact check -> three plays -> evidence table -> at most 3 policy changes -> next day.

**Likely questions**

1. *How do you stop answer leaks?* "The player gets a PlayerView object with only clues, lengths, known letters and its own reading. A test plays with no articles and checks that no answer or link is in any prompt."
2. *How do you know the player did not change?* "I log a hash of its code, prompt, model and settings in every round. The run also refuses to continue if any code changes."
3. *Is the learning only an LLM guess?* "No. Code counts who solved what, limits each change, and checks last round's predictions. The LLM explains the evidence and proposes the changes."

**Small live change to practise:** change `MAX_CHANGES` from 3 to 2 in `learner.py` and fix the test that fails.
