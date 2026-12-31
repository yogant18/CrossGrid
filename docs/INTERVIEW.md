# Interview notes

## Step 1: Plan and setup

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
