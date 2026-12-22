"""Statystyki nauki liczone w SQL na tabeli odpowiedzi: seria dni, aktywność dzienna, słabe słowa."""

import json
from datetime import date, datetime, timedelta

import duckdb

from interview_english.fiszki import NAUCZONE_DNI
import pandas as pd


def _dni_z_nauka(con: duckdb.DuckDBPyConnection) -> set[date]:
    return {w[0] for w in con.execute("SELECT DISTINCT CAST(czas AS DATE) FROM odpowiedzi").fetchall()}


def seria(con: duckdb.DuckDBPyConnection, dzis: date) -> int:
    """Ile dni z rzędu była nauka. Jeśli dziś jeszcze nie, seria liczy się do wczoraj (jeszcze nie przepadła)."""
    dni = _dni_z_nauka(con)
    dzien = dzis if dzis in dni else dzis - timedelta(days=1)
    licznik = 0
    while dzien in dni:
        licznik += 1
        dzien -= timedelta(days=1)
    return licznik


def nowe_dzisiaj(con: duckdb.DuckDBPyConnection, tryb: str, dzis: date) -> int:
    """Ile kart w danym trybie było dziś ćwiczonych pierwszy raz (do dziennego limitu nowych)."""
    return con.execute("""
        SELECT COUNT(*) FROM (
            SELECT slowo FROM odpowiedzi WHERE tryb = ? GROUP BY slowo HAVING CAST(MIN(czas) AS DATE) = ?
        )""", [tryb, dzis]).fetchone()[0]


def slabe(con: duckdb.DuckDBPyConnection, ile: int = 15) -> pd.DataFrame:
    """Słowa z największą liczbą błędów (bez zdań, gramatyki i rozmowy)."""
    return con.execute("""
        SELECT slowo, COUNT(*) FILTER (WHERE NOT dobra) AS bledy, COUNT(*) AS proby
        FROM odpowiedzi
        WHERE slowo NOT LIKE '%:%'
        GROUP BY slowo HAVING bledy > 0
        ORDER BY bledy DESC, bledy / proby DESC, slowo
        LIMIT ?""", [ile]).df()


def dzienne(con: duckdb.DuckDBPyConnection, dzis: date, dni: int = 30) -> pd.DataFrame:
    """Odpowiedzi i dobre odpowiedzi dla każdego z ostatnich `dni` dni (także dni bez nauki = 0)."""
    od = dzis - timedelta(days=dni - 1)
    return con.execute("""
        SELECT CAST(d.dzien AS DATE) AS dzien,
               COUNT(o.czas) AS odpowiedzi, COUNT(o.czas) FILTER (WHERE o.dobra) AS dobre
        FROM generate_series(CAST(? AS DATE), CAST(? AS DATE), INTERVAL 1 DAY) AS d(dzien)
        LEFT JOIN odpowiedzi o ON CAST(o.czas AS DATE) = CAST(d.dzien AS DATE)
        GROUP BY ALL ORDER BY dzien""", [od, dzis]).df()


def podsumowanie(con: duckdb.DuckDBPyConnection, dzis: date) -> dict:
    d = dzienne(con, dzis, 7)
    return {
        "seria": seria(con, dzis),
        "dzis": int(d["odpowiedzi"].iloc[-1]),
        "skutecznosc_7d": d["dobre"].sum() / d["odpowiedzi"].sum() if d["odpowiedzi"].sum() else None,
    }


def wyniki_gramatyki(con: duckdb.DuckDBPyConnection) -> dict[str, tuple[int, int]]:
    """Temat gramatyki → (dobre, wszystkie) ze wszystkich ćwiczeń."""
    wiersze = con.execute("""
        SELECT replace(slowo, 'gramatyka:', ''), COUNT(*) FILTER (WHERE dobra), COUNT(*)
        FROM odpowiedzi WHERE tryb = 'gramatyka' GROUP BY 1""").fetchall()
    return {t: (d, w) for t, d, w in wiersze}


def moje_bledy(con: duckdb.DuckDBPyConnection, dzis: date, dni: int = 30) -> pd.DataFrame:
    """Wszystko, w czym pomyliłem się w ostatnich `dni` dniach (słówka, phrasal, słowotwórstwo, gramatyka...).

    poprawione = ostatnia odpowiedź już dobra; niepoprawione idą na górę, potem najwięcej błędów i najnowsze."""
    return con.execute("""
        SELECT slowo, COUNT(*) FILTER (WHERE NOT dobra AND tryb <> 'oznaczenie') AS bledy,
               arg_max(dobra, czas) AS poprawione, max(czas) AS ostatnio
        FROM odpowiedzi
        WHERE czas >= CAST(? AS DATE) - CAST(? AS INTEGER)
        GROUP BY slowo
        HAVING bledy > 0 AND NOT (arg_max(tryb, czas) = 'oznaczenie' AND arg_max(dobra, czas))
        ORDER BY poprawione, bledy DESC, ostatnio DESC""", [dzis, dni]).df()


def nowe_dzisiaj_z(con: duckdb.DuckDBPyConnection, klucze: list[str], dzis: date, tryb: str | None = None) -> int:
    """Ile kart z tej talii (np. jednego rozdziału) ćwiczyłem dziś pierwszy raz: każda talia ma własny limit.

    tryb zawęża do odpowiedzi z jednej zakładki (Słówka i Kurs mają te same słowa, ale osobne limity)."""
    if not klucze:
        return 0
    return con.execute("""
        SELECT COUNT(*) FROM (
            SELECT slowo FROM odpowiedzi WHERE list_contains(?, slowo) AND (? IS NULL OR tryb = ?)
            GROUP BY slowo HAVING CAST(MIN(czas) AS DATE) = ?
        )""", [list(klucze), tryb, tryb, dzis]).fetchone()[0]


def stan_kluczy(con: duckdb.DuckDBPyConnection, klucze: list[str]) -> pd.DataFrame:
    """Przerobione karty talii: ile razy dobrze i źle, czy ostatnia odpowiedź dobra. Do poprawy na górze."""
    if not klucze:
        return pd.DataFrame(columns=["slowo", "dobre", "bledy", "ostatnia_dobra", "ostatnio"])
    return con.execute("""
        SELECT slowo, COUNT(*) FILTER (WHERE dobra AND tryb <> 'oznaczenie') AS dobre,
               COUNT(*) FILTER (WHERE NOT dobra AND tryb <> 'oznaczenie') AS bledy,
               arg_max(dobra, czas) AS ostatnia_dobra, max(czas) AS ostatnio
        FROM odpowiedzi WHERE list_contains(?, slowo)
        GROUP BY slowo ORDER BY ostatnia_dobra, ostatnio DESC""", [list(klucze)]).df()


def oznacz(con: duckdb.DuckDBPyConnection, klucze: list[str], pamietam: bool, czas: datetime | None = None) -> None:
    """Ręczne oznaczenie: „już pamiętam” (znika z błędów, trafia do nauczonych) albo „nie pamiętam” (wraca do poprawy).

    Zapisujemy to jako odpowiedź w trybie „oznaczenie”: liczy się jako ostatni stan, ale nie do licznika błędów i dobrych."""
    czas = czas or datetime.now()
    for k in klucze:
        con.execute("INSERT INTO odpowiedzi VALUES (?, ?, 'oznaczenie', ?, NULL)", [czas, k, pamietam])
        # karta też zmienia stan, żeby liczniki „opanowane” i powtórki zgadzały się z ptaszkiem
        dni = NAUCZONE_DNI if pamietam else 0
        con.execute("""INSERT OR REPLACE INTO karty VALUES (?, ?, ?, coalesce((SELECT latwosc FROM karty WHERE slowo = ?), 2.5), ?)""",
                    [k, 1 if pamietam else 0, dni if pamietam else 1, k, czas.date() + timedelta(days=dni)])


def zapisz_przebieg(con: duckdb.DuckDBPyConnection, rodzaj: str, nazwa: str, zadania: list[dict],
                    czas: datetime | None = None) -> None:
    """Zrobiona lekcja albo test ze wszystkimi odpowiedziami, żeby można było do niej wrócić."""
    con.execute("INSERT INTO przebiegi VALUES (?, ?, ?, ?, ?, ?)",
                [czas or datetime.now(), rodzaj, nazwa, sum(bool(z["dobra"]) for z in zadania), len(zadania),
                 json.dumps(zadania, ensure_ascii=False)])


def przebiegi(con: duckdb.DuckDBPyConnection, ile: int = 50) -> list[dict]:
    """Ostatnie zrobione lekcje i testy, najnowsze pierwsze."""
    wiersze = con.execute("SELECT czas, rodzaj, nazwa, dobre, wszystkie, zadania FROM przebiegi "
                          "ORDER BY czas DESC LIMIT ?", [ile]).fetchall()
    return [{"czas": c, "rodzaj": r, "nazwa": n, "dobre": d, "wszystkie": w, "zadania": json.loads(z)}
            for c, r, n, d, w, z in wiersze]


# co zapisuje każda sekcja, gdy coś w niej skończę: źródło XP, rodzaj wyniku albo tryb odpowiedzi
_SLADY = {"lekcja": "Dziś", "podrecznik": "Podręcznik", "mowienie": "Mówienie", "pisanie": "Pisanie",
          "b2first": "B2 First", "trening": "Trening", "poprawa": "Moje błędy", "dialog": "Dialogi", "sluchanie": "Słuchanie i wymowa",
          "poziomujacy": "Test poziomujący", "czytanie": "Czytanie", "rozmowa": "Rozmowa"}


def zrobione_dzis(con: duckdb.DuckDBPyConnection, dzis: date) -> set[str]:
    """Sekcje, w których dziś coś ukończyłem (ptaszki w planie dnia)."""
    wiersze = con.execute("""
        SELECT zrodlo FROM xp WHERE CAST(czas AS DATE) = ?
        UNION SELECT rodzaj FROM wyniki WHERE CAST(czas AS DATE) = ? AND rodzaj IN ('czytanie', 'sluchanie')
        UNION SELECT tryb FROM odpowiedzi WHERE CAST(czas AS DATE) = ? AND tryb = 'rozmowa'""", [dzis] * 3).fetchall()
    return {_SLADY[w[0]] for w in wiersze if w[0] in _SLADY}


_DZIALY = {"fiszki": "Słówka", "slowka": "Słówka", "kurs_slowka": "Słówka", "en_pl": "Słówka", "pl_en": "Słówka", "sprawdzian": "Słówka", "luki": "Słówka",
           "test_rozdzialu": "Słówka", "gramatyka": "Gramatyka", "zdania": "Zdania", "lekcja_zdania": "Zdania",
           "slowotworstwo": "Słowotwórstwo", "phrasal": "Phrasal verbs", "phrasal_zamiana": "Phrasal verbs",
           "pisownia": "Pisownia", "pisownia_reg": "Pisownia", "pisanie": "Pisownia", "podrecznik": "Podręcznik", "trening": "Trening",
           "dialog": "Dialogi", "dyktando": "Słuchanie i wymowa", "wymowa": "Słuchanie i wymowa"}
MIN_PROB = 5  # przy mniejszej liczbie odpowiedzi procent nic nie mówi


def tydzien(con: duckdb.DuckDBPyConnection, dzis: date) -> dict:
    """Ostatnie 7 dni na tle poprzednich 7: ile odpowiedzi, skuteczność działów (teraz, poprzednio) i najsłabszy dział."""
    od, wczesniej = dzis - timedelta(days=6), dzis - timedelta(days=13)
    wiersze = con.execute("""
        SELECT tryb, CAST(czas AS DATE) >= ? AS teraz, COUNT(*) FILTER (WHERE dobra), COUNT(*)
        FROM odpowiedzi WHERE CAST(czas AS DATE) BETWEEN ? AND ? AND tryb <> 'oznaczenie'
        GROUP BY ALL""", [od, wczesniej, dzis]).fetchall()
    suma = {True: 0, False: 0}
    licz: dict[tuple[str, bool], list[int]] = {}
    for tryb, teraz, dobre, ile in wiersze:
        suma[teraz] += ile
        if tryb in _DZIALY:
            x = licz.setdefault((_DZIALY[tryb], teraz), [0, 0])
            x[0], x[1] = x[0] + dobre, x[1] + ile

    def odsetek(dzial: str, teraz: bool) -> float | None:
        dobre, ile = licz.get((dzial, teraz), (0, 0))
        return dobre / ile if ile >= MIN_PROB else None

    dzialy = {d: (odsetek(d, True), odsetek(d, False)) for d in dict.fromkeys(_DZIALY.values()) if odsetek(d, True) is not None}
    return {"odpowiedzi": suma[True], "poprzednio": suma[False], "dzialy": dzialy,
            "najslabszy": min(dzialy, key=lambda d: dzialy[d][0]) if dzialy else None}


def do_sprawdzenia(con: duckdb.DuckDBPyConnection, slowa: list[str], dzis: date, ile: int = 5, przerwa: int = 5) -> list[str]:
    """Nauczone słówka (ostatnia odpowiedź dobra), których najdawniej nie widziałem: czy naprawdę zostały w głowie."""
    wiersze = con.execute("""
        SELECT slowo FROM odpowiedzi GROUP BY slowo
        HAVING arg_max(dobra, czas) AND CAST(max(czas) AS DATE) <= ?
        ORDER BY max(czas), slowo""", [dzis - timedelta(days=przerwa)]).fetchall()
    znane = set(slowa)
    return [w[0] for w in wiersze if w[0] in znane][:ile]


def ostatni_sprawdzian(con: duckdb.DuckDBPyConnection) -> date | None:
    return con.execute("SELECT CAST(max(czas) AS DATE) FROM odpowiedzi WHERE tryb = 'sprawdzian'").fetchone()[0]


def slowka_dnia(con: duckdb.DuckDBPyConnection, dzien: date, slowa: list[str]) -> list[tuple[str, bool]]:
    """Słówka przerobione danego dnia: (słowo, czy ani razu źle), najpierw te z błędem."""
    wiersze = con.execute("""
        SELECT slowo, bool_and(dobra) AS bez_bledu FROM odpowiedzi
        WHERE CAST(czas AS DATE) = ? AND tryb <> 'oznaczenie' GROUP BY slowo ORDER BY bez_bledu, slowo""", [dzien]).fetchall()
    znane = set(slowa)
    return [(s, bool(b)) for s, b in wiersze if s in znane]
