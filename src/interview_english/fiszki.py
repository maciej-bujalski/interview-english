"""Fiszki z powtórkami według algorytmu SM-2 (SuperMemo 2)."""

from dataclasses import dataclass, replace
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

SLOWKA = Path(__file__).resolve().parents[2] / "dane" / "slowka.csv"
MIN_LATWOSC = 1.3


@dataclass(frozen=True)
class Karta:
    slowo: str
    powtorzenia: int = 0  # ile razy z rzędu odpowiedź była dobra
    interwal: int = 0  # dni do następnej powtórki
    latwosc: float = 2.5  # współczynnik łatwości (EF w SM-2)
    termin: date | None = None  # None = karta jeszcze nie ćwiczona


def ocen(karta: Karta, ocena: int, dzis: date) -> Karta:
    """Nowy stan karty po odpowiedzi ocenionej w skali 0-5 (3+ = pamiętam)."""
    if not 0 <= ocena <= 5:
        raise ValueError("Ocena musi być w zakresie 0-5")

    latwosc = karta.latwosc + 0.1 - (5 - ocena) * (0.08 + (5 - ocena) * 0.02)
    latwosc = max(MIN_LATWOSC, latwosc)

    if ocena < 3:
        powtorzenia, interwal = 0, 1
    else:
        powtorzenia = karta.powtorzenia + 1
        if powtorzenia == 1:
            interwal = 1
        elif powtorzenia == 2:
            interwal = 6
        else:
            interwal = round(karta.interwal * karta.latwosc)

    return replace(karta, powtorzenia=powtorzenia, interwal=interwal, latwosc=latwosc,
                   termin=dzis + timedelta(days=interwal))


def do_powtorki(karty: list[Karta], dzis: date) -> list[Karta]:
    """Karty nowe i te, których termin minął."""
    return [k for k in karty if k.termin is None or k.termin <= dzis]


def wczytaj_slowka(sciezka: Path = SLOWKA) -> pd.DataFrame:
    return pd.read_csv(sciezka, encoding="utf-8")
