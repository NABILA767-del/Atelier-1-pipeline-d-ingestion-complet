"""Étape 13 : orchestration d'une source (extraire -> déposer -> lire -> contrôler -> charger)."""
from datetime import date, timedelta
from pathlib import Path

from pipeline.client import HttpClient
from pipeline.config import load_card
from pipeline.controls import run_controls
from pipeline.logging_utils import log_event
from pipeline.readers import (read_bam_json, read_hcp_excel, read_hcp_pdf,
                              read_worldbank_json)
from pipeline.storage import (deposit_atomic, is_lot_done, make_lot_id,
                              register_lot, write_manifest)
from pipeline.warehouse import connect, upsert_versioned


def run_source(name, from_date, to_date):
    card = load_card(name)
    lot = make_lot_id(name, from_date, to_date)
    if is_lot_done(name, lot):
        log_event({"level": "INFO", "event": "skip_lot", "source": name, "lot": lot})
        return 0

    log_event({"level": "INFO", "event": "start", "source": name, "lot": lot})
    client = HttpClient(card)
    entries = []

    # ---- EXTRACT + DEPOSIT ----
    if name == "bam":
        d = date.fromisoformat(from_date)
        end = date.fromisoformat(to_date)
        while d <= end:
            for ep in card["extract"]["endpoints"]:
                r = client.send(ep["path"], {ep["date_param"]: d.isoformat()})
                if r.status_code == 200:
                    fname = f"{d.isoformat()}_{ep['name']}.json"
                    _, meta = deposit_atomic(name, lot, fname, r.content,
                                             client.base_url + ep["path"])
                    entries.append(meta)
            d += timedelta(days=1)
    elif name in ("hcp_cpi", "hcp_note"):
        idx = client.get(card["extract"]["index_path"]).json()
        for pub in idx.get("publications", []):
            r = client.get(pub["path"])
            _, meta = deposit_atomic(name, lot, pub["file"], r.content,
                                     client.base_url + pub["path"])
            entries.append(meta)
    elif name == "worldbank":
        for ind in card["extract"]["indicators"]:
            for pays in card["extract"]["countries"]:
                r = client.get(f"/v2/country/{pays}/indicator/{ind}",
                               {"page": 1, "per_page": 50, "date": card["extract"]["years"]})
                fname = f"{pays}_{ind}.json"
                _, meta = deposit_atomic(name, lot, fname, r.content,
                                         client.base_url + f"/v2/country/{pays}/indicator/{ind}")
                entries.append(meta)

    write_manifest(name, lot, entries)

    # ---- READ ----
    lot_dir = Path("var/raw") / name / f"ingest_date={date.today().isoformat()}" / lot
    dfs = []
    for e in entries:
        p = lot_dir / e["file"]
        if p.suffix == ".json" and name == "bam":
            dfs.append(read_bam_json(p))
        elif p.suffix == ".json" and name == "worldbank":
            dfs.append(read_worldbank_json(p))
        elif p.suffix == ".xlsx":
            dfs.append(read_hcp_excel(p))
        elif p.suffix == ".pdf":
            dfs.append(read_hcp_pdf(p))

    # ---- CONTROL + LOAD ----
    con = connect()
    rows = []
    for df in dfs:
        if df is not None and not df.empty:
            rows.extend(df.to_dict("records"))
    ok, msg = run_controls(con, name, lot, rows)
    if not ok:
        log_event({"level": "ALERT", "event": "control_fail", "source": name,
                   "lot": lot, "message": msg})
        return 0
    # on ne charge que les lignes avec valeur numérique (ignore les notes PDF)
        # on ne charge que les lignes avec valeur numérique (ignore les notes PDF)
    rows_to_load = [r for r in rows if r.get("valeur") is not None]

    # dédoublonner par clé (source, indicateur, pays, date)
    seen = set()
    deduped = []
    for r in rows_to_load:
        key = (r.get("source"), r.get("indicateur"), r.get("pays"), r.get("date"))
        if key in seen:
            continue
        seen.add(key)
        deduped.append(r)

    n = upsert_versioned(con, deduped, lot)
    register_lot(name, lot, n_files=len(entries))
    log_event({"level": "INFO", "event": "end", "source": name, "lot": lot, "n_rows": n})
    return n