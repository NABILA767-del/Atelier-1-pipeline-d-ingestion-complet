"""Étapes 5 & 6 : lots rejouables, écriture atomique, manifeste."""
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

RAW_DIR = Path("var/raw")
LOTS_REGISTRY = Path("var/logs/lots.json")


def make_lot_id(*parts):
    """Identifiant de lot stable à partir des paramètres d'extraction."""
    h = hashlib.sha256("|".join(str(p) for p in parts).encode()).hexdigest()[:12]
    return h


def is_lot_done(source, lot):
    """Vrai si ce lot existe déjà dans le registre (idempotence)."""
    if not LOTS_REGISTRY.exists():
        return False
    reg = json.loads(LOTS_REGISTRY.read_text(encoding="utf-8"))
    return any(x["source"] == source and x["lot"] == lot for x in reg)


def register_lot(source, lot, n_files, status="ok"):
    LOTS_REGISTRY.parent.mkdir(parents=True, exist_ok=True)
    reg = json.loads(LOTS_REGISTRY.read_text(encoding="utf-8")) if LOTS_REGISTRY.exists() else []
    reg.append({
        "source": source,
        "lot": lot,
        "n_files": n_files,
        "status": status,
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    LOTS_REGISTRY.write_text(json.dumps(reg, indent=2, ensure_ascii=False), encoding="utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def deposit_atomic(source, lot, filename, content: bytes, url, ingest_date=None):
    """Écriture atomique : temp + os.replace. Retourne (chemin, entrée manifeste)."""
    ingest_date = ingest_date or datetime.now(timezone.utc).date().isoformat()
    lot_dir = RAW_DIR / source / f"ingest_date={ingest_date}" / lot
    lot_dir.mkdir(parents=True, exist_ok=True)

    final_path = lot_dir / filename
    tmp_path = final_path.with_suffix(final_path.suffix + ".tmp")
    tmp_path.write_bytes(content)
    os.replace(tmp_path, final_path)

    return final_path, {
        "file": filename,
        "size": len(content),
        "sha256": sha256_bytes(content),
        "url": url,
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def write_manifest(source, lot, entries, ingest_date=None):
    ingest_date = ingest_date or datetime.now(timezone.utc).date().isoformat()
    lot_dir = RAW_DIR / source / f"ingest_date={ingest_date}" / lot
    manifest = lot_dir / "manifest.json"
    manifest.write_text(
        json.dumps({"source": source, "lot": lot, "files": entries}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return manifest