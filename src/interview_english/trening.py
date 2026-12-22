"""Trening: krótkie zestawy po 8 zadań, które uczą decyzji (jaki czas, które słowo) i wyłapują typowe błędy Polaków."""

import random
import re

import duckdb
import pandas as pd

from interview_english.materialy import do_poziomu, wczytaj

PREFIKS = "trening:"  # klucz w odpowiedziach: trening:poprawne zdanie
ILE = 8
XP_ZA_DOBRE, XP_ZA_ZESTAW = 2, 5
# nazwa na ekranie → (rodzaj, do czego służy)
KOLEJNOSC = {
    "Jaki czas?": ("czas", "Wybierz czas i zobacz, które słowo w zdaniu o tym decyduje."),
    "Znajdź błąd": ("bledy", "W każdym zdaniu jest jeden typowy błąd Polaków. Popraw zdanie."),
    "Ułóż zdanie": ("uklad", "Klikaj słowa we właściwej kolejności."),
    "Make czy do?": ("kolokacja", "Słowa, które chodzą parami: make a decision, depend on."),
    "Fałszywi przyjaciele": ("falszywy", "Słowa podobne do polskich, które znaczą co innego."),
}


def pelne(zdanie: str, odpowiedz: str) -> str:
    return zdanie.replace("____", odpowiedz)


def opcje(zadanie: dict, los: random.Random) -> list[str]:
    o = zadanie["opcje"].split(";")
    return los.sample(o, len(o))


def _slowa(zdanie: str) -> list[str]:
    return re.sub(r"[.,!?;:]+(?=\s|$)", "", zdanie).split()


def kafelki(zdanie: str, los: random.Random) -> list[str]:
    """Słowa zdania w losowej kolejności. Pierwsze małą literą, żeby wielka litera nie zdradzała początku."""
    s = _slowa(zdanie)
    if not (s[0] in ("I", "SQL") or s[0].startswith("I'")):
        s[0] = s[0].lower()
    wymieszane = list(s)
    while wymieszane == s and len(set(s)) > 1:
        los.shuffle(wymieszane)
    return wymieszane


def czy_ulozone(ulozone: list[str], zdanie: str) -> bool:
    return [s.lower() for s in ulozone] == [s.lower() for s in _slowa(zdanie)]


def kolejnosc(con: duckdb.DuckDBPyConnection, klucze: list[str], los: random.Random) -> list[str]:
    """Najpierw to, co ostatnio było źle, potem nowe (losowo), na końcu już zrobione dobrze."""
    ostatnio = dict(con.execute("""
        SELECT slowo, arg_max(dobra, czas) FROM odpowiedzi WHERE slowo LIKE 'trening:%' GROUP BY slowo""").fetchall())
    ranga = {False: 0, None: 1, True: 2}
    return sorted(los.sample(klucze, len(klucze)), key=lambda k: ranga[ostatnio.get(PREFIKS + k)])


def zestaw(con: duckdb.DuckDBPyConnection, tryb: str, poziom: str, zdania: pd.DataFrame, los: random.Random) -> list[dict]:
    """Zadania jako słowniki: rodzaj, tresc, dobrze (wzór), klucz, pl, czemu, opcje."""
    rodzaj = KOLEJNOSC[tryb][0]
    if rodzaj == "bledy":
        zadania = [{"tresc": w.zle, "dobrze": w.dobrze, "klucz": w.dobrze.split("/")[0], "pl": w.zdanie_pl, "czemu": w.wyjasnienie}
                   for w in do_poziomu(wczytaj("bledy"), poziom).itertuples()]
    elif rodzaj == "uklad":
        zadania = [{"tresc": w.pl, "dobrze": w.en, "klucz": w.en, "pl": w.pl, "czemu": ""}
                   for w in zdania.itertuples() if 4 <= len(_slowa(w.en)) <= 10]
    else:
        df = wczytaj("trening")
        zadania = [{"tresc": w.zdanie, "dobrze": w.odpowiedz, "klucz": pelne(w.zdanie, w.odpowiedz), "pl": w.zdanie_pl,
                    "czemu": w.wyjasnienie, "opcje": w.opcje}
                   for w in do_poziomu(df[df["rodzaj"] == rodzaj], poziom).itertuples()]
    wg_klucza = {z["klucz"]: z | {"rodzaj": rodzaj} for z in zadania}
    return [wg_klucza[k] for k in kolejnosc(con, list(wg_klucza), los)[:ILE]]


def znajdz(klucz: str, zdania: pd.DataFrame) -> tuple[str, str]:
    """(tłumaczenie, wyjaśnienie) poprawnego zdania, do listy moich błędów."""
    for w in wczytaj("bledy").itertuples():
        if w.dobrze.split("/")[0] == klucz:
            return w.zdanie_pl, w.wyjasnienie
    for w in wczytaj("trening").itertuples():
        if pelne(w.zdanie, w.odpowiedz) == klucz:
            return w.zdanie_pl, w.wyjasnienie
    pl = zdania.loc[zdania["en"] == klucz, "pl"]
    return (pl.iloc[0], "") if len(pl) else ("", "")
