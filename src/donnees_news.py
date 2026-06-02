import logging
from tavily import TavilyClient
from src.state import ArticleState

logger = logging.getLogger(__name__)

MAX_PAR_QUERY = 3


def fetch_articles_topic(client: TavilyClient, topic: dict) -> list[ArticleState]:
    vus = set()
    articles = []
    for query in topic.get("queries", []):
        try:
            response = client.search(
                query=query,
                max_results=MAX_PAR_QUERY,
                search_depth="advanced",
                topic="news",
                days=1,
            )
            for r in response.get("results", []):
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
                ))
        except Exception as e:
            logger.error(f"[{topic['id']}] Erreur Tavily: {e}")
    logger.info(f"  {topic['emoji']} {topic['nom']} : {len(articles)} articles")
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
