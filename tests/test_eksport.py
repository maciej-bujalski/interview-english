from datetime import date, datetime

import pandas as pd

from interview_english.baza import polacz, zapisz_karte, zapisz_odpowiedz
from interview_english.eksport import eksportuj
from interview_english.fiszki import Karta

SLOWKA = pd.DataFrame({"slowo": ["query", "index", "KPI"], "tlumaczenie": ["a", "b", "c"],
                       "przyklad": ["x", "y", "z"], "kategoria": ["SQL", "SQL", "BI"]})


def test_eksport(tmp_path):
    con = polacz(":memory:")
    zapisz_karte(con, Karta("query", 4, 30, 2.6, date(2027, 1, 17)))
    zapisz_karte(con, Karta("index", 1, 1, 2.3, date(2026, 12, 19)))
    for i, (slowo, dobra) in enumerate([("query", True), ("index", False), ("KPI", True)]):
        zapisz_odpowiedz(con, slowo, "fiszki", dobra, czas=datetime(2026, 12, 18, 20, i))
    zapisz_odpowiedz(con, "query", "luki", True, czas=datetime(2026, 12, 19, 8, 0))

    eksportuj(con, SLOWKA, tmp_path)

    odp = pd.read_csv(tmp_path / "odpowiedzi.csv")
    assert len(odp) == 4 and "kategoria" in odp

    dzienne = pd.read_csv(tmp_path / "dzienne.csv")
    d18 = dzienne[(dzienne["dzien"] == "2026-12-18") & (dzienne["kategoria"] == "SQL")].iloc[0]
    assert (d18["odpowiedzi"], d18["dobre"]) == (2, 1)

    karty = pd.read_csv(tmp_path / "karty.csv").set_index("slowo")
    assert karty.loc["query", "status"] == "opanowane"
    assert karty.loc["index", "status"] == "w nauce"
    assert karty.loc["KPI", "status"] == "nowe"
