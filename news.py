"""Gets one day's news, sets each article's topic once, and saves one fixed file.

Dates are in Indian time (IST). Both agents use the same saved file.
"""
import re
import urllib.parse
from datetime import date, datetime, timedelta, timezone

from common import ROOT, StopRun, get_key, http_json, read_json, write_json

API = "https://freenewsapi.ai/v1/search"
IST = timezone(timedelta(hours=5, minutes=30))
FREE_DELAY = timedelta(hours=24)
TOPICS = ("sports", "entertainment", "current_affairs", "other")
SKIP = re.compile(r"horoscope|lottery|gold.?(rate|price)|silver.?(rate|price)|zodiac|panchang", re.I)
WIRE = re.compile(r"\b(AP|AFP|Reuters|Associated Press)\b")  # VOA pages that are not VOA's own text

# Words in the URL sections and headline that make the topic clear.
SECTION_TOPIC = {
    "sports": "sports sport cricket football tennis hockey badminton wrestling motorsport",
    "entertainment": "entertainment bollywood hollywood ollywood movies music television ott celebrity",
    "current_affairs": "politics business economy technology tech markets",
}
HEADLINE_TOPIC = {
    "sports": "cricket ipl odi t20 wicket fifa football tennis badminton hockey olympics",
    "entertainment": "actor actress film movie bollywood singer album trailer",
    "current_affairs": "election minister parliament senate congress budget tariff rupee sensex trump modi",
}
TOPIC_SYSTEM = """You sort news headlines into topics.
sports: any sport.
entertainment: films, music, television, celebrities.
current_affairs: politics, government, business, economy, technology.
other: everything else, such as crime, accidents, weather, health tips, lifestyle, religion.
Return one topic for every id."""


def day_window(day):
    """Start and end of an Indian day, as UTC times."""
    start = datetime.combine(date.fromisoformat(day), datetime.min.time(), IST)
    return start.astimezone(timezone.utc), (start + timedelta(days=1)).astimezone(timezone.utc)


def is_complete(day, now=None):
    """Free articles arrive 24 hours late, so a day is complete one day after it ends."""
    return (now or datetime.now(timezone.utc)) >= day_window(day)[1] + FREE_DELAY


def download(day, host):
    start, end = day_window(day)
    articles, offset = [], 0
    while True:
        query = urllib.parse.urlencode({
            "host": host, "lang": "en", "has_text": "true", "full_text": "true",
            "from": start.strftime("%Y-%m-%dT%H:%M:%SZ"), "to": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "size": 100, "offset": offset})
        status, data = http_json(f"{API}?{query}", {
            "Authorization": "Bearer " + get_key("NEWS_API_KEY"), "User-Agent": "crossword-project/1.0"})
        if status != 200:
            raise StopRun(f"The news API answered {status} for {host}.")
        articles += data["results"]
        offset += 100
        if offset >= data["total"] or not data["results"]:
            return articles


def clean_text(text, max_chars):
    """Remove links and extra spaces, then cut at the end of a sentence."""
    text = re.sub(r"https?://\S+|www\.\S+", "", text or "")
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= max_chars:
        return text
    cut = text[:max_chars]
    end = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "))
    return cut[:end + 1] if end > max_chars / 2 else cut.rsplit(" ", 1)[0]


def topic_from_rules(url, title, publisher_topic):
    """Return a topic, or None if the rules cannot decide."""
    if publisher_topic:
        return publisher_topic
    sections = urllib.parse.urlparse(url).path.lower().strip("/").split("/")[:-1]
    section_words = set(re.findall(r"[a-z0-9]+", " ".join(sections)))
    headline_words = set(re.findall(r"[a-z0-9]+", title.lower()))
    for words, table in ((section_words, SECTION_TOPIC), (headline_words, HEADLINE_TOPIC)):
        found = [topic for topic, names in table.items() if words & set(names.split())]
        if len(found) == 1:
            return found[0]
    return None


def topics_from_llm(articles, llm):
    ids = [str(n) for n in range(len(articles))]
    schema = {"type": "object", "required": ["topics"], "properties": {"topics": {
        "type": "array", "items": {"type": "object", "required": ["id", "topic"], "properties": {
            "id": {"type": "string"}, "topic": {"type": "string", "enum": list(TOPICS)}}}}}}
    data = {"headlines": [{"id": i, "headline": a["title"]} for i, a in zip(ids, articles)]}
    answer = {t["id"]: t["topic"] for t in llm.ask("topics", TOPIC_SYSTEM, data, schema)["topics"]}
    for i, article in zip(ids, articles):
        article["topic"] = answer.get(i, "other")
        article["topic_from"] = "llm"


def prepare(raw, day, config, llm):
    """Turn raw API results into the fixed article list for one day."""
    limits, articles, seen = config["articles"], [], set()
    for item in raw:
        title = re.sub(r"\s+", " ", item.get("title") or "").strip()
        title = re.sub(r"\s+\|\s+[^|]{3,30}$", "", title)  # drop the site name, as in "Story | Site"
        text = clean_text(item.get("text"), limits["max_chars"])
        same = re.sub(r"[^a-z0-9]", "", title.lower())
        published = datetime.fromisoformat(item["published_at"].replace("Z", "+00:00"))
        if (published.astimezone(IST).date().isoformat() != day or item["host"] not in config["publishers"]
                or len(text) < 300 or not title or same in seen or SKIP.search(title + item["url"])
                or (item["host"] == "www.voanews.com" and WIRE.search(item["text"]))):
            continue
        seen.add(same)
        articles.append({"id": item["id"], "title": title, "url": item["url"], "host": item["host"],
                         "published_date": day, "published_at": item["published_at"], "text": text,
                         "topic": topic_from_rules(item["url"], title, config["publishers"][item["host"]]),
                         "topic_from": "rules"})
    unclear = [a for a in articles if a["topic"] is None]
    if unclear:
        topics_from_llm(unclear, llm)
    chosen = []
    for topic in TOPICS:
        limit = limits["other"] if topic == "other" else limits["per_topic"]
        # The id is a hash of the URL, so this order is fixed and does not favour any story.
        chosen += sorted((a for a in articles if a["topic"] == topic), key=lambda a: a["id"])[:limit]
    return chosen


def get_news(day, config, llm, folder=ROOT / "data" / "news", download=download):
    """Load the saved day, or download and save it. A saved day never changes."""
    path = folder / f"{day}.json"
    if path.exists():
        return read_json(path)
    raw = [a for host in config["publishers"] for a in download(day, host)]
    articles = prepare(raw, day, config, llm)
    counts = {t: sum(a["topic"] == t for a in articles) for t in TOPICS}
    if min(counts[t] for t in TOPICS[:3]) < 4:
        raise StopRun(f"Too few articles on {day}: {counts}")
    news = {"news_date": day, "timezone": "IST", "complete": is_complete(day),
            "fetched_at": datetime.now(IST).isoformat(timespec="seconds"),
            "counts": counts, "articles": articles}
    if not news["complete"]:
        print(f"  WARNING: news for {day} is incomplete. Free articles arrive 24 hours late.")
    write_json(path, news)
    return news
