import re
import sqlite3
import smtplib
import logging
import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import date
from pathlib import Path
from src.state import BriefTechState

logger = logging.getLogger(__name__)

DB_PATH = Path(__file__).parent.parent / "data" / "etat.sqlite"


def _init_db():
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS envois (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            session TEXT NOT NULL,
            envoye_a TEXT NOT NULL,
            sujet TEXT,
            html_contenu TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    conn.commit()
    conn.close()


def deja_envoye(date_brief: date, session: str) -> bool:
    _init_db()
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute(
        "SELECT 1 FROM envois WHERE date=? AND session=?",
        (date_brief.isoformat(), session),
    ).fetchone()
    conn.close()
    return row is not None


def get_dernier_brief(session: str) -> tuple[str, str] | None:
    """Retourne (sujet, html) du dernier brief envoyé pour cette session, ou None."""
    _init_db()
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute(
        "SELECT sujet, html_contenu FROM envois WHERE session=? AND html_contenu IS NOT NULL ORDER BY created_at DESC LIMIT 1",
        (session,),
    ).fetchone()
    conn.close()
    return (row[0], row[1]) if row else None


def _enregistrer_envoi(date_brief: date, session: str, destinataires: str, sujet: str, html: str):
    _init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO envois (date, session, envoye_a, sujet, html_contenu) VALUES (?,?,?,?,?)",
        (date_brief.isoformat(), session, destinataires, sujet, html),
    )
    conn.commit()
    conn.close()


def _markdown_vers_html(texte: str) -> str:
    texte = re.sub(
        r'\[([^\]]+)\]\((https?://[^\)]+)\)',
        r'<a href="\2" style="color:#1e3a5f;font-weight:bold">\1</a>',
        texte
    )
    texte = re.sub(r'^### (.+)$', r'<h3 style="color:#1e3a5f;margin-top:24px;margin-bottom:8px">\1</h3>', texte, flags=re.MULTILINE)
    texte = re.sub(r'^## (.+)$', r'<h2 style="color:#1e3a5f;margin-top:28px">\1</h2>', texte, flags=re.MULTILINE)
    texte = re.sub(r'^\s*---+\s*$', '<hr style="border:none;border-top:1px solid #e0e0e0;margin:16px 0">', texte, flags=re.MULTILINE)
    texte = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', texte)
    texte = texte.replace("\n", "<br>")
    return texte


def _construire_html(brief: BriefTechState) -> str:
    date_str = brief.date.strftime("%d/%m/%Y")
    synthese_html = _markdown_vers_html(brief.synthese_texte)
    return f"""<!DOCTYPE html>
<html><body style="font-family:Arial,sans-serif;max-width:700px;margin:auto;line-height:1.6">
<h2 style="color:#1e3a5f">Brief Tech — {date_str}</h2>
<hr>
{synthese_html}
<hr>
<p style="font-size:11px;color:#888">Brief de veille technologique — généré automatiquement.</p>
</body></html>"""


def envoyer_brief(brief: BriefTechState) -> bool:
    destinataires_str = os.environ["EMAIL_DESTINATAIRES"]
    destinataires = [e.strip() for e in destinataires_str.split(",")]

    html = _construire_html(brief)
    sujet = f"Brief Tech — {brief.date.strftime('%d/%m/%Y')}"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = sujet
    msg["From"] = os.environ["SMTP_USER"]
    msg["To"] = ", ".join(destinataires)
    msg.attach(MIMEText(html, "html"))

    try:
        with smtplib.SMTP(os.environ["SMTP_HOST"], int(os.environ["SMTP_PORT"])) as s:
            s.starttls()
            s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
            s.sendmail(os.environ["SMTP_USER"], destinataires, msg.as_string())
        _enregistrer_envoi(brief.date, brief.session, destinataires_str, sujet, html)
        logger.info(f"Email envoyé à {destinataires_str}")
        return True
    except Exception as e:
        logger.error(f"Erreur SMTP: {e}")
        raise


def renvoyer_dernier_brief(session: str) -> bool:
    """Renvoie le dernier brief stocké sans régénérer le contenu."""
    dernier = get_dernier_brief(session)
    if not dernier:
        logger.error(f"Aucun brief stocké pour la session '{session}'.")
        return False

    sujet, html = dernier
    destinataires_str = os.environ["EMAIL_DESTINATAIRES"]
    destinataires = [e.strip() for e in destinataires_str.split(",")]

    msg = MIMEMultipart("alternative")
    msg["Subject"] = sujet
    msg["From"] = os.environ["SMTP_USER"]
    msg["To"] = ", ".join(destinataires)
    msg.attach(MIMEText(html, "html"))

    try:
        with smtplib.SMTP(os.environ["SMTP_HOST"], int(os.environ["SMTP_PORT"])) as s:
            s.starttls()
            s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
            s.sendmail(os.environ["SMTP_USER"], destinataires, msg.as_string())
        logger.info(f"Dernier brief renvoyé à {destinataires_str}")
        return True
    except Exception as e:
        logger.error(f"Erreur SMTP: {e}")
        raise
