"""Étape 7 : lecteurs JSON, Excel et PDF -> table longue."""
import json
from pathlib import Path

import pandas as pd
import pdfplumber

LONG_COLS = ["source", "indicateur", "pays", "date", "valeur"]


def read_bam_json(path: Path) -> pd.DataFrame:
    """Lit un JSON BAM (liste de devises ou de points de courbe)."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = []
    for item in data:
        if "libDevise" in item:
            rows.append({
                "source": "bam", "indicateur": "cours",
                "pays": item.get("libDevise"), "date": item.get("date"),
                "valeur": item.get("moyen"),
            })
        elif "maturite" in item or "taux" in item:
            rows.append({
                "source": "bam", "indicateur": "courbe",
                "pays": str(item.get("maturite", "")),
                "date": item.get("dateCourbe") or item.get("date"),
                "valeur": item.get("taux") or item.get("valeur"),
            })
    return pd.DataFrame(rows, columns=LONG_COLS)


def read_worldbank_json(path: Path) -> pd.DataFrame:
    """Lit un payload WB [head, rows] -> table longue (ignore les valeurs nulles)."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = data[1] if isinstance(data, list) and len(data) == 2 and isinstance(data[1], list) else data
    out = []
    for r in rows:
        val = r.get("value")
        if val is None:
            continue
        out.append({
            "source": "worldbank",
            "indicateur": r.get("indicator", {}).get("id"),
            "pays": r.get("countryiso3code"),
            "date": r.get("date"),
            "valeur": val,
        })
    return pd.DataFrame(out, columns=LONG_COLS)


def read_hcp_excel(path: Path) -> pd.DataFrame:
    """Lit un Excel HCP bilingue (FR/AR) -> table longue."""
    raw = pd.read_excel(path, engine="openpyxl", sheet_name=0, header=None)

    # Trouver la ligne d'en-tête contenant "DIVISIONS"
    header_row = None
    for i, row in raw.iterrows():
        if row.astype(str).str.contains("DIVISIONS", case=False, na=False).any():
            header_row = i
            break

    if header_row is None:
        return pd.DataFrame(columns=LONG_COLS)

    df = pd.read_excel(path, engine="openpyxl", sheet_name=0, header=header_row)
    df.columns = [str(c).strip() for c in df.columns]

    # Repérer les colonnes utiles (FR) : libellé, valeur, variation
    col_label = next((c for c in df.columns if "DIVISIONS" in c.upper()), df.columns[0])
    col_val = next((c for c in df.columns if "Décembre" in c or "Valeur" in c), None)
    col_var = next((c for c in df.columns if "Variation" in c), None)

    if col_val is None:
        col_val = df.columns[1]  # fallback : 2e colonne

    out = []
    for _, r in df.iterrows():
        label = r[col_label]
        val = r[col_val]
        if pd.isna(label) or pd.isna(val):
            continue
        try:
            val_f = float(val)
        except (TypeError, ValueError):
            continue
        out.append({
            "source": "hcp_cpi",
            "indicateur": "ipc",
            "pays": str(label)[:120],
            "date": "2026-12",     # à adapter : période du fichier
            "valeur": val_f,
        })
    return pd.DataFrame(out, columns=LONG_COLS)


def read_hcp_pdf(path: Path) -> pd.DataFrame:
    """Extrait le texte d'une note HCP PDF."""
    rows = []
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages):
            txt = page.extract_text() or ""
            rows.append({
                "source": "hcp_note", "indicateur": "note", "pays": "MAR",
                "date": None, "valeur": None, "texte": txt,
            })
    return pd.DataFrame(rows)