"""Egzamin poziomu: 20 zadań ze wszystkiego, co jest na danym poziomie (słówka, gramatyka, słowa w zdaniu)."""

import random
from dataclasses import dataclass

import pandas as pd

from interview_english.quiz import losuj_pytania

ZALICZENIE = 0.8


@dataclass(frozen=True)
class Zadanie:
    typ: str  # slowko / gramatyka / luka
    tresc: str
    odpowiedz: str
    podpowiedz: str = ""
    literowki: bool = True  # w gramatyce forma musi być dokładna


def uloz_egzamin(slowka: pd.DataFrame, gramatyka: pd.DataFrame, los: random.Random) -> list[Zadanie]:
    zadania = [Zadanie("slowko", p.tresc, p.odpowiedz) for p in losuj_pytania(slowka, "pl_en", 10, los)]
    for w in gramatyka.sample(6, random_state=los.randrange(2**32)).itertuples():
        zadania.append(Zadanie("gramatyka", w.zdanie, w.odpowiedz, f"{w.temat}: {w.podpowiedz}", literowki=False))
    zadania += [Zadanie("luka", p.tresc, p.odpowiedz, p.podpowiedz) for p in losuj_pytania(slowka, "luki", 4, los)]
    los.shuffle(zadania)
    return zadania
