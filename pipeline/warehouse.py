"""Étape 8 : entrepôt DuckDB (observations versionnées + quarantine)."""
import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb

DB_PATH = Path("var/warehouse.duckdb")
QUARANTINE_DIR = Path("var/quarantine")


def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH))
    con.execute("""
        CREATE TABLE IF NOT EXISTS observations (
            source      VARCHAR,
            indicateur  VARCHAR,
            pays        VARCHAR,
            date        VARCHAR,
            valeur      DOUBLE,
            valid_from  TIMESTAMP,
            valid_to    TIMESTAMP,
            ingest_ts   TIMESTAMP,
            lot         VARCHAR,
            PRIMARY KEY (source, indicateur, pays, date, valid_from)
        )
    """)
    con.execute("""
        CREATE TABLE IF NOT EXISTS quarantine (
            source      VARCHAR,
            lot         VARCHAR,
            reason      VARCHAR,
            payload     VARCHAR,
            ts          TIMESTAMP
        )
    """)
    return con


def now_utc():
    return datetime.now(timezone.utc).replace(tzinfo=None)



def upsert_versioned(con, rows, lot):
    """Insère en gérant les révisions (ferme l'ancienne version si valeur changée)."""
    from datetime import timedelta
    base_ts = now_utc()
    for i, r in enumerate(rows):
        ts = base_ts + timedelta(microseconds=i)   # valid_from unique par ligne
        cur = con.execute("""
            SELECT valeur, valid_from FROM observations
            WHERE source=? AND indicateur=? AND pays=? AND date=? AND valid_to IS NULL
        """, [r["source"], r["indicateur"], r["pays"], r["date"]]).fetchone()

        if cur is None:
            con.execute("INSERT INTO observations VALUES (?,?,?,?,?,?,?,?,?)",
                        [r["source"], r["indicateur"], r["pays"], r["date"],
                         r["valeur"], ts, None, ts, lot])
        elif cur[0] != r["valeur"]:
            con.execute("""UPDATE observations SET valid_to=?
                           WHERE source=? AND indicateur=? AND pays=? AND date=? AND valid_from=?""",
                        [ts, r["source"], r["indicateur"], r["pays"], r["date"], cur[1]])
            con.execute("INSERT INTO observations VALUES (?,?,?,?,?,?,?,?,?)",
                        [r["source"], r["indicateur"], r["pays"], r["date"],
                         r["valeur"], ts, None, ts, lot])
    return len(rows)

def quarantine_row(con, source, lot, reason, payload):
    QUARANTINE_DIR.mkdir(parents=True, exist_ok=True)
    ts = now_utc()
    con.execute("INSERT INTO quarantine VALUES (?,?,?,?,?)",
                [source, lot, reason, json.dumps(payload, ensure_ascii=False), ts])
    qfile = QUARANTINE_DIR / source / f"{lot}.json"
    qfile.parent.mkdir(parents=True, exist_ok=True)
    qfile.write_text(json.dumps({"reason": reason, "payload": payload}, indent=2, ensure_ascii=False),
                     encoding="utf-8")
    return qfile