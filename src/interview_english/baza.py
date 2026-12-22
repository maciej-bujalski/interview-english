"""Baza DuckDB: stan fiszek i historia wszystkich odpowiedzi.

Lokalnie plik dane/nauka.duckdb. Gdy ustawiony jest MOTHERDUCK_TOKEN, ta sama baza w chmurze (MotherDuck),
dzięki czemu telefon, tablet i komputer widzą te same postępy.
"""

import os
from dataclasses import astuple
from datetime import date, datetime
from pathlib import Path

import duckdb
import pandas as pd

from interview_english.fiszki import NAUCZONE_DNI, Karta

PLIK = Path(__file__).resolve().parents[2] / "dane" / "nauka.duckdb"
BAZA_W_CHMURZE = "interview_english"

SCHEMAT = """
CREATE TABLE IF NOT EXISTS karty (
    slowo VARCHAR PRIMARY KEY,
    powtorzenia INTEGER,
    interwal INTEGER,
    latwosc DOUBLE,
    termin DATE
);
CREATE TABLE IF NOT EXISTS odpowiedzi (
    czas TIMESTAMP,
    slowo VARCHAR,
    tryb VARCHAR,      -- fiszki / pl_en / luki
    dobra BOOLEAN,
    ocena INTEGER      -- tylko fiszki: 1, 3, 4, 5
);
CREATE TABLE IF NOT EXISTS wyniki (
    czas TIMESTAMP,
    rodzaj VARCHAR,    -- rozdzial / egzamin / czytanie
    zakres VARCHAR,    -- np. T2, B1, id tekstu
    dobre INTEGER,
    wszystkie INTEGER
);
CREATE TABLE IF NOT EXISTS moje (
    czas TIMESTAMP,
    pytanie VARCHAR,
    tekst VARCHAR      -- moja przygotowana odpowiedź; każda wersja zostaje w historii
);
CREATE TABLE IF NOT EXISTS xp (
    czas TIMESTAMP,
    zrodlo VARCHAR,    -- lekcja (lekcja dnia); później także inne ćwiczenia
    punkty INTEGER
);
CREATE TABLE IF NOT EXISTS prace (
    czas TIMESTAMP,
    zadanie VARCHAR,   -- id zadania z dane/pisanie.json, np. W-01
    tekst VARCHAR,
    slowa INTEGER,
    spelnione INTEGER, -- ile punktów listy kontrolnej spełnionych
    wszystkie INTEGER
);
CREATE TABLE IF NOT EXISTS wypowiedzi (
    czas TIMESTAMP,
    rodzaj VARCHAR,    -- monolog / pytanie / praca / shadowing
    zadanie VARCHAR,   -- id z dane/mowienie.json, np. M-01
    tekst VARCHAR,     -- rozpoznany albo wpisany tekst
    sekundy DOUBLE,    -- długość nagrania; NULL, gdy tekst był wpisany
    slowa INTEGER
);
CREATE TABLE IF NOT EXISTS przebiegi (
    czas TIMESTAMP,
    rodzaj VARCHAR,    -- Lekcja dnia / Podręcznik / Test rozdziału
    nazwa VARCHAR,     -- np. tytuł lekcji albo rozdział
    dobre INTEGER,
    wszystkie INTEGER,
    zadania VARCHAR    -- JSON: każde zadanie z moją odpowiedzią, do późniejszego podglądu
);
CREATE TABLE IF NOT EXISTS rozmowy (
    czas TIMESTAMP,
    termin DATE,       -- umówiona rozmowa; NULL = odwołana albo już po niej
    firma VARCHAR
);
CREATE TABLE IF NOT EXISTS notatnik (
    czas TIMESTAMP,
    slowo VARCHAR,     -- moje słówko; liczy się ostatni wpis
    tlumaczenie VARCHAR,
    przyklad VARCHAR,
    usuniete BOOLEAN
);
CREATE TABLE IF NOT EXISTS poziom_testy (
    czas TIMESTAMP,
    poziom VARCHAR,    -- wynik w skali CEFR, np. B1+
    dobre INTEGER,
    wszystkie INTEGER,
    szczegoly VARCHAR  -- JSON: {poziom: [dobre, wszystkie]}
);
"""


def polacz(sciezka: str | Path | None = None) -> duckdb.DuckDBPyConnection:
    token = os.environ.get("MOTHERDUCK_TOKEN") or os.environ.get("motherduck_token")
    if sciezka is None and token:
        # najpierw upewniamy się, że baza istnieje, potem łączymy się od razu z nią:
        # kursory (osobne na każdą sesję) dziedziczą bazę z adresu, ale nie z polecenia USE
        with duckdb.connect(f"md:?motherduck_token={token}") as start:
            start.execute(f"CREATE DATABASE IF NOT EXISTS {BAZA_W_CHMURZE}")
        con = duckdb.connect(f"md:{BAZA_W_CHMURZE}?motherduck_token={token}")
    else:
        con = duckdb.connect(str(sciezka or PLIK))
    con.execute(SCHEMAT)
    przenies_dobre_do_nauczonych(con)
    return con


def przenies_dobre_do_nauczonych(con: duckdb.DuckDBPyConnection) -> None:
    """Karty, których ostatnia odpowiedź była dobra, a mają krótki termin (stara zasada powtórek), idą do nauczonych."""
    con.execute(f"""
        UPDATE karty SET interwal = {NAUCZONE_DNI}, powtorzenia = greatest(powtorzenia, 1),
               termin = CAST(o.czas AS DATE) + {NAUCZONE_DNI}
        FROM (SELECT slowo, max(czas) AS czas, arg_max(dobra, czas) AS dobra FROM odpowiedzi GROUP BY slowo) o
        WHERE karty.slowo = o.slowo AND o.dobra AND karty.interwal < {NAUCZONE_DNI}""")


def zapisz_karte(con: duckdb.DuckDBPyConnection, karta: Karta) -> None:
    con.execute("INSERT OR REPLACE INTO karty VALUES (?, ?, ?, ?, ?)", list(astuple(karta)))


def wczytaj_karty(con: duckdb.DuckDBPyConnection) -> dict[str, Karta]:
    wiersze = con.execute("SELECT slowo, powtorzenia, interwal, latwosc, termin FROM karty").fetchall()
    return {w[0]: Karta(*w) for w in wiersze}


def zapisz_odpowiedz(con: duckdb.DuckDBPyConnection, slowo: str, tryb: str, dobra: bool,
                     ocena: int | None = None, czas: datetime | None = None) -> None:
    con.execute("INSERT INTO odpowiedzi VALUES (?, ?, ?, ?, ?)",
                [czas or datetime.now(), slowo, tryb, dobra, ocena])


def historia(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    return con.execute("SELECT * FROM odpowiedzi ORDER BY czas").df()


def zapisz_moja(con: duckdb.DuckDBPyConnection, pytanie: str, tekst: str, czas: datetime | None = None) -> None:
    con.execute("INSERT INTO moje VALUES (?, ?, ?)", [czas or datetime.now(), pytanie, tekst])


def moje_odpowiedzi(con: duckdb.DuckDBPyConnection) -> dict[str, str]:
    """Najnowsza wersja mojej odpowiedzi na każde pytanie."""
    wiersze = con.execute("""
        SELECT pytanie, arg_max(tekst, czas) FROM moje GROUP BY pytanie ORDER BY pytanie""").fetchall()
    return dict(wiersze)


def zapisz_wynik(con: duckdb.DuckDBPyConnection, rodzaj: str, zakres: str, dobre: int, wszystkie: int,
                 czas: datetime | None = None) -> None:
    con.execute("INSERT INTO wyniki VALUES (?, ?, ?, ?, ?)", [czas or datetime.now(), rodzaj, zakres, dobre, wszystkie])


def wyniki(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    return con.execute("SELECT * FROM wyniki ORDER BY czas DESC").df()


def najlepsze(con: duckdb.DuckDBPyConnection, rodzaj: str) -> dict[str, float]:
    """Najlepszy wynik (odsetek) dla każdego zakresu, np. rozdziału albo tekstu."""
    return dict(con.execute("""
        SELECT zakres, MAX(dobre / wszystkie) FROM wyniki WHERE rodzaj = ? GROUP BY zakres""", [rodzaj]).fetchall())


def kursor(con: duckdb.DuckDBPyConnection, baza: str | None = None,
           schemat: bool = True) -> duckdb.DuckDBPyConnection:
    """Osobny kursor dla sesji, ustawiony na tę samą bazę co połączenie główne.

    W MotherDuck nowy kursor startuje w domyślnej bazie konta, więc bez USE nie widzi tabel aplikacji.
    Schemat wykonujemy też tutaj: połączenie w chmurze żyje dłużej niż wersja kodu, więc tabela dodana
    w nowej wersji powstaje przy pierwszej sesji po wdrożeniu (CREATE TABLE IF NOT EXISTS niczego nie usuwa)."""
    baza = baza or con.execute("SELECT current_database()").fetchone()[0]
    k = con.cursor()
    k.execute(f'USE "{baza}"')
    if schemat:
        k.execute(SCHEMAT)
        przenies_dobre_do_nauczonych(k)
    return k


def zapisz_xp(con: duckdb.DuckDBPyConnection, zrodlo: str, punkty: int, czas: datetime | None = None) -> None:
    con.execute("INSERT INTO xp VALUES (?, ?, ?)", [czas or datetime.now(), zrodlo, punkty])


def suma_xp(con: duckdb.DuckDBPyConnection) -> int:
    return int(con.execute("SELECT COALESCE(SUM(punkty), 0) FROM xp").fetchone()[0])


def xp_dnia(con: duckdb.DuckDBPyConnection, dzien) -> int:
    return int(con.execute("SELECT COALESCE(SUM(punkty), 0) FROM xp WHERE CAST(czas AS DATE) = ?", [dzien]).fetchone()[0])


def liczba_lekcji(con: duckdb.DuckDBPyConnection) -> int:
    return con.execute("SELECT COUNT(*) FROM xp WHERE zrodlo = 'lekcja'").fetchone()[0]


def zapisz_prace(con: duckdb.DuckDBPyConnection, zadanie: str, tekst: str, slowa: int, spelnione: int,
                 wszystkie: int, czas: datetime | None = None) -> None:
    con.execute("INSERT INTO prace VALUES (?, ?, ?, ?, ?, ?)",
                [czas or datetime.now(), zadanie, tekst, slowa, spelnione, wszystkie])


def prace(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Wszystkie zapisane prace pisemne, najnowsze na górze."""
    return con.execute("SELECT * FROM prace ORDER BY czas DESC").df()


def zapisz_wypowiedz(con: duckdb.DuckDBPyConnection, rodzaj: str, zadanie: str, tekst: str, sekundy: float | None,
                     slowa: int, czas: datetime | None = None) -> None:
    con.execute("INSERT INTO wypowiedzi VALUES (?, ?, ?, ?, ?, ?)",
                [czas or datetime.now(), rodzaj, zadanie, tekst, sekundy, slowa])


def wypowiedzi(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Wszystkie wypowiedzi z sekcji Mówienie, najnowsze na górze."""
    return con.execute("SELECT * FROM wypowiedzi ORDER BY czas DESC").df()


def zapisz_test_poziomujacy(con: duckdb.DuckDBPyConnection, poziom: str, dobre: int, wszystkie: int,
                            szczegoly: str, czas: datetime | None = None) -> None:
    con.execute("INSERT INTO poziom_testy VALUES (?, ?, ?, ?, ?)",
                [czas or datetime.now(), poziom, dobre, wszystkie, szczegoly])


def testy_poziomujace(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Wszystkie testy poziomujące od najstarszego (kolejność do wykresu)."""
    return con.execute("SELECT * FROM poziom_testy ORDER BY czas").df()


def zapisz_rozmowe(con: duckdb.DuckDBPyConnection, termin: date | None, firma: str, czas: datetime | None = None) -> None:
    con.execute("INSERT INTO rozmowy VALUES (?, ?, ?)", [czas or datetime.now(), termin, firma])


def umowiona_rozmowa(con: duckdb.DuckDBPyConnection) -> tuple[date, date, str] | None:
    """(początek przygotowań, termin, firma) z ostatniego wpisu albo None."""
    w = con.execute("SELECT CAST(czas AS DATE), termin, firma FROM rozmowy ORDER BY czas DESC LIMIT 1").fetchone()
    return w if w and w[1] else None
