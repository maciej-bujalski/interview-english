"""Materiały do nauki: słówka, gramatyka, zdania. Każdy plik ma kolumnę poziom (A2 / B1 / B2)."""

import random
from functools import lru_cache
from pathlib import Path

import pandas as pd

DANE = Path(__file__).resolve().parents[2] / "dane"
POZIOMY = ("A2", "B1", "B2")
TEMATY = (
    # kolejność nauki: od podstaw do B2
    "Present Simple",
    "Present Continuous",
    "Past Simple",
    "Question forms",
    "Articles",
    "Prepositions",
    "Comparatives",
    "Future",
    "Present Perfect",
    "Past Continuous",
    "Modal verbs",
    "Gerund and infinitive",
    "Conditionals",
    "Passive",
    "Reported speech",
    "Słowotwórstwo",
)


@lru_cache(maxsize=None)
def _plik(sciezka: Path, zmiana: float) -> pd.DataFrame:
    return pd.read_csv(sciezka, encoding="utf-8", keep_default_na=False, na_values=[""])


def wczytaj(nazwa: str) -> pd.DataFrame:
    """Plik z dane/ czytany z dysku tylko raz na cały serwer; każdy dostaje własną kopię (bezpieczne zmiany).

    Data zmiany pliku jest częścią klucza pamięci: po wdrożeniu (git pull w tym samym procesie) nowe dane się wczytają."""
    sciezka = DANE / f"{nazwa}.csv"
    return _plik(sciezka, sciezka.stat().st_mtime).copy()


def do_poziomu(df: pd.DataFrame, poziom: str) -> pd.DataFrame:
    """Materiały z wybranego poziomu i niższych."""
    dozwolone = POZIOMY[: POZIOMY.index(poziom) + 1]
    return df[df["poziom"].isin(dozwolone)]


def cwiczenia(gramatyka: pd.DataFrame, temat: str, ile: int, los: random.Random) -> pd.DataFrame:
    z_tematu = gramatyka[gramatyka["temat"] == temat]
    return z_tematu.sample(min(ile, len(z_tematu)), random_state=los.randrange(2**32))


def postep_rozdzialow(slowka: pd.DataFrame, karty: dict, opanowane_od_dni: int = 21) -> pd.DataFrame:
    """Dla każdego rozdziału: ile słówek, ile opanowanych (odstęp ≥ 21 dni), w nauce i jeszcze nowych."""
    def status(slowo: str) -> str:
        k = karty.get(slowo)
        if k is None or k.termin is None:
            return "nowe"
        return "opanowane" if k.interwal >= opanowane_od_dni else "w_nauce"

    s = slowka.assign(status=slowka["slowo"].map(status))
    tabela = pd.crosstab(s["rozdzial"], s["status"]).reindex(columns=["opanowane", "w_nauce", "nowe"], fill_value=0)
    tabela.insert(0, "slowka", tabela.sum(axis=1))
    return tabela.reset_index().rename_axis(columns=None)
