import re
import smtplib
import logging
import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from src.state import BriefTechState

logger = logging.getLogger(__name__)


def _markdown_vers_html(texte: str) -> str:
    """Convertit markdown → HTML."""
    # Liens [texte](url)
    texte = re.sub(
        r'\[([^\]]+)\]\((https?://[^\)]+)\)',
        r'<a href="\2" style="color:#1e3a5f;font-weight:bold">\1</a>',
        texte
    )
    # Titres ### et ##
    texte = re.sub(r'^### (.+)$', r'<h3 style="color:#1e3a5f;margin-top:24px;margin-bottom:8px">\1</h3>', texte, flags=re.MULTILINE)
    texte = re.sub(r'^## (.+)$', r'<h2 style="color:#1e3a5f;margin-top:28px">\1</h2>', texte, flags=re.MULTILINE)
    # Séparateurs --- → <hr>
    texte = re.sub(r'^\s*---+\s*$', '<hr style="border:none;border-top:1px solid #e0e0e0;margin:16px 0">', texte, flags=re.MULTILINE)
    # Gras **texte**
    texte = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', texte)
    # Sauts de ligne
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
    destinataires = [e.strip() for e in os.environ["EMAIL_DESTINATAIRES"].split(",")]

    html = _construire_html(brief)
    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"Brief Tech — {brief.date.strftime('%d/%m/%Y')}"
    msg["From"] = os.environ["SMTP_USER"]
    msg["To"] = ", ".join(destinataires)
    msg.attach(MIMEText(html, "html"))

    try:
        with smtplib.SMTP(os.environ["SMTP_HOST"], int(os.environ["SMTP_PORT"])) as s:
            s.starttls()
            s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
            s.sendmail(os.environ["SMTP_USER"], destinataires, msg.as_string())
        logger.info(f"Email envoyé à {', '.join(destinataires)}")
        return True
    except Exception as e:
        logger.error(f"Erreur SMTP: {e}")
        raise
