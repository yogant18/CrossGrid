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
