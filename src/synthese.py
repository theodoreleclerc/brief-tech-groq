import logging
from google import genai
from src.state import BriefTechState, ArticleState

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Tu es un veilleur technologique qui rédige une newsletter quotidienne approfondie et utile.

Règles de format STRICTES :
- Commence DIRECTEMENT par la première section, sans intro, sans titre de date, sans phrase d'accueil.
- Tu DOIS inclure une section pour CHACUN des thèmes fournis, sans exception.
- Si un thème manque d'actu notable, écris une phrase courte du type "Pas d'actu majeure aujourd'hui."
- Après chaque idée ou fait que tu mentionnes, cite la source avec un lien en markdown : [titre de l'article](url)
- Les articles marqués ⭐ proviennent de sources de confiance — donne-leur légèrement plus de poids.
- 3-5 points par thème.
- Pour chaque point : explique le contexte, ce qui se passe concrètement, et pourquoi c'est important. Minimum 2-3 phrases par point.
- Ne résume pas sèchement — développe, contextualise, donne de la substance.
- Pas de conclusion, pas d'outro.
- Langue : français."""


def _formater_preferred(articles: list[ArticleState]) -> str:
    lignes = ["\n=== ⭐ ARTICLES SOURCES PRIORITAIRES (à répartir dans les bonnes sections) ==="]
    for a in articles:
        lignes.append(f"⭐ [{a.date}] {a.titre} ({a.source}) | URL: {a.url}")
        if a.extrait:
            lignes.append(f"  {a.extrait[:200]}")
    return "\n".join(lignes)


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
            lignes.append("(aucun article collecté pour ce thème)")
            continue
        for a in arts:
            lignes.append(f"- [{a.date}] {a.titre} | URL: {a.url}")
            if a.extrait:
                lignes.append(f"  {a.extrait[:200]}")
    return "\n".join(lignes)


def _construire_prompt(brief: BriefTechState, topics: list[dict]) -> str:
    date_str = brief.date.strftime("%d/%m/%Y")
    noms = ", ".join(f"{t['emoji']} {t['nom']}" for t in topics)
    preferred_texte = _formater_preferred(brief.preferred_articles) if brief.preferred_articles else ""
    articles_texte = _formater_articles(brief.articles, topics)

    return (
        f"Brief Tech — {date_str}\n\n"
        f"Thèmes à couvrir OBLIGATOIREMENT : {noms}\n\n"
        f"{preferred_texte}\n\n"
        f"Articles généraux par thème :\n{articles_texte}\n\n"
        "Rédige le brief. Intègre les articles ⭐ dans les sections les plus pertinentes. "
        "Pour chaque point, développe en 2-3 phrases : contexte, ce qui se passe, pourquoi c'est notable. "
        "Cite chaque source avec [titre](url) directement après l'idée."
    )


def rediger_synthese(brief: BriefTechState, api_key: str, topics: list[dict] = None) -> str:
    topics = topics or []
    prompt = _construire_prompt(brief, topics)
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=genai.types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0.4,
                max_output_tokens=3000,
            ),
        )
        return response.text.strip()
    except Exception as e:
        logger.error(f"Erreur Gemini: {e}")
        return f"[Erreur de synthèse: {e}]"
