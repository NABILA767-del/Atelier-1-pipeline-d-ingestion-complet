"""Étape 13 : python ingest.py --from 2026-11-02 --to 2026-12-01"""
import argparse

from pipeline.run_source import run_source

SOURCES = ["bam", "hcp_cpi", "hcp_note", "worldbank"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="from_date", required=True)
    ap.add_argument("--to", dest="to_date", required=True)
    args = ap.parse_args()

    total = 0
    for name in SOURCES:
        n = run_source(name, args.from_date, args.to_date)
        total += n
        print(f"{name:<12} {n:>6} lignes")
    print(f"{'TOTAL':<12} {total:>6} lignes")


if __name__ == "__main__":
    main()