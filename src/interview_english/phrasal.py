"""Phrasal verbs: czasownik + partykuła (give up, call off), pogrupowane po partykule i temacie.

Dane: dane/phrasal.csv. Kolumna wzor pokazuje, gdzie stoi dopełnienie (sb = ktoś, sth = coś), np. turn sth off.
Z niej wynika, czy czasownik jest rozdzielny. Kolumna zwykly to zwykły czasownik o tym samym znaczeniu
(call off = cancel): w mowie częściej słychać phrasal verb, w piśmie formalnym zwykły czasownik.
"""

import random
from datetime import date

import pandas as pd

from interview_english.fiszki import Karta, kolejka_hasel, opanowane_hasla
from interview_english.quiz import sprawdz as _sprawdz

PREFIKS = "phrasal:"  # klucz karty SM-2 w bazie, np. phrasal:give up
TEMATY = ("praca", "codzienne", "emocje")
GRUPY = ("up", "out", "off", "on", "down", "over", "back", "through", "inne")
DOPELNIENIE = ("sb", "sth", "sb/sth")

ZNACZENIE_GRUP = {
    "up": "do końca, całkiem (use up, fill up) albo w górę, pojawienie się (come up, show up)",
    "out": "na zewnątrz, do końca, odkrycie (find out, run out, work out)",
    "off": "odejście, przerwanie, wyłączenie (set off, call off, turn off)",
    "on": "ciągłość, dalej (carry on, go on), włączenie (turn on)",
    "down": "w dół, zmniejszenie, odmowa (cut down, turn down, calm down)",
    "over": "przejęcie, od nowa, dokładnie (take over, think over, get over)",
    "back": "z powrotem, wstecz (call back, give back, cut back)",
    "through": "od początku do końca (go through, get through)",
    "inne": "partykuły rzadsze w tym zestawie: in, into, after, for, with, away, across, along, around, forward",
}

RODZAJE = {
    "rozdzielny": "Dopełnienie może stać w środku albo na końcu (turn the light off / turn off the light). "
                  "Zaimek (it, them, him) zawsze w środku: turn it off, nigdy turn off it.",
    "nierozdzielny": "Dopełnienie zawsze na końcu, po całym czasowniku: look after him, deal with it.",
    "bez dopełnienia": "Nie ma dopełnienia, nic nie wstawiasz: my car broke down, she showed up late.",
}


def grupa(czasownik: str) -> str:
    """Pierwsza partykuła po czasowniku, jeśli to jedna z ośmiu głównych; inaczej „inne”."""
    partykula = czasownik.split()[1]
    return partykula if partykula in GRUPY else "inne"


def rodzaj(wzor: str) -> str:
    """Rozdzielny, gdy sb/sth stoi w środku wzoru; nierozdzielny, gdy na końcu; bez dopełnienia, gdy go nie ma."""
    slowa = wzor.split()
    miejsca = [i for i, s in enumerate(slowa) if s in DOPELNIENIE]
    if not miejsca:
        return "bez dopełnienia"
    return "nierozdzielny" if miejsca[0] == len(slowa) - 1 else "rozdzielny"


def sprawdz(odpowiedz: str, wzor: str) -> bool:
    """Bez tolerancji literówek: „call off” i „called off” różnią się dwiema literami, a to błąd czasu."""
    return _sprawdz(odpowiedz, wzor, literowki=False)


def opcje_znaczen(df: pd.DataFrame, czasownik: str, ile: int, los: random.Random) -> list[str]:
    """Poprawne znaczenie i błędne z innych phrasal verbs (najpierw z tą samą partykułą, bo łatwo je pomylić)."""
    dobre = df.loc[df["czasownik"] == czasownik, "znaczenie"].iloc[0]
    inne = df[df["znaczenie"] != dobre]
    ta_sama = list(dict.fromkeys(inne.loc[inne["czasownik"].map(grupa) == grupa(czasownik), "znaczenie"]))
    reszta = [z for z in dict.fromkeys(inne["znaczenie"]) if z not in ta_sama]
    los.shuffle(ta_sama)
    los.shuffle(reszta)
    opcje = [dobre] + (ta_sama + reszta)[: ile - 1]
    los.shuffle(opcje)
    return opcje


def zestaw(df: pd.DataFrame, ile: int, los: random.Random) -> list[dict]:
    return df.sample(min(ile, len(df)), random_state=los.randrange(2**32)).to_dict("records")


def kolejka(df: pd.DataFrame, karty: dict[str, Karta], dzis: date, nowych: int) -> list[str]:
    """Phrasal verbs na dziś: zaległe powtórki SM-2, potem nowe do limitu, w kolejności z pliku."""
    return kolejka_hasel(list(df["czasownik"]), karty, PREFIKS, dzis, nowych)


def opanowane(df: pd.DataFrame, karty: dict[str, Karta], od_dni: int = 21) -> int:
    return opanowane_hasla(list(df["czasownik"]), karty, PREFIKS, od_dni)


def odpowiedz_zamiany(df: pd.DataFrame, zwykly: str) -> str:
    """Wszystkie phrasal verbs o tym samym zwykłym czasowniku są dobre (return → give back, come back, go back)."""
    return "/".join(df.loc[df["zwykly"] == zwykly, "czasownik"])
