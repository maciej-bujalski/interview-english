"""Fiszki z powtórkami według algorytmu SM-2 (SuperMemo 2)."""

from dataclasses import dataclass, replace
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

SLOWKA = Path(__file__).resolve().parents[2] / "dane" / "slowka.csv"
MIN_LATWOSC = 1.3
NAUCZONE_DNI = 21  # dobra odpowiedź = nauczone, wraca dopiero po tylu dniach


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
        # dobra odpowiedź od razu przenosi kartę do nauczonych: na powtórki wracają tylko błędy
        powtorzenia = karta.powtorzenia + 1
        interwal = max(NAUCZONE_DNI, round(karta.interwal * karta.latwosc))

    return replace(karta, powtorzenia=powtorzenia, interwal=interwal, latwosc=latwosc,
                   termin=dzis + timedelta(days=interwal))


def do_powtorki(karty: list[Karta], dzis: date) -> list[Karta]:
    """Karty nowe i te, których termin minął."""
    return [k for k in karty if k.termin is None or k.termin <= dzis]


def kolejka_hasel(hasla: list[str], karty: dict[str, Karta], prefiks: str, dzis: date, nowych: int) -> list[str]:
    """Hasła na dziś: zaległe powtórki (najstarsze pierwsze), potem nowe do limitu, w kolejności z listy.

    Karty modułów (słowotwórstwo, phrasal verbs) mają w bazie klucz z prefiksem, np. phrasal:give up."""
    stan = {h: karty.get(prefiks + h, Karta(h)) for h in hasla}
    zalegle = sorted((h for h, k in stan.items() if k.termin is not None and k.termin <= dzis),
                     key=lambda h: stan[h].termin)
    nowe = [h for h, k in stan.items() if k.termin is None][:max(0, nowych)]
    return zalegle + nowe


def opanowane_hasla(hasla: list[str], karty: dict[str, Karta], prefiks: str, od_dni: int = 21) -> int:
    return sum(karty[prefiks + h].interwal >= od_dni for h in hasla if prefiks + h in karty)


def wczytaj_slowka(sciezka: Path = SLOWKA) -> pd.DataFrame:
    return pd.read_csv(sciezka, encoding="utf-8")
