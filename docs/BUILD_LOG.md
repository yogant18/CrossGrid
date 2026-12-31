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
- Git commit: (added with the next commit)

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
- Git commit: (added with the next commit)
