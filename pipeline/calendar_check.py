"""Étape 11 : calendrier de publication par source + détection de retard."""
from datetime import datetime, timezone

CALENDAR = {
    "bam": 2,           # quotidien ouvré -> tolérance 2 j
    "hcp_cpi": 120,     # irrégulier 2-4 mois
    "hcp_note": 35,     # vers le 20 du mois suivant
    "worldbank": 180,   # plusieurs fois par an
}


def check_lateness(source, last_published_iso):
    """Retourne (en_retard: bool, jours: int|None, seuil: int)."""
    if not last_published_iso:
        return True, None, CALENDAR.get(source)
    last = datetime.fromisoformat(last_published_iso.replace("Z", "+00:00"))
    if last.tzinfo is None:
        last = last.replace(tzinfo=timezone.utc)
    days = (datetime.now(timezone.utc) - last).days
    seuil = CALENDAR.get(source, 999)
    return days > seuil, days, seuil