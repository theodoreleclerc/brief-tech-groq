import smtplib
import logging
import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from src.state import BriefTechState, ArticleState

logger = logging.getLogger(__name__)

TOPIC_EMOJIS = {
    "ia": "🤖",
    "automatisation": "⚙️",
    "obsidian": "🗒️",
    "nocode": "🔧",
    "startups": "🚀",
}


def _construire_html(brief: BriefTechState) -> str:
    session_label = "Matin" if brief.session == "morning" else "Soir"
    date_str = brief.date.strftime("%d/%m/%Y")
    synthese_html = brief.synthese_texte.replace("\n", "<br>")

    # Grouper articles par topic pour la section Sources
    par_topic: dict[str, list[ArticleState]] = {}
    for a in brief.articles:
        par_topic.setdefault(a.topic_nom, []).append(a)

    sources_html = ""
    for topic_nom, arts in par_topic.items():
        liens = ""
        for a in arts:
            if not a.url:
                continue
            date_span = f"<span style='color:#888'> ({a.date})</span>" if a.date else ""
            liens += f"<li><a href='{a.url}' style='color:#1e3a5f'>{a.titre}</a>{date_span}</li>"
        if liens:
            sources_html += (
                f"<div style='margin-bottom:10px'>"
                f"<b>{topic_nom}</b>"
                f"<ul style='margin:4px 0 0 0;padding-left:18px;font-size:13px'>{liens}</ul>"
                f"</div>"
            )

    return f"""<!DOCTYPE html>
<html><body style="font-family:Arial,sans-serif;max-width:700px;margin:auto">
<h2 style="color:#1e3a5f">Brief Tech — {session_label} — {date_str}</h2>
<hr>
<p>{synthese_html}</p>
<hr>
<h3>Sources</h3>
{sources_html}
<hr>
<p style="font-size:11px;color:#888">Brief de veille technologique — généré automatiquement.</p>
</body></html>"""


def envoyer_brief(brief: BriefTechState) -> bool:
    destinataires = [e.strip() for e in os.environ["EMAIL_DESTINATAIRES"].split(",")]
    session_label = "Matin" if brief.session == "morning" else "Soir"

    html = _construire_html(brief)
    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"Brief Tech — {session_label} — {brief.date.strftime('%d/%m/%Y')}"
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
