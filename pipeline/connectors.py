"""Étape 3 : connecteurs d'extraction, dont la pagination World Bank."""
from pipeline.client import HttpClient


def fetch_worldbank_all(card, indicator, country, year_range):
    """Récupère toutes les pages d'un indicateur World Bank (pagination complète)."""
    client = HttpClient(card)
    per_page = card["access"].get("per_page", 50)
    page = 1
    all_rows = []
    pages_log = []

    while True:
        params = {"page": page, "per_page": per_page, "date": year_range}
        r = client.get(f"/v2/country/{country}/indicator/{indicator}", params=params)
        payload = r.json()

        # Format standard WB : [head_dict, rows_list]
        if isinstance(payload, list) and len(payload) == 2 and isinstance(payload[0], dict):
            head, rows = payload[0], payload[1]
        else:
            head, rows = {}, payload if isinstance(payload, list) else []

        pages_log.append((page, len(rows)))
        if not rows:
            break
        all_rows.extend(rows)

        total_pages = head.get("pages", 1)
        if page >= total_pages:
            break
        page += 1

    return all_rows, pages_log