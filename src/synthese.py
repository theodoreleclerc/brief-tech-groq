import logging
from groq import Groq
from src.state import BriefTechState, ArticleState

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Tu es un veilleur technologique qui rédige une newsletter quotidienne concise et utile.

Ton style :
- Direct, informatif, sans remplissage
- Tu regroupes les articles par thème et dégages ce qui est vraiment notable
- Tu cites le titre de l'article entre parenthèses comme source
- Tu ne répètes pas les mêmes infos plusieurs fois
- Si rien de notable pour un thème, tu l'omets plutôt que de remplir avec du vide
- Les articles marqués ⭐ proviennent de sources de confiance — donne-leur légèrement plus de poids dans ta sélection, sans ignorer les autres
- Langue : français"""


def _formater_articles(articles: list[ArticleState]) -> str:
    par_topic: dict[str, list[ArticleState]] = {}
    for a in articles:
        par_topic.setdefault(a.topic_nom, []).append(a)

    lignes = []
    for topic_nom, arts in par_topic.items():
        lignes.append(f"\n=== {topic_nom} ===")
        # Sources préférées en premier
        for a in sorted(arts, key=lambda x: not x.preferred):
            prefix = "⭐ " if a.preferred else "- "
            lignes.append(f"{prefix}[{a.date}] {a.titre} ({a.source})")
            if a.extrait:
                lignes.append(f"  {a.extrait[:250]}")
    return "\n".join(lignes)


def _construire_prompt(brief: BriefTechState) -> str:
    session_label = "matin" if brief.session == "morning" else "soir"
    date_str = brief.date.strftime("%d/%m/%Y")
    articles_texte = _formater_articles(brief.articles)

    return (
        f"Brief Tech — {date_str} — {session_label}\n\n"
        f"Voici les articles collectés :\n{articles_texte}\n\n"
        "Rédige un brief structuré par thème (uniquement les thèmes avec des actus notables). "
        "Pour chaque thème, 2-4 points maximum. "
        "Longueur totale : 300-500 mots."
    )


def rediger_synthese(brief: BriefTechState, client: Groq) -> str:
    prompt = _construire_prompt(brief)
    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
            max_tokens=1000,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        logger.error(f"Erreur Groq: {e}")
        return f"[Erreur de synthèse: {e}]"
