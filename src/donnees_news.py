import logging
from tavily import TavilyClient
from src.state import ArticleState

logger = logging.getLogger(__name__)

MAX_PAR_QUERY = 3
MAX_PREFERRED = 4

PREFERRED_DOMAINS = [
    "tldr.tech",
    "alphavantage.co",
    "thedeepview.co",
    "therundown.ai",
    "sebastianraschka.com",
    "substack.com",
    "developassion.com",
    "changelog.com",
]


def _search(client: TavilyClient, query: str, max_results: int,
            include_domains: list[str] | None = None) -> list[dict]:
    kwargs = dict(
        query=query,
        max_results=max_results,
        search_depth="advanced",
        topic="news",
        days=1,
    )
    if include_domains:
        kwargs["include_domains"] = include_domains
    try:
        return client.search(**kwargs).get("results", [])
    except Exception as e:
        logger.error(f"Erreur Tavily ({query[:40]}): {e}")
        return []


def fetch_articles_topic(client: TavilyClient, topic: dict) -> list[ArticleState]:
    vus = set()
    articles = []

    # 1. Recherche ciblée sur les sources préférées
    query_preferred = topic["queries"][0]
    for r in _search(client, query_preferred, MAX_PREFERRED, PREFERRED_DOMAINS):
        url = r.get("url", "")
        if url in vus:
            continue
        vus.add(url)
        articles.append(ArticleState(
            titre=r.get("title", ""),
            url=url,
            extrait=r.get("content", "")[:400],
            source=r.get("source", ""),
            date=r.get("published_date", "")[:10],
            topic_id=topic["id"],
            topic_nom=topic["nom"],
            preferred=True,
        ))

    # 2. Recherche générale
    for query in topic.get("queries", []):
        for r in _search(client, query, MAX_PAR_QUERY):
            url = r.get("url", "")
            if url in vus:
                continue
            vus.add(url)
            articles.append(ArticleState(
                titre=r.get("title", ""),
                url=url,
                extrait=r.get("content", "")[:400],
                source=r.get("source", ""),
                date=r.get("published_date", "")[:10],
                topic_id=topic["id"],
                topic_nom=topic["nom"],
                preferred=False,
            ))

    n_pref = sum(1 for a in articles if a.preferred)
    logger.info(f"  {topic['emoji']} {topic['nom']} : {len(articles)} articles ({n_pref} sources prioritaires)")
    return articles


def fetch_tous_articles(client: TavilyClient, topics: list[dict]) -> list[ArticleState]:
    tous = []
    urls_vus = set()
    for topic in topics:
        for a in fetch_articles_topic(client, topic):
            if a.url not in urls_vus:
                urls_vus.add(a.url)
                tous.append(a)
    return tous
