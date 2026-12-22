"""Trening: krótkie zestawy po 8 zadań, które uczą decyzji (jaki czas, które słowo) i wyłapują typowe błędy Polaków."""

import random
import re

import duckdb
import pandas as pd

from interview_english.dialogi import wczytaj_dialogi
from interview_english.materialy import do_poziomu, wczytaj

PREFIKS = "trening:"  # klucz w odpowiedziach: trening:poprawne zdanie
ILE, ILE_BLEDOW = 8, 10
MOJE_BLEDY = "Moje błędy"  # zestaw ułożony z błędów ze wszystkich działów
XP_ZA_DOBRE, XP_ZA_ZESTAW = 2, 5
# nazwa na ekranie → (rodzaj, do czego służy)
KOLEJNOSC = {
    "Jaki czas?": ("czas", "Wybierz czas i zobacz, które słowo w zdaniu o tym decyduje."),
    "Znajdź błąd": ("bledy", "W każdym zdaniu jest jeden typowy błąd Polaków. Popraw zdanie."),
    "Ułóż zdanie": ("uklad", "Klikaj słowa we właściwej kolejności."),
    "Make czy do?": ("kolokacja", "Słowa, które chodzą parami: make a decision, depend on."),
    "Liczby i wykresy": ("dane", "Liczby, procenty i trendy: rise by, account for, year on year."),
    "Uprzejmy mail": ("mail", "Zwroty do maili: początek, prośba, przeprosiny, zakończenie."),
    "Fałszywi przyjaciele": ("falszywy", "Słowa podobne do polskich, które znaczą co innego."),
}


def pelne(zdanie: str, odpowiedz: str) -> str:
    return zdanie.replace("____", odpowiedz)


def opcje(zadanie: dict, los: random.Random) -> list[str]:
    o = zadanie["opcje"].split(";;" if ";;" in zadanie["opcje"] else ";")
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


def _wpis(tresc: str, dobrze: str, pokaz: str, pl: str, czemu: str, jak: str, zapis: str, napis: str) -> dict:
    return {"rodzaj": "wpis", "tresc": tresc, "dobrze": dobrze, "klucz": pokaz, "pl": pl, "czemu": czemu, "jak": jak,
            "zapis": zapis, "napis": napis}


def _z_luki(w, jak_pokazac: str, czemu: str, zapis: str, napis: str) -> dict:
    return _wpis(w.zdanie, w.odpowiedz, pelne(w.zdanie, w.odpowiedz.split("/")[0].strip()), w.zdanie_pl, czemu, "forma", zapis,
                 f"{napis}: {jak_pokazac}")


def _wiersz(df: pd.DataFrame, kolumna: str, wartosc: str):
    return next(df[df[kolumna] == wartosc].itertuples(), None)


def zadanie_z_bledu(klucz: str, m: dict[str, pd.DataFrame], los: random.Random) -> dict | None:
    """Zadanie, które sprawdza dokładnie to, co było źle. None, gdy z klucza nie da się ułożyć zadania (np. cała rozmowa).

    zapis = klucz z tabeli odpowiedzi, więc dobra odpowiedź zdejmuje błąd z listy „do poprawy”."""
    rodzaj, _, reszta = klucz.partition(":") if ":" in klucz else ("", "", klucz)
    if rodzaj == "":
        if (w := _wiersz(m["slowka"], "slowo", reszta)) is not None:
            return _wpis(w.tlumaczenie, w.slowo, w.slowo, w.tlumaczenie, w.przyklad or "", "slowko", klucz, "Napisz po angielsku")
    elif rodzaj == "phrasal":
        if (w := _wiersz(m["phrasal"], "czasownik", reszta)) is not None:
            return _z_luki(w, w.znaczenie, f"{w.wzor}: {w.znaczenie}", klucz, "Phrasal verb")
    elif rodzaj == "slowotw":
        if (w := _wiersz(m["rodziny"], "haslo", reszta)) is not None:
            return _z_luki(w, reszta, f"{reszta} → {w.odpowiedz}", klucz, "Utwórz słowo")
    elif rodzaj == "gramatyka":
        z_tematu = m["gramatyka"][m["gramatyka"]["temat"] == reszta]
        if len(z_tematu):
            w = next(z_tematu.iloc[[los.randrange(len(z_tematu))]].itertuples())
            return _z_luki(w, w.podpowiedz, f"Temat: {reszta}.", klucz, reszta)
    elif rodzaj in ("zdania", "pisanie", "dyktando", "wymowa"):
        w = _wiersz(m["zdania"], "en", reszta)
        if w is not None and 4 <= len(_slowa(w.en)) <= 12:
            return {"rodzaj": "uklad", "tresc": w.pl, "dobrze": w.en, "klucz": w.en, "pl": w.pl, "czemu": "", "zapis": klucz}
    elif rodzaj == "dialog":
        for d in wczytaj_dialogi():
            for k in d["kwestie"]:
                if f'{k["en"]} → {k["dobra"]}' == reszta:
                    return {"rodzaj": "dialog", "tresc": k["en"], "dobrze": k["dobra"], "klucz": k["dobra"], "pl": k["dobra_pl"],
                            "czemu": "", "opcje": ";;".join([k["dobra"], *(z["en"] for z in k["zle"])]), "zapis": klucz,
                            "napis": f'{d["rozmowca"]} mówi. Co odpowiesz?', "czemu_zle": {z["en"]: z["czemu"] for z in k["zle"]}}
    elif rodzaj == "trening":
        for w in wczytaj("bledy").itertuples():
            if w.dobrze.split("/")[0] == reszta:
                return {"rodzaj": "bledy", "tresc": w.zle, "dobrze": w.dobrze, "klucz": reszta, "pl": w.zdanie_pl,
                        "czemu": w.wyjasnienie, "zapis": klucz}
        for w in wczytaj("trening").itertuples():
            if pelne(w.zdanie, w.odpowiedz) == reszta:
                return {"rodzaj": w.rodzaj, "tresc": w.zdanie, "dobrze": w.odpowiedz, "klucz": reszta, "pl": w.zdanie_pl,
                        "czemu": w.wyjasnienie, "opcje": w.opcje, "zapis": klucz}
        z = zadanie_z_bledu(f"zdania:{reszta}", m, los)
        return z and z | {"zapis": klucz}
    return None


def z_bledow(klucze: list[str], m: dict[str, pd.DataFrame], los: random.Random, ile: int = ILE_BLEDOW) -> list[dict]:
    """Do 10 zadań z listy błędów, w kolejności listy (najczęstsze i najnowsze na początku)."""
    zadania = []
    for k in klucze:
        if len(zadania) == ile:
            break
        if (z := zadanie_z_bledu(k, m, los)) is not None:
            zadania.append(z)
    return zadania
