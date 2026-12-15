"""Étape 13 : python rapport.py"""
import duckdb

con = duckdb.connect("var/warehouse.duckdb")

print("=== Observatoire macroéconomique du Maroc ===\n")

print("-- Dirham (cours BAM, derniere date) --")
print(con.execute("""
    SELECT pays, valeur, date FROM observations
    WHERE source='bam' AND indicateur='cours' AND valid_to IS NULL
    ORDER BY date DESC, pays LIMIT 8
""").fetchdf().to_string(index=False))

print("\n-- Taux (courbe BDT, derniere date) --")
print(con.execute("""
    SELECT pays AS maturite, valeur, date FROM observations
    WHERE source='bam' AND indicateur='courbe' AND valid_to IS NULL
    ORDER BY date DESC LIMIT 8
""").fetchdf().to_string(index=False))

print("\n-- Comparaison voisins (World Bank, derniere annee) --")
print(con.execute("""
    SELECT pays, indicateur, date, valeur FROM observations
    WHERE source='worldbank' AND valid_to IS NULL
    ORDER BY date DESC, pays LIMIT 12
""").fetchdf().to_string(index=False))

print("\n-- Volumetrie --")
print(con.execute("""
    SELECT source, COUNT(*) AS n FROM observations GROUP BY source ORDER BY source
""").fetchdf().to_string(index=False))