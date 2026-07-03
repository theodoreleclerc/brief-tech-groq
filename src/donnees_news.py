import logging
from datetime import datetime, timezone, timedelta
from ddgs import DDGS
from src.state import ArticleState

logger = logging.getLogger(__name__)

MAX_PAR_QUERY = 5
MAX_PAR_SOURCE = 3
MAX_PAR_TOPIC = 8

PREFERRED_DOMAINS = [
    "venturebeat.com",
    "techcrunch.com",
    "huggingface.co",
    "producthunt.com",
    "wired.com",
    "theverge.com",
    "therundown.ai",
]

PREFERRED_QUERY = "AI tech news"


def _search(query: str, max_results: int, timelimit: str = "d", cutoff_hours: int = 24) -> list[dict]:
    cutoff = datetime.now(timezone.utc) - timedelta(hours=cutoff_hours)
    try:
        results = []
        for r in DDGS().news(query, max_results=max_results, timelimit=timelimit):
            date_str = r.get("date", "")
            if date_str:
                try:
                    pub_dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
                    if pub_dt.tzinfo is None:
                        pub_dt = pub_dt.replace(tzinfo=timezone.utc)
                    if pub_dt < cutoff:
                        continue
                except ValueError:
                    pass
            results.append({
                "title":          r.get("title", ""),
                "url":            r.get("url", ""),
                "content":        r.get("body", "")[:300],
                "source":         r.get("source", ""),
                "published_date": date_str[:10],
            })
        return results
    except Exception as e:
        logger.error(f"Erreur DDG ({query[:40]}...): {e}")
        return []


def _search_with_fallback(query: str, max_results: int) -> list[dict]:
    """Essaie 24h d'abord, repasse à 1 semaine si aucun résultat."""
    results = _search(query, max_results, timelimit="d", cutoff_hours=24)
    if not results:
        results = _search(query, max_results, timelimit="w", cutoff_hours=168)
    return results


def fetch_preferred_sources() -> list[ArticleState]:
    articles = []
    vus = set()
    for domain in PREFERRED_DOMAINS:
        results = _search_with_fallback(f"{PREFERRED_QUERY} {domain}", MAX_PAR_SOURCE)
        for r in results:
            url = r.get("url", "")
            if url in vus:
                continue
            vus.add(url)
            articles.append(ArticleState(
                titre=r.get("title", ""),
                url=url,
                extrait=r.get("content", "")[:300],
                source=domain,
                date=r.get("published_date", "")[:10],
                topic_id="preferred",
                topic_nom="Sources prioritaires",
                preferred=True,
            ))
    logger.info(f"  ⭐ Sources prioritaires : {len(articles)} articles ({len(PREFERRED_DOMAINS)} sources)")
    return articles


def fetch_articles_topic(topic: dict) -> list[ArticleState]:
    vus = set()
    articles = []
    for query in topic.get("queries", []):
        for r in _search_with_fallback(query, MAX_PAR_QUERY):
            url = r.get("url", "")
            if url in vus:
                continue
            vus.add(url)
            articles.append(ArticleState(
                titre=r.get("title", ""),
                url=url,
                extrait=r.get("content", "")[:300],
                source=r.get("source", ""),
                date=r.get("published_date", "")[:10],
                topic_id=topic["id"],
                topic_nom=topic["nom"],
                preferred=False,
            ))
    articles = articles[:MAX_PAR_TOPIC]
    logger.info(f"  {topic['emoji']} {topic['nom']} : {len(articles)} articles")
    return articles


def fetch_tous_articles(topics: list[dict], urls_deja_envoyees: set[str] | None = None) -> tuple[list[ArticleState], list[ArticleState]]:
    """Retourne (articles_par_topic, articles_preferred) — exclut les URLs déjà envoyées."""
    exclus = urls_deja_envoyees or set()

    preferred = [a for a in fetch_preferred_sources() if a.url not in exclus]

    tous = []
    urls_vus = exclus | {a.url for a in preferred}
    for topic in topics:
        for a in fetch_articles_topic(topic):
            if a.url not in urls_vus:
                urls_vus.add(a.url)
                tous.append(a)

    return tous, preferred
