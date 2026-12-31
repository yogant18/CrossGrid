# CrossGrid: facts for the one-page note

Only real results. Write the note itself in your own words.

## Key choices
- Code builds the grid, checks the rules and counts the scores. The LLM chooses words, writes clues, plays, and proposes changes.
- Two free Gemini models. gemini-helium (20 requests a day) writes all clues for a puzzle in one request and does the learning step. gemini-3.5-flash-lite (500 a day) does everything else.
- The grid search uses many random restarts with short backtracking.
- The creator learns by changing a settings file (`policy.json`): word familiarity, share of headline words, clue directness for each topic, crossings, and short written lessons. Code allows at most 3 limited changes a round and checks every prediction.
- The player gets only clues, lengths, known letters and its own reading. Its hash was the same in all 5 rounds.

## What we rejected
- The Guardian: its terms ban using its content with AI to generate content.
- Paid APIs: the whole project cost $0.
- Letting the LLM build the grid: grid rules are exact, so code is safer.
- Open-licence news only: it had almost no sports or entertainment.
- One big list of candidate words: it gave 23 to 35 words, too few to steer. Asking for 5 words from each article gave 100 to 137.

## Training results
| Round | sports_fan | entertainment_fan | current_affairs_fan | Distance from 5-6 |
|---|---|---|---|---|
| 1 | 8 | 8 | 8 | 2.0 |
| 2 | 7 | 8 | 8 | 1.667 |
| 3 | 4 | 3 | 2 | 2.0 |
| 4 | 7 | 6 | 7 | 0.667 |
| 5 | 5 | 4 | 4 | 0.667 |

## What the creator learned
- Headline words are nearly free: they were solved 34 of 36 times in the first four rounds.
- Less familiar names made the puzzle too hard, so it changed familiarity back.
- Lessons it wrote: no fill-in-the-blank clues, prefer general terms over bare names, and say if a name is a first name or surname.
- 5 of its 12 checked predictions came true.

## Did it improve?
**Not proven. On the 3 unseen final days it did worse.**

| Final day | Learned policy | Distance | Starting policy | Distance |
|---|---|---|---|---|
| 28 Dec | 7 / 6 / 5 | 0.333 | 7 / 6 / 6 | 0.333 |
| 29 Dec | 3 / 5 / 2 | 1.667 | 7 / 7 / 6 | 0.667 |
| 30 Dec | 7 / 6 / 6 | 0.333 | 6 / 5 / 6 | 0.0 |
| **Average** | | **0.778** | | **0.333** |

- Scores are in the order sports_fan / entertainment_fan / current_affairs_fan.
- The distance fell during training, but the news also changed every round.
- The starting policy scored 8/8/8 on the first training day and much closer to target on the final days. The day's news matters a lot.
- 3 days and one play each is a small sample, so this does not prove that the learned policy is always worse.

## What I would do next
- Give the lessons to the word-choosing step too, and limit the number of names in a puzzle.
- Change one setting at a time.
- Play each day with both policies during learning, to separate the news from the policy.

## How the player is unlike a real person
- It knows a lot from its training data. It solved 7 of 8 words of the made-up sample with no news at all.
- It reads every headline and remembers all of its articles perfectly.
- It reads only the first 1,500 characters of an article. The brief says full articles.
- It gets one guess for each word and cannot come back to it.
- It sometimes gives guesses of the wrong length, which a person looking at a grid would not do.
- It never gets bored. It stops only because code counts its misses.

## Limits to mention
- News for 30 December was incomplete, because free articles arrive 24 hours late.
- The four Indian publishers do not ban AI use in what we read, but they did not give permission.
- An LLM checks the clues, and it may miss mistakes.
