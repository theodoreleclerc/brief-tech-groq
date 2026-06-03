#!/usr/bin/env python3
"""
Brief tech quotidien — IA, Automatisation, Obsidian, No-code, Startups
Usage:
    python jobs/brief_tech.py morning [--dry-run]
    python jobs/brief_tech.py evening [--dry-run]
"""
import sys
import os
import logging
import argparse
from datetime import date
from pathlib import Path
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent.parent))
load_dotenv(Path(__file__).parent.parent / ".env")

import yaml

from src.state import BriefTechState
from src.donnees_news import fetch_tous_articles
from src.synthese import rediger_synthese
from src.email_sender import envoyer_brief, renvoyer_dernier_brief, deja_envoye, get_urls_deja_envoyees, marquer_articles_envoyes

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("brief_tech")


def run(session: str, dry_run: bool, force: bool = False):
    aujourd_hui = date.today()
    logger.info(f"=== Brief Tech — {aujourd_hui} — {session} ===")

    if not dry_run and not force and deja_envoye(aujourd_hui, session):
        logger.info("Brief déjà envoyé aujourd'hui pour cette session — arrêt.")
        return

    gemini_api_key = os.environ["GEMINI_API_KEY"]

    config_path = Path(__file__).parent.parent / "config" / "topics.yaml"
    with open(config_path) as f:
        topics = yaml.safe_load(f)["topics"]

    brief = BriefTechState(date=aujourd_hui, session=session, dry_run=dry_run)

    urls_deja_envoyees = get_urls_deja_envoyees()
    logger.info(f"Fetch news ({len(topics)} topics + sources prioritaires) — {len(urls_deja_envoyees)} URLs exclues...")
    brief.articles, brief.preferred_articles = fetch_tous_articles(topics, urls_deja_envoyees)
    logger.info(f"  {len(brief.articles)} articles généraux + {len(brief.preferred_articles)} articles prioritaires")

    logger.info("Rédaction de la synthèse (Gemini)...")
    brief.synthese_texte = rediger_synthese(brief, gemini_api_key, topics)

    logger.info("\n" + "─" * 60)
    print(brief.synthese_texte)
    logger.info("─" * 60 + "\n")

    if dry_run:
        logger.info("MODE DRY-RUN — email non envoyé.")
    else:
        logger.info("Envoi de l'email...")
        envoyer_brief(brief)
        toutes_urls = [a.url for a in brief.articles + brief.preferred_articles if a.url]
        marquer_articles_envoyes(toutes_urls)
        logger.info(f"Email envoyé — {len(toutes_urls)} URLs marquées.")

    logger.info("=== Brief terminé ===")


def main():
    parser = argparse.ArgumentParser(description="Brief tech quotidien")
    parser.add_argument("session", choices=["morning", "evening"])
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true", help="Régénère même si déjà envoyé aujourd'hui")
    parser.add_argument("--resend", action="store_true", help="Renvoie le dernier brief sans régénérer")
    args = parser.parse_args()

    if args.resend:
        renvoyer_dernier_brief(args.session)
    else:
        run(args.session, args.dry_run, args.force)


if __name__ == "__main__":
    main()
