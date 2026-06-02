import logging
from groq import Groq
from src.state import BriefTechState, ArticleState

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Tu es un veilleur technologique qui rédige une newsletter quotidienne concise et utile.

Règles de format STRICTES :
- Tu DOIS inclure une section pour CHACUN des thèmes fournis, sans exception.
- Si un thème manque d'actu notable, écris une phrase courte du type "Pas d'actu majeure aujourd'hui."
- Après chaque idée ou fait que tu mentionnes, cite la source avec un lien en markdown : [titre de l'article](url)
- Les articles marqués ⭐ proviennent de sources de confiance — donne-leur légèrement plus de poids.
- 2-4 points par thème maximum.
- Direct, informatif, sans remplissage.
- Langue : français."""


def _formater_articles(articles: list[ArticleState], topics: list[dict]) -> str:
    par_topic_id: dict[str, list[ArticleState]] = {}
    for a in articles:
        par_topic_id.setdefault(a.topic_id, []).append(a)

    lignes = []
    for topic in topics:
        tid = topic["id"]
        arts = par_topic_id.get(tid, [])
        lignes.append(f"\n=== {topic['emoji']} {topic['nom']} ===")
        if not arts:
            lignes.append("(aucun article collecté)")
            continue
        for a in sorted(arts, key=lambda x: not x.preferred):
            prefix = "⭐ " if a.preferred else "- "
            lignes.append(f"{prefix}[{a.date}] {a.titre} | URL: {a.url}")
            if a.extrait:
                lignes.append(f"  {a.extrait[:250]}")
    return "\n".join(lignes)


def _construire_prompt(brief: BriefTechState, topics: list[dict]) -> str:
    date_str = brief.date.strftime("%d/%m/%Y")
    articles_texte = _formater_articles(brief.articles, topics)
    noms = ", ".join(f"{t['emoji']} {t['nom']}" for t in topics)

    return (
        f"Brief Tech — {date_str}\n\n"
        f"Thèmes à couvrir OBLIGATOIREMENT : {noms}\n\n"
        f"Articles collectés :\n{articles_texte}\n\n"
        "Rédige le brief. Pour chaque idée, cite la source avec [titre](url) directement dans le texte."
    )


def rediger_synthese(brief: BriefTechState, client: Groq, topics: list[dict] = None) -> str:
    topics = topics or []
    prompt = _construire_prompt(brief, topics)
    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
            max_tokens=1500,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        logger.error(f"Erreur Groq: {e}")
        return f"[Erreur de synthèse: {e}]"
