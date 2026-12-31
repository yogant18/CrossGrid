# Decisions

Status "proposed" means it is waiting for approval.

## 1. Code does the rules, the LLM does the language
- Status: accepted (from CLAUDE.md)
- Options: LLM does everything; code does everything; split the work
- Why: grids, scoring and miss limits must be exact and testable. Clues need language skill.
- Downside: more code to write.
- What would change it: nothing likely.

## 2. Plain Python and JSON files, no agent framework
- Status: accepted (from CLAUDE.md)
- Options: agent framework; plain Python
- Why: every step is easy to read, test and explain.
- Downside: we write our own retry, cache and resume code.
- What would change it: many more agents or tools.

## 3. Model: gemini-3.5-flash-lite for both agents
- Status: proposed
- Options: gemini-3.5-flash-lite, gemini-3.1-flash-lite, gemini-2.5-flash-lite, local Ollama model
- Why: the docs list it as stable, with free input and output and no shutdown date. 3.1 has an earliest shutdown date of 2027-05-07. 2.5 is limited to past users.
- Downside: free-tier content is used to improve Google products. Free limits are shown only in AI Studio.
- Not confirmed: JSON output, temperature and seed support for this model.
- What would change it: a low daily limit, or news terms that forbid sending text to Google.

## 4. News source
- Status: open, blocks Prompt 3
- Options: Guardian API; Creative Commons news outlets; another source
- Why it is open: the Guardian terms may forbid machine learning or text mining. See BUILD_LOG entry 2.
- Downside of the Guardian: possible terms problem. Downside of Creative Commons: we may need several outlets to cover sports and entertainment every day.
- What would settle it: reading the official terms, or written permission from the Guardian.

## 5. Keep article text and LLM cache out of git
- Status: accepted
- Options: commit everything; commit only titles, links and dates
- Why: we may not have the right to republish article text.
- Downside: a reviewer cannot replay our exact run from the repo alone.
- What would change it: a source licence that allows sharing.

## 6. The replay number is part of the LLM cache key
- Status: proposed
- Options: cache by prompt only; cache by prompt plus replay number
- Why: with prompt-only caching, a repeated play returns the saved answer and shows zero randomness, which is false.
- Downside: repeats use real quota.
- What would change it: dropping the repeat plays.

## 7. Grid search: random restarts with short backtracking
- Status: accepted
- Options: deep backtracking; random restarts only; restarts with short backtracking
- Why: measured. A limit of 20 steps found valid grids about 5 times faster than 300 steps.
- Downside: with small word lists it can fail even when a grid exists.
- What would change it: real news days that give fewer than about 15 usable words. Then we raise the number of restarts.

## 8. Grid score = crossings minus wrong topics
- Status: accepted
- Options: crossings only; topics only; both with equal weight
- Why: easy to explain. One word from the wrong topic costs the same as one crossing. The policy can set a topic mix and a target number of crossings.
- Downside: the equal weight is our choice, not something we measured.
- What would change it: puzzles that keep missing the wanted topic mix.

## 9. Keys are stored in .env
- Status: accepted
- Options: Windows environment variables; a .env file
- Why: the keys were given in a file. llm.py and news.py will load .env into environment variables.
- Downside: the keys sit in a plain text file on this computer.
- What would change it: running on a shared computer.

Update to decisions 3 and 6: the plan was approved, so both are now accepted. Decision 4 is still open.

## 10. News API: freenewsapi.ai instead of the Guardian (closes decision 4)
- Status: accepted
- Options: Guardian; freenewsapi.ai; Creative Commons sites only
- Why: the Guardian's terms, section 6(g)(i)(C), ban using its content with AI to generate content. freenewsapi.ai is free, gives full text and dates, and its terms let us store and process the data.
- Downside: articles arrive 24 hours late. It gives no licence to the article text, so each publisher's own rules still matter.
- What would change it: a publisher or the API changing its terms.

## 11. Two models: gemini-helium and gemini-3.5-flash-lite
- Status: accepted. This changes decision 3.
- Options: one model for everything; two models
- Why: Helium allows only 20 requests a day, so it does two jobs: all clues in one request, and the learning step. Flash-Lite allows 500 a day, so it does the rest.
- Downside: two models to track. We have not tested whether Helium writes better clues.
- What would change it: new limits, or a test showing no benefit.

## 12. No temperature setting
- Status: accepted
- Options: set a temperature; leave it out
- Why: Google's docs say these models ignore temperature.
- Downside: we cannot turn off randomness, so the same play can give different scores.
- What would change it: a newer API version that supports it.
