"""Étape 4 : extraction incrémentale BAM (gère les 204 jours fériés)."""
from datetime import date, timedelta
from pipeline.client import HttpClient


def fetch_bam_incremental(card, start, end):
    client = HttpClient(card)
    d = start
    results = []
    while d <= end:
        for ep in card["extract"]["endpoints"]:
            params = {ep["date_param"]: d.isoformat()}
            r = client.send(ep["path"], params)
            if r.status_code == 204:
                results.append((d.isoformat(), ep["name"], 204, 0))
            elif r.status_code == 200:
                data = r.json()
                n = len(data) if isinstance(data, list) else 1
                results.append((d.isoformat(), ep["name"], 200, n))
            else:
                results.append((d.isoformat(), ep["name"], r.status_code, 0))
        d += timedelta(days=1)
    return results