"""Étape 9 : contrôles de schéma, volume, nulls -> quarantaine si échec."""
from pipeline.warehouse import quarantine_row

REQUIRED = {"source", "indicateur", "pays", "date", "valeur"}


def check_schema(rows):
    if not rows:
        return False, "volume nul"
    missing = REQUIRED - set(rows[0].keys())
    if missing:
        return False, f"champs manquants: {sorted(missing)}"
    return True, "schéma OK"


def check_nulls(rows):
    # On ne contrôle les nulls que sur les lignes qui prétendent avoir une valeur numérique
    numeric = [r for r in rows if r.get("valeur") is not None]
    bad = [r for r in numeric if r.get("date") in (None, "")]
    if bad:
        return False, f"{len(bad)} lignes avec date nulle"
    return True, "valeurs OK"


def run_controls(con, source, lot, rows):
    for fn in (check_schema, check_nulls):
        ok, msg = fn(rows)
        if not ok:
            quarantine_row(con, source, lot, f"{fn.__name__}: {msg}", rows[:3])
            return False, msg
    return True, "contrôles OK"