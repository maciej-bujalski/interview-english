"""Materiały do nauki: słówka, gramatyka, zdania. Każdy plik ma kolumnę poziom (A2 / B1 / B2)."""

import random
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


def wczytaj(nazwa: str) -> pd.DataFrame:
    return pd.read_csv(DANE / f"{nazwa}.csv", encoding="utf-8", keep_default_na=False, na_values=[""])


def do_poziomu(df: pd.DataFrame, poziom: str) -> pd.DataFrame:
    """Materiały z wybranego poziomu i niższych."""
    dozwolone = POZIOMY[: POZIOMY.index(poziom) + 1]
    return df[df["poziom"].isin(dozwolone)]


def cwiczenia(gramatyka: pd.DataFrame, temat: str, ile: int, los: random.Random) -> pd.DataFrame:
    z_tematu = gramatyka[gramatyka["temat"] == temat]
    return z_tematu.sample(min(ile, len(z_tematu)), random_state=los.randrange(2**32))
