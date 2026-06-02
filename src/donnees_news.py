import logging
from tavily import TavilyClient
from src.state import ArticleState

logger = logging.getLogger(__name__)

MAX_PAR_QUERY = 5
MAX_PAR_SOURCE = 3
MAX_PAR_TOPIC = 8
DAYS = 2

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

# Requête générale pour extraire le contenu récent de chaque newsletter
PREFERRED_QUERY = "artificial intelligence machine learning technology developer tools"


def _search(client: TavilyClient, query: str, max_results: int,
            include_domains: list[str] | None = None) -> list[dict]:
    kwargs = dict(
        query=query,
        max_results=max_results,
        search_depth="advanced",
        topic="news",
        days=DAYS,
    )
    if include_domains:
        kwargs["include_domains"] = include_domains
    try:
        return client.search(**kwargs).get("results", [])
    except Exception as e:
        logger.error(f"Erreur Tavily ({query[:40]}...): {e}")
        return []


def fetch_preferred_sources(client: TavilyClient) -> list[ArticleState]:
    """Une recherche dédiée par source prioritaire pour maximiser la couverture."""
    articles = []
    vus = set()
    for domain in PREFERRED_DOMAINS:
        results = _search(client, PREFERRED_QUERY, MAX_PAR_SOURCE, [domain])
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


def fetch_articles_topic(client: TavilyClient, topic: dict) -> list[ArticleState]:
    vus = set()
    articles = []
    for query in topic.get("queries", []):
        for r in _search(client, query, MAX_PAR_QUERY):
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


def fetch_tous_articles(client: TavilyClient, topics: list[dict]) -> tuple[list[ArticleState], list[ArticleState]]:
    """Retourne (articles_par_topic, articles_preferred)."""
    preferred = fetch_preferred_sources(client)

    tous = []
    urls_vus = {a.url for a in preferred}
    for topic in topics:
        for a in fetch_articles_topic(client, topic):
            if a.url not in urls_vus:
                urls_vus.add(a.url)
                tous.append(a)

    return tous, preferred
