from dataclasses import dataclass, field
from datetime import date
from typing import Optional


@dataclass
class ArticleState:
    titre: str
    url: str
    extrait: str
    source: str
    date: str
    topic_id: str
    topic_nom: str
    preferred: bool = False


@dataclass
class BriefTechState:
    date: date
    session: str  # "morning" ou "evening"
    articles: list[ArticleState] = field(default_factory=list)
    preferred_articles: list[ArticleState] = field(default_factory=list)
    synthese_texte: str = ""
    dry_run: bool = False
