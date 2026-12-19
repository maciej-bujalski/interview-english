"""Czytanie: teksty na poziomach A2-B2 (plus C1 dla chętnych) z pytaniami do zrozumienia i słowniczkiem."""

import copy
import html
import json
import re
from functools import lru_cache
from pathlib import Path

PLIK = Path(__file__).resolve().parents[2] / "dane" / "teksty.json"
POZIOMY_TEKSTOW = ("A2", "B1", "B2", "C1")  # C1 tylko w czytaniu, dla chętnych na poziomie B2


@lru_cache(maxsize=None)
def _teksty(sciezka: Path, zmiana: float) -> list[dict]:
    return json.loads(sciezka.read_text(encoding="utf-8"))


def wczytaj_teksty(sciezka: Path = PLIK) -> list[dict]:
    """Teksty czytane z dysku raz (do zmiany pliku); zwracana jest głęboka kopia, więc zmiany nie psują pamięci podręcznej."""
    return copy.deepcopy(_teksty(sciezka, sciezka.stat().st_mtime))


def teksty_dla_poziomu(teksty: list[dict], poziom: str) -> list[dict]:
    """Teksty do wybranego poziomu włącznie, od najłatwiejszych; na B2 także teksty C1 (na końcu listy)."""
    gora = POZIOMY_TEKSTOW.index(poziom) + (1 if poziom == "B2" else 0)
    return sorted((t for t in teksty if POZIOMY_TEKSTOW.index(t["poziom"]) <= gora),
                  key=lambda t: POZIOMY_TEKSTOW.index(t["poziom"]))


def podswietl(tekst: str, slowniczek: list[list[str]]) -> str:
    """Tekst jako akapity HTML; słowa ze słowniczka zaznaczone, tłumaczenie w dymku (title)."""
    akapity = []
    for akapit in tekst.split("\n\n"):
        a = html.escape(akapit)
        for en, pl in slowniczek:
            # "to check" w słowniczku, a w tekście "checks": szukamy rdzenia bez "to "
            rdzen = re.escape(html.escape(en.removeprefix("to ")))
            a = re.sub(rf"\b({rdzen}\w*)", rf'<mark title="{html.escape(pl)}">\1</mark>', a, count=1, flags=re.I)
        akapity.append(f"<p>{a}</p>")
    return "".join(akapity)


def oceniaj(wybrane: list[int | None], pytania: list[dict]) -> int:
    return sum(w == p["poprawna"] for w, p in zip(wybrane, pytania))
