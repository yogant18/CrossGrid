"""The creator agent: news -> candidate words -> grid -> clues -> fact check.

Every choice that can be learned comes from the policy.
"""
import random
import re

from grid import build_grid

TOPICS = ("sports", "entertainment", "current_affairs")
POOLS, POOL_SIZE = 4, 40  # word groups tried for each puzzle, and words in each group
RESTARTS = 100  # random grids tried for each group
MAX_GRIDS = 3  # if a word has no good clue, drop the word and build a new grid
SAD = re.compile(r"\b(kill\w*|dead|death\w*|die[sd]?|dying|murder\w*|rape\w*|suicid\w*|crash\w*|blast\w*|"
                 r"bomb\w*|terror\w*|shooting|shot dead|funeral|condolence\w*|tragedy|tragic|massacre|"
                 r"assault\w*|abuse\w*|genocide|war crimes?|casualt\w*|drown\w*|stampede|passes away|passed away)\b", re.I)
DULL = set("THE AND FOR WITH FROM THAT THIS HAVE WILL SAID SAYS ALSO AFTER BEFORE OVER MORE MOST NEW NEWS "
           "YEAR DAY TIME PEOPLE FIRST LAST ALL ANY BOTH HERE WHAT WHEN WHO HOW WHY".split())

DIRECTNESS = {
    1: "very indirect: hint at the story, the solver must work it out",
    2: "indirect: use a small part of the story",
    3: "balanced: a normal quick crossword clue about the story",
    4: "direct: name the main facts of the story",
    5: "very direct: almost a definition, plus the main facts of the story",
}

CANDIDATE_SYSTEM = """You choose possible answers for a crossword about one day's news.
Go through every article in the list. For each one give 5 different answers that matter to that story.
Rules for each answer:
- one single word, letters A-Z only, copied exactly as it is spelled in that article
- 3 letters or more, and not longer than "max_length"
- a noun, name, or strong verb that a clue about the story can lead to
- no death, violence, crime or tragedy, and no everyday filler words
For each article, at least 2 answers must have only 3 to 5 letters.
For each article, mix words that everybody knows with names, places or special terms that fewer people know,
and mix words from the headline with words that appear only in the text.
"familiarity" means how well an ordinary Indian newspaper reader knows the word:
1 = almost nobody, 3 = many people, 5 = everybody. Use the whole scale honestly."""

CLUE_SYSTEM = """You write clues for a news crossword that people should enjoy.
For every answer write two different clues: "clue" is your best one, "backup" is a second one.
Rules for each clue:
- it is about the given article, and every fact in it is in that article
- it leads to exactly one answer, and the grammar matches the answer
- it never contains the answer, a part of it, or a word from the same family
- 4 to 16 words, lively and clear, no reference to "the article" or "the headline"
- no death, violence or tragedy
Follow the "directness" given for each word. Follow the "lessons" if there are any."""

CHECK_SYSTEM = """You check crossword clues against their source article.
For each clue decide "ok". It is ok only if all of these are true:
- every fact in the clue is supported by the article text or headline
- the answer really fits the clue, in meaning and grammar
- a solver who knows the story would not find a different, equally good answer
- the clue is not about a death or a tragedy
Be strict. Give a short reason."""


class CreatorFailed(Exception):
    pass


# ---------- checks done by code ----------

def same_family(a, b):
    """True for words like VOTE and VOTERS, or ELECT and ELECTION."""
    a, b = a.upper(), b.upper()
    if min(len(a), len(b)) < 4:
        return a == b or a + "S" == b or b + "S" == a
    common = 0
    while common < min(len(a), len(b)) and a[common] == b[common]:
        common += 1
    return common >= 4 and common >= min(len(a), len(b)) - 2


def has_word(text, answer):
    return re.search(rf"\b{re.escape(answer)}\b", text, re.I) is not None


def supporting_sentence(article, answer):
    for sentence in [article["title"]] + re.split(r"(?<=[.!?])\s+", article["text"]):
        if has_word(sentence, answer):
            return sentence
    return None


def check_candidates(raw, articles, policy):
    """Keep only words that really are in their article and follow the rules."""
    by_id = {a["id"]: a for a in articles}
    headlines = " | ".join(a["title"] for a in articles)
    good = []
    for item in raw:
        answer, article = str(item["answer"]).upper().strip(), by_id.get(item["article_id"])
        if (article is None or article["topic"] not in TOPICS
                or not re.fullmatch(r"[A-Z]{3,9}", answer) or len(answer) > policy["max_length"]
                or answer in DULL or item["familiarity"] < 2
                or any(same_family(answer, g["answer"]) for g in good)):
            continue
        sentence = supporting_sentence(article, answer)
        if sentence is None or SAD.search(sentence) or SAD.search(article["title"]):
            continue
        good.append({"answer": answer, "topic": article["topic"], "article_id": article["id"],
                     "sentence": sentence, "familiarity": max(1, min(5, item["familiarity"])),
                     "in_headline": has_word(headlines, answer)})  # every persona sees every headline
    return good


def clue_problem(answer, clue):
    """Return a reason if the clue breaks a rule that code can check, else None."""
    words = re.findall(r"[A-Za-z]+", clue)
    if not 3 <= len(words) <= 20:
        return "wrong length"
    if answer.lower() in re.sub(r"[^a-z]", "", clue.lower()):
        return "contains the answer"
    if any(same_family(answer, w) for w in words):
        return "contains a word from the same family"
    if SAD.search(clue):
        return "sad topic"
    return None


# ---------- LLM steps ----------

def find_candidates(articles, policy, llm):
    """Ask for words from every article. The grid step then chooses with the policy."""
    usable = {str(n): a for n, a in enumerate(articles) if a["topic"] in TOPICS and not SAD.search(a["title"])}
    data = {"max_length": policy["max_length"],
            "articles": [{"id": n, "headline": a["title"], "text": a["text"]} for n, a in usable.items()]}
    word = {"type": "object", "required": ["answer", "familiarity"],
            "properties": {"answer": {"type": "string"}, "familiarity": {"type": "integer"}}}
    schema = {"type": "object", "required": ["articles"], "properties": {"articles": {
        "type": "array", "items": {"type": "object", "required": ["id", "words"], "properties": {
            "id": {"type": "string"}, "words": {"type": "array", "items": word}}}}}}
    found = llm.ask("candidates", CANDIDATE_SYSTEM, data, schema)["articles"]
    raw = [{**w, "article_id": usable[f["id"]]["id"]} for f in found if f["id"] in usable for w in f["words"]]
    return check_candidates(raw, articles, policy)


def write_clues(words, articles, policy, llm):
    """One request for all 8 words."""
    by_id = {a["id"]: a for a in articles}
    data = {"lessons": policy["lessons"], "words": [{
        "answer": w["answer"], "directness": DIRECTNESS[policy["clue_directness"][w["topic"]]],
        "headline": by_id[w["article_id"]]["title"], "article": by_id[w["article_id"]]["text"]} for w in words]}
    schema = {"type": "object", "required": ["clues"], "properties": {"clues": {
        "type": "array", "items": {"type": "object", "required": ["answer", "clue", "backup"], "properties": {
            "answer": {"type": "string"}, "clue": {"type": "string"}, "backup": {"type": "string"}}}}}}
    found = llm.ask("clues", CLUE_SYSTEM, data, schema)["clues"]
    return {c["answer"].upper(): [c["clue"].strip(), c["backup"].strip()] for c in found}


def fact_check(options, words, articles, llm):
    """options: [(answer, clue)]. Returns the set of positions that are ok."""
    by_id = {a["id"]: a for a in articles}
    source = {w["answer"]: by_id[w["article_id"]] for w in words}
    data = {"clues": [{"id": str(n), "answer": answer, "clue": clue, "headline": source[answer]["title"],
                       "article": source[answer]["text"]} for n, (answer, clue) in enumerate(options)]}
    schema = {"type": "object", "required": ["results"], "properties": {"results": {
        "type": "array", "items": {"type": "object", "required": ["id", "reason", "ok"], "properties": {
            "id": {"type": "string"}, "reason": {"type": "string"}, "ok": {"type": "boolean"}}}}}}
    results = llm.ask("fact_check", CHECK_SYSTEM, data, schema)["results"]
    return {int(r["id"]) for r in results if r["ok"] and r["id"].isdigit()}


# ---------- the whole pipeline ----------

def policy_score(policy):
    """Points for how well 8 words match the learned settings."""
    def score(words):
        in_headline = sum(w["in_headline"] for w in words)
        familiarity = sum(w["familiarity"] for w in words) / len(words)
        repeats = len(words) - len({w["article_id"] for w in words})  # prefer 8 different stories
        return (-abs(in_headline - 8 * policy["headline_share"])
                - 2 * abs(familiarity - policy["familiarity"]) - repeats)
    return score


def choose_pool(candidates, policy, rng):
    """Pick about 40 words that fit the policy: topic, headline share and familiarity."""
    pool = []
    for topic in TOPICS:
        for in_headline, share in ((True, policy["headline_share"]), (False, 1 - policy["headline_share"])):
            group = [c for c in candidates if c["topic"] == topic and c["in_headline"] == in_headline]
            # Best fit first. The random part makes every pool a little different.
            group.sort(key=lambda c: abs(c["familiarity"] - policy["familiarity"]) + rng.random())
            pool += group[:round(POOL_SIZE * policy["topic_mix"][topic] * share)]
    return pool


def best_grid(candidates, policy, seed):
    """Try several pools and keep the best grid. If all fail, use every candidate."""
    rng, results = random.Random(seed), []
    for n in range(POOLS):
        results.append(build_grid(choose_pool(candidates, policy, rng), seed + n, RESTARTS, 30,
                                  policy["topic_mix"], policy["target_crossings"], policy_score(policy)))
    good = [r for r in results if r["ok"]]
    if good:
        return max(good, key=lambda r: r["score"])
    return build_grid(candidates, seed, RESTARTS * POOLS, 60,
                      policy["topic_mix"], policy["target_crossings"], policy_score(policy))


def create_puzzle(puzzle_id, news, policy, llm, seed=0):
    """Returns (puzzle without plays, details for the learning step)."""
    articles = news["articles"]
    by_id = {a["id"]: a for a in articles}
    candidates = find_candidates(articles, policy, llm)
    dropped = []
    for attempt in range(MAX_GRIDS):
        left = [c for c in candidates if c["answer"] not in {d["answer"] for d in dropped}]
        built = best_grid(left, policy, seed + 100 * attempt)
        if not built["ok"]:
            raise CreatorFailed(f"{built['reason']} from {len(left)} candidates")
        clues = write_clues(built["words"], articles, policy, llm)
        options = []
        for word in built["words"]:
            for clue in clues.get(word["answer"], []):
                if clue_problem(word["answer"], clue) is None:
                    options.append((word["answer"], clue))
        passed = fact_check(options, built["words"], articles, llm) if options else set()
        chosen = {}
        for n, (answer, clue) in enumerate(options):
            if n in passed:
                chosen.setdefault(answer, clue)  # the first good clue wins
        bad = [w["answer"] for w in built["words"] if w["answer"] not in chosen]
        if not bad:
            break
        dropped += [{"answer": a, "reason": "no clue passed the checks"} for a in bad]
    else:
        raise CreatorFailed(f"no full set of good clues after {MAX_GRIDS} grids: {dropped}")

    words, details = [], []
    for word in built["words"]:
        article, clue = by_id[word["article_id"]], chosen[word["answer"]]
        words.append({"id": word["id"], "direction": word["direction"], "row": word["row"],
                      "col": word["col"], "answer": word["answer"], "clue": clue, "topic": word["topic"],
                      "source": {"title": article["title"], "url": article["url"],
                                 "published_date": article["published_date"]}})
        details.append({"id": word["id"], "answer": word["answer"], "clue": clue, "topic": word["topic"],
                        "length": len(word["answer"]), "in_headline": word["in_headline"],
                        "familiarity": word["familiarity"],
                        "directness": policy["clue_directness"][word["topic"]]})
    puzzle = {"puzzle_id": puzzle_id, "news_date": news["news_date"], "grid": built["grid"],
              "words": words, "plays": []}
    info = {"policy_version": policy["version"], "candidates": len(candidates),
            "crossings": built["crossings"], "dropped": dropped, "words": details}
    return puzzle, info
