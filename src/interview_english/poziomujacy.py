"""Test poziomujący: 40 pytań od A2 do C1 (po 10 na poziom), wynik w skali CEFR, raz w miesiącu.

Dane: dane/poziomujacy.json, lista pytań {id, poziom, zdanie (z luką ___), opcje (4), poprawna (indeks), wyjasnienie}.
Poziom liczymy schodkowo, jak w testach poziomujących szkół językowych: poziom jest zaliczony przy 60 % dobrych
odpowiedzi, ale tylko wtedy, gdy zaliczone są wszystkie niższe (dobry wynik na C1 przy słabym B1 to zwykle zgadywanie).
Plus (B1+) oznacza, że następny poziom jest już w połowie (co najmniej 50 %).
"""

import copy
import json
import random
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

PLIK = Path(__file__).resolve().parents[2] / "dane" / "poziomujacy.json"
POZIOMY = ("A2", "B1", "B2", "C1")
ZALICZENIE = 0.6
PLUS = 0.5
CO_ILE_DNI = 30

RADY = {
    "A1": "Zacznij od Podręcznika od pierwszej lekcji i codziennej lekcji dnia. Najważniejsze teraz: czasy Present "
          "Simple i Past Simple oraz 500 najczęstszych słówek.",
    "A2": "Masz podstawy. Przerabiaj Podręcznik po kolei (lekcje A2 do końca, potem B1) i rób fiszki codziennie.",
    "A2+": "Jesteś blisko B1. Skup się na czasach Present Perfect i Past Continuous oraz na trybach warunkowych.",
    "B1": "Dobry poziom do pracy z dokumentacją. Do B2 brakuje głównie słownictwa i konstrukcji: strona bierna, "
          "mowa zależna, phrasal verbs, słowotwórstwo.",
    "B1+": "Jesteś w połowie drogi do B2. Zacznij zestawy B2 First (najpierw Part 2 i Part 3) i pisz jeden tekst w tygodniu.",
    "B2": "Poziom B2: możesz podejść do egzaminu B2 First. Rób próbne testy na czas i ćwicz mówienie na czas w sekcji Mówienie.",
    "B2+": "Mocne B2. Pracuj nad precyzją: kolokacje, inwersja, tryby warunkowe mieszane i rejestr formalny w pisaniu.",
    "C1": "Poziom C1: świetnie. Czytaj artykuły branżowe po angielsku i ćwicz swobodne wypowiedzi na rozmowę rekrutacyjną.",
}


@lru_cache(maxsize=None)
def _plik(sciezka: Path, zmiana: float) -> list[dict]:
    return json.loads(sciezka.read_text(encoding="utf-8"))


def wczytaj(sciezka: Path = PLIK) -> list[dict]:
    return copy.deepcopy(_plik(sciezka, sciezka.stat().st_mtime))


def uloz(pytania: list[dict], los: random.Random) -> list[dict]:
    """Od najłatwiejszego poziomu do najtrudniejszego, w obrębie poziomu losowa kolejność."""
    wynik = []
    for poziom in POZIOMY:
        grupa = [p for p in pytania if p["poziom"] == poziom]
        los.shuffle(grupa)
        wynik += grupa
    return wynik


def wyniki_poziomow(pytania: list[dict], odpowiedzi: list) -> dict[str, tuple[int, int]]:
    """{poziom: (dobre, wszystkie)}; brak odpowiedzi (None) liczy się jako zła."""
    wynik: dict[str, list[int]] = {}
    for p, o in zip(pytania, odpowiedzi):
        w = wynik.setdefault(p["poziom"], [0, 0])
        w[0] += int(o is not None and o == p["poprawna"])
        w[1] += 1
    return {k: (v[0], v[1]) for k, v in wynik.items()}


def _odsetek(wyniki: dict, poziom: str) -> float:
    dobre, wszystkie = wyniki.get(poziom, (0, 0))
    return dobre / wszystkie if wszystkie else 0.0


def poziom_cefr(wyniki: dict[str, tuple[int, int]]) -> str:
    osiagniety = "A1"
    for poziom in POZIOMY:
        if _odsetek(wyniki, poziom) < ZALICZENIE:
            break
        osiagniety = poziom
    if osiagniety in ("A1", POZIOMY[-1]):
        return osiagniety
    nastepny = POZIOMY[POZIOMY.index(osiagniety) + 1]
    return osiagniety + ("+" if _odsetek(wyniki, nastepny) >= PLUS else "")


def wartosc(poziom: str) -> float:
    """Liczba do wykresu: A1 = 1, A2 = 2, ..., C1 = 5; plus to pół poziomu."""
    baza = ("A1",) + POZIOMY
    return baza.index(poziom.rstrip("+")) + 1 + (0.5 if poziom.endswith("+") else 0)


def nastepny_termin(ostatni: date) -> date:
    return ostatni + timedelta(days=CO_ILE_DNI)


def czy_pora(ostatni: date | None, dzis: date) -> bool:
    return ostatni is None or dzis >= nastepny_termin(ostatni)


def rada(poziom: str) -> str:
    return RADY[poziom]


XP_ZA_TEST = 30


def poziom_nauki(wynik: str) -> str:
    """Poziom materiałów w aplikacji (A2/B1/B2) dla wyniku testu: plus oznacza naukę już z wyższego poziomu."""
    kolejnosc = ("A1", "A2", "B1", "B2", "C1")
    baza = wynik.rstrip("+")
    i = kolejnosc.index(baza) + (1 if wynik.endswith("+") else 0)
    return min(max(kolejnosc[min(i, 4)], "A2"), "B2")
