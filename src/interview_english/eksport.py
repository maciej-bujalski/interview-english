"""Eksport postępów do CSV dla raportu Power BI.

Uruchomienie: uv run python -m interview_english.eksport
"""

from pathlib import Path

import duckdb
import pandas as pd

from interview_english.baza import polacz
from interview_english.fiszki import wczytaj_slowka

KATALOG = Path(__file__).resolve().parents[2] / "powerbi" / "dane"
OPANOWANE_OD_DNI = 21

ZAPYTANIA = {
    # każda odpowiedź z kategorią słowa
    "odpowiedzi": """
        SELECT o.czas, CAST(o.czas AS DATE) AS dzien, o.slowo, s.kategoria, o.tryb, o.dobra, o.ocena
        FROM odpowiedzi o LEFT JOIN slowka s USING (slowo)
        ORDER BY o.czas
    """,
    # dzień x kategoria: ile odpowiedzi i ile dobrych
    "dzienne": """
        SELECT CAST(o.czas AS DATE) AS dzien, s.kategoria,
               COUNT(*) AS odpowiedzi, COUNT(*) FILTER (WHERE o.dobra) AS dobre
        FROM odpowiedzi o LEFT JOIN slowka s USING (slowo)
        GROUP BY ALL ORDER BY ALL
    """,
    # każde słowo ze stanem nauki (także jeszcze nie ćwiczone)
    "karty": f"""
        SELECT s.slowo, s.kategoria, k.powtorzenia, k.interwal, k.latwosc, k.termin,
               CASE WHEN k.slowo IS NULL THEN 'nowe'
                    WHEN k.interwal >= {OPANOWANE_OD_DNI} THEN 'opanowane'
                    ELSE 'w nauce' END AS status
        FROM slowka s LEFT JOIN karty k USING (slowo)
        ORDER BY s.kategoria, s.slowo
    """,
}


def eksportuj(con: duckdb.DuckDBPyConnection, slowka: pd.DataFrame, katalog: Path = KATALOG) -> None:
    katalog.mkdir(parents=True, exist_ok=True)
    con.register("slowka", slowka)
    for nazwa, sql in ZAPYTANIA.items():
        con.execute(sql).df().to_csv(katalog / f"{nazwa}.csv", index=False)
    con.unregister("slowka")


if __name__ == "__main__":
    eksportuj(polacz(), wczytaj_slowka())
    print(f"Zapisano CSV do {KATALOG}")
