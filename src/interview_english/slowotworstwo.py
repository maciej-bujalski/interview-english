"""Słowotwórstwo jak w B2 First (Use of English, Part 3): słowo-klucz wielkimi literami, zdanie z luką,
trzeba utworzyć właściwą formę (rzeczownik, przymiotnik, przysłówek, czasownik albo przeciwieństwo).

Dane: dane/rodziny.csv (rodziny słów z jednym zdaniem na rodzinę) i dane/afiksy.csv (przedrostki i przyrostki z zasadami).
"""

import random
from datetime import date

import pandas as pd

from interview_english.fiszki import Karta, do_powtorki
from interview_english.quiz import sprawdz as _sprawdz

CZESCI = ("czasownik", "rzeczownik", "przymiotnik", "przyslowek", "przeciwienstwo")
NAZWY = {"czasownik": "czasownik", "rzeczownik": "rzeczownik", "przymiotnik": "przymiotnik",
         "przyslowek": "przysłówek", "przeciwienstwo": "przeciwieństwo"}
PREFIKS = "slowotw:"  # klucz karty SM-2 w bazie, np. slowotw:DECIDE

PORADY = {
    "rzeczownik": "Potrzebny rzeczownik: zwykle po a/an/the, my, your, our, po przymiotniku albo przed of. "
                  "Sprawdź też, czy nie chodzi o osobę (-er, -or, -ist, -ee, -ant).",
    "przymiotnik": "Potrzebny przymiotnik: przed rzeczownikiem albo po be, become, seem, feel, look. "
                   "Uczucie osoby to -ed (bored), cecha rzeczy to -ing (boring).",
    "przyslowek": "Potrzebny przysłówek: mówi, jak coś się dzieje (work efficiently), wzmacnia przymiotnik "
                  "(highly skilled) albo komentuje całe zdanie na początku (Fortunately, ...).",
    "czasownik": "Potrzebny czasownik: po to, can, must, will, never albo po podmiocie. "
                 "Typowe końcówki: -ise, -ify, -en; przedrostki under-, over-, re- zmieniają znaczenie.",
    "przeciwienstwo": "Sens zdania jest negatywny, więc potrzebny przedrostek przeczący (un-, in-, im-, il-, ir-, dis-), "
                      "często razem z przyrostkiem. W B2 First to najczęstsza pułapka.",
}


def formy(wiersz: dict) -> dict[str, list[str]]:
    """Formy rodziny według części mowy; kilka wariantów w jednej komórce rozdziela ukośnik."""
    wynik = {}
    for c in CZESCI:
        komorka = wiersz.get(c)
        wynik[c] = [s.strip() for s in str(komorka).split("/") if s.strip()] if isinstance(komorka, str) else []
    return wynik


def sprawdz(odpowiedz: str, wzor: str) -> bool:
    """Bez tolerancji literówek (pisownia jest częścią zadania), wielkość liter bez znaczenia."""
    return _sprawdz(odpowiedz, wzor, literowki=False)


def zasada(odpowiedz: str, czesc: str, afiksy: pd.DataFrame) -> dict | None:
    """Afisk, który tworzy tę odpowiedź: dla przeciwieństw najpierw przedrostek, dla reszty najpierw przyrostek.

    Wybieramy najdłuższe dopasowanie, żeby -ity wygrało z -y, a -ly z -y."""
    slowo = odpowiedz.split("/")[0].strip().lower()

    def najdluzszy(typ: str) -> dict | None:
        kandydaci = []
        for w in afiksy[afiksy["typ"] == typ].to_dict("records"):
            rdzen = w["afiks"].strip("-")
            pasuje = slowo.startswith(rdzen) if typ == "przedrostek" else slowo.endswith(rdzen)
            if pasuje and len(slowo) > len(rdzen) + 2:
                kandydaci.append((len(rdzen), w))
        return max(kandydaci, key=lambda k: k[0])[1] if kandydaci else None

    kolejnosc = ("przedrostek", "przyrostek") if czesc == "przeciwienstwo" else ("przyrostek", "przedrostek")
    for typ in kolejnosc:
        if (w := najdluzszy(typ)) is not None:
            return w
    return None


def zestaw(df: pd.DataFrame, ile: int, los: random.Random) -> list[dict]:
    """Zestaw jak w egzaminie (Part 3 ma 8 luk), każde słowo-klucz raz."""
    return df.sample(min(ile, len(df)), random_state=los.randrange(2**32)).to_dict("records")


def _stan(df: pd.DataFrame, karty: dict[str, Karta]) -> list[Karta]:
    return [karty.get(PREFIKS + h, Karta(h)) for h in df["haslo"]]


def kolejka(df: pd.DataFrame, karty: dict[str, Karta], dzis: date, nowych: int) -> list[str]:
    """Hasła na dziś: zaległe powtórki SM-2 (najstarsze pierwsze), potem nowe do limitu, w kolejności z pliku."""
    stan = dict(zip(df["haslo"], _stan(df, karty)))
    do_nauki = {id(k) for k in do_powtorki(list(stan.values()), dzis)}
    zalegle = sorted((h for h, k in stan.items() if id(k) in do_nauki and k.termin is not None),
                     key=lambda h: stan[h].termin)
    nowe = [h for h, k in stan.items() if id(k) in do_nauki and k.termin is None][:max(0, nowych)]
    return zalegle + nowe


def opanowane(df: pd.DataFrame, karty: dict[str, Karta], od_dni: int = 21) -> int:
    return sum(k.interwal >= od_dni for k in _stan(df, karty))
