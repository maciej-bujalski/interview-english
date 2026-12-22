"""Mój notatnik słówek: słowa z filmów, pracy i rozmów trafiają do tych samych fiszek i lekcji co słówka z aplikacji."""

import re
from datetime import datetime

import duckdb
import pandas as pd

MOJE = "Moje"  # rozdział i kategoria własnych słówek


def _czysc(tekst: str, usun_znaki: str = "<>") -> str:
    """Bez znaków, które psują stronę (< >) albo klucz w bazie (dwukropek rozdziela rodzaj karty)."""
    return re.sub(r"\s+", " ", re.sub(f"[{usun_znaki}]", "", tekst)).strip()


def rozbij(tekst: str) -> list[tuple[str, str, str]]:
    """Linie „słowo - tłumaczenie ; przykład” na trójki. Łącznik w środku słowa (well-known) niczego nie dzieli."""
    wynik = []
    for linia in tekst.splitlines():
        poczatek, _, przyklad = linia.partition(";")
        slowo, *reszta = re.split(r"\s+[-–—]\s+|\s*[=\t]\s*", poczatek, maxsplit=1)
        if s := _czysc(slowo, "<>:"):
            wynik.append((s, _czysc(reszta[0]) if reszta else "", _czysc(przyklad)))
    return wynik


def dodaj(con: duckdb.DuckDBPyConnection, slowo: str, tlumaczenie: str, przyklad: str, czas: datetime | None = None) -> None:
    con.execute("INSERT INTO notatnik VALUES (?, ?, ?, ?, FALSE)", [czas or datetime.now(), slowo, tlumaczenie, przyklad])


def usun(con: duckdb.DuckDBPyConnection, slowo: str, czas: datetime | None = None) -> None:
    con.execute("INSERT INTO notatnik VALUES (?, ?, '', '', TRUE)", [czas or datetime.now(), slowo])


def moje_slowka(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Ostatnia wersja każdego słówka, najnowsze na górze, bez usuniętych."""
    return con.execute("""
        SELECT slowo, arg_max(tlumaczenie, czas) AS tlumaczenie, arg_max(przyklad, czas) AS przyklad
        FROM notatnik GROUP BY slowo HAVING NOT arg_max(usuniete, czas) ORDER BY max(czas) DESC""").df()


def dolacz(slowka: pd.DataFrame, bank: pd.DataFrame, moje: pd.DataFrame, poziom: str) -> pd.DataFrame:
    """Słówka do nauki z moimi na początku. Gdy słowo jest w aplikacji (także na wyższym poziomie), przykład bierzemy stamtąd."""
    if not len(moje):
        return slowka
    z_banku = bank.set_index("slowo")
    wiersze = []
    for w in moje.itertuples():
        x = z_banku.loc[w.slowo].to_dict() if w.slowo in z_banku.index else {"przyklad": "", "przyklad_pl": ""}
        if w.przyklad:
            x |= {"przyklad": w.przyklad, "przyklad_pl": ""}
        wiersze.append(x | {"slowo": w.slowo, "tlumaczenie": w.tlumaczenie or x.get("tlumaczenie", ""),
                            "kategoria": MOJE.lower(), "poziom": poziom, "rozdzial": MOJE})
    reszta = slowka[~slowka["slowo"].isin(moje["slowo"])]
    return pd.concat([pd.DataFrame(wiersze)[list(slowka.columns)], reszta], ignore_index=True)
