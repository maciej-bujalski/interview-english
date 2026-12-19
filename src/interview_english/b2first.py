"""B2 First, Use of English: cztery części jak na egzaminie Cambridge.

Part 1: tekst z 8 lukami, do każdej 4 odpowiedzi (kolokacje, wyrażenia, łączniki).
Part 2: tekst z 8 lukami, w każdą jedno słowo (gramatyka: przyimki, zaimki, czasowniki posiłkowe).
Part 3: tekst z 8 lukami, w każdą forma podanego słowa (słowotwórstwo).
Part 4: 6 zdań do przekształcenia: 2-5 słów z podanym słowem, sens bez zmian. Za zdanie 2 punkty, za połowę 1.

Dane: dane/b2first.json, lista zestawów {id, part, tytul, tekst, luki}. Luki w tekście to [1] ... [8].
"""

import copy
import html
import itertools
import json
import random
import re
from datetime import datetime
from functools import lru_cache
from pathlib import Path

from interview_english.quiz import sprawdz

PLIK = Path(__file__).resolve().parents[2] / "dane" / "b2first.json"
CZESCI_MOWY = ("czasownik", "rzeczownik", "przymiotnik", "przyslowek", "przeciwienstwo")
CZAS_PROBY = 45  # minut na cztery części; na egzaminie cały arkusz Reading and Use of English to 75 minut

PARTY = {
    1: {"nazwa": "Part 1 · Multiple-choice cloze",
        "polecenie": "Przeczytaj tekst i wybierz słowo, które najlepiej pasuje do każdej luki.",
        "porady": ["Najpierw przeczytaj cały tekst, żeby znać sens, dopiero potem wybieraj.",
                   "Wszystkie cztery słowa znaczą prawie to samo. Decyduje kolokacja (make a decision, nie do a decision) "
                   "albo konstrukcja po słowie (rely on, depend on, consist of).",
                   "Sprawdź słowa przed i po luce: przyimek po luce często wskazuje odpowiedź.",
                   "Nie zostawiaj pustych: za zły wybór nie odejmuje się punktów."]},
    2: {"nazwa": "Part 2 · Open cloze",
        "polecenie": "Wpisz w każdą lukę jedno słowo.",
        "porady": ["Szukasz słów gramatycznych: przyimki, przedimki, zaimki (which, who, it), czasowniki posiłkowe "
                   "(have, been, is), łączniki (although, unless, despite), kwantyfikatory (few, much, enough).",
                   "Patrz na całe zdanie: brakuje podmiotu? czasownika posiłkowego? drugiej części wyrażenia (as ... as, so ... that)?",
                   "Dokładnie jedno słowo. Skróty typu don't się nie liczą. Pisownia musi być poprawna."]},
    3: {"nazwa": "Part 3 · Word formation",
        "polecenie": "Utwórz od słowa wielkimi literami formę, która pasuje do luki.",
        "porady": ["Ustal część mowy: po przedimku rzeczownik, przed rzeczownikiem przymiotnik, przy czasowniku przysłówek.",
                   "Sprawdź liczbę mnogą (decisions) i czas czasownika (strengthened).",
                   "Szukaj sensu negatywnego: zwykle jedna albo dwie luki w tekście wymagają przedrostka un-, in-, dis-, ir-.",
                   "Pisownia się liczy: jedna zła litera to zero punktów."]},
    4: {"nazwa": "Part 4 · Key word transformation",
        "polecenie": "Uzupełnij drugie zdanie tak, żeby znaczyło to samo co pierwsze. Użyj słowa wielkimi literami "
                     "bez zmiany i wpisz od 2 do 5 słów (razem ze słowem-kluczem).",
        "porady": ["Słowa-klucza nie wolno zmieniać (ABLE nie może stać się ability).",
                   "Skróty liczą się jako dwa słowa: didn't to did not.",
                   "Typowe przekształcenia: strona bierna, mowa zależna, tryby warunkowe, wish, too / enough, "
                   "phrasal verbs, porównania, it's time, used to.",
                   "Każde zdanie to 2 punkty, po jednym za każdą z dwóch części odpowiedzi. Napisz chociaż połowę."]},
}
PUNKTY_ZA_LUKE = {1: 1, 2: 1, 3: 1, 4: 2}


@lru_cache(maxsize=None)
def _zestawy(sciezka: Path, zmiana: float) -> list[dict]:
    return json.loads(sciezka.read_text(encoding="utf-8"))


def wczytaj_zestawy(sciezka: Path = PLIK) -> list[dict]:
    """Zestawy czytane z dysku raz (do zmiany pliku); głęboka kopia chroni pamięć podręczną przed zmianami."""
    return copy.deepcopy(_zestawy(sciezka, sciezka.stat().st_mtime))


def numery_luk(tekst: str) -> list[int]:
    return [int(n) for n in re.findall(r"\[(\d+)\]", tekst)]


def tekst_html(tekst: str, wpisane: dict[int, str] | None = None) -> str:
    """Akapity HTML; luka [n] jako podkreślony numer, a po sprawdzeniu poprawna odpowiedź w miejscu luki."""
    def luka(m: re.Match) -> str:
        n = int(m.group(1))
        srodek = html.escape(wpisane[n]) if wpisane and n in wpisane else "&nbsp;" * 6
        return f'<span class="luka"><b class="nr">{n}</b> {srodek}</span>'

    return "".join("<p>" + re.sub(r"\[(\d+)\]", luka, html.escape(akapit)) + "</p>" for akapit in tekst.split("\n\n"))


# --- Part 4 ---

def _normalizuj(tekst: str) -> str:
    tekst = re.sub(r"[^\w\s']", " ", tekst.lower().replace("’", "'"))
    return re.sub(r"\s+", " ", tekst).strip()


def liczba_slow(tekst: str) -> int:
    """Jak liczy Cambridge: skrót (didn't, I'm) to dwa słowa."""
    slowa = _normalizuj(tekst).split()
    return sum(2 if "'" in s else 1 for s in slowa)


def ma_klucz(tekst: str, klucz: str) -> bool:
    return klucz.lower() in _normalizuj(tekst).split()


def pelne_odpowiedzi(luka: dict) -> list[str]:
    pierwsze, drugie = luka["czesci"]
    return [f"{a} {b}" for a, b in itertools.product(pierwsze, drugie)]


def punkty_part4(odpowiedz: str, luka: dict) -> int:
    """2 za całą odpowiedź; 1, gdy dobra jest jedna z dwóch części; 0 bez słowa-klucza albo ponad 5 słów."""
    o = _normalizuj(odpowiedz)
    if not o or not ma_klucz(o, luka["klucz"]) or liczba_slow(o) > 5:
        return 0
    if o in {_normalizuj(p) for p in pelne_odpowiedzi(luka)}:
        return 2
    pierwsze, drugie = ([_normalizuj(c) for c in czesc] for czesc in luka["czesci"])
    poczatek = any(o == a or o.startswith(a + " ") for a in pierwsze)
    koniec = any(o == b or o.endswith(" " + b) for b in drugie)
    return 1 if poczatek or koniec else 0


# --- ocena ---

def punkty_luki(part: int, luka: dict, odpowiedz) -> int:
    if part == 1:
        return int(odpowiedz is not None and odpowiedz == luka["poprawna"])
    if part == 4:
        return punkty_part4(odpowiedz or "", luka)
    # Part 2 i 3: bez tolerancji literówek, wielkość liter bez znaczenia
    return int(bool(odpowiedz and odpowiedz.strip()) and sprawdz(odpowiedz, luka["odpowiedz"], literowki=False))


def maks_punktow(zestaw: dict) -> int:
    return PUNKTY_ZA_LUKE[zestaw["part"]] * len(zestaw["luki"])


def ocen(zestaw: dict, odpowiedzi: list) -> tuple[int, list[int]]:
    punkty = [punkty_luki(zestaw["part"], luka, o) for luka, o in zip(zestaw["luki"], odpowiedzi)]
    return sum(punkty), punkty


def poprawna(part: int, luka: dict) -> str:
    """Poprawna odpowiedź do pokazania po sprawdzeniu (w Part 4 pierwsza z możliwych)."""
    if part == 1:
        return luka["opcje"][luka["poprawna"]]
    if part == 4:
        return pelne_odpowiedzi(luka)[0]
    return " / ".join(luka["odpowiedz"].split("/"))


# --- próbny test ---

def uloz_probe(zestawy: list[dict], zrobione: set[str], los: random.Random) -> list[dict]:
    """Po jednym zestawie z każdej części, najpierw te jeszcze nierobione."""
    proba = []
    for part in (1, 2, 3, 4):
        z_partu = [z for z in zestawy if z["part"] == part]
        nowe = [z for z in z_partu if z["id"] not in zrobione]
        proba.append(los.choice(nowe or z_partu))
    return proba


def pozostalo(start: datetime, teraz: datetime, minuty: int = CZAS_PROBY) -> int:
    """Sekundy do końca próbnego testu (nie mniej niż zero)."""
    return max(0, int(minuty * 60 - (teraz - start).total_seconds()))


def ocena_slowna(odsetek: float) -> str:
    """Orientacyjnie: B2 First zdaje się przy ok. 60 % punktów w całym egzaminie."""
    if odsetek >= 0.8:
        return "Bardzo dobrze: to wynik na B2 z zapasem, blisko C1."
    if odsetek >= 0.6:
        return "Poziom B2: na egzaminie tyle zwykle wystarcza do zdania. Popracuj nad częścią z najniższym wynikiem."
    if odsetek >= 0.45:
        return "Mocne B1: do B2 brakuje niewiele. Rób zestawy po kolei i czytaj wyjaśnienia błędów."
    return "Poziom B1 albo niżej: zacznij od Podręcznika i Słowotwórstwa, potem wróć do zestawów."


XP_ZA_PUNKT = 2
XP_PREMIA = 10  # za zestaw zrobiony na poziomie zdawalności (60 %)


def xp_za_zestaw(punkty: int, maks: int) -> int:
    return punkty * XP_ZA_PUNKT + (XP_PREMIA if maks and punkty / maks >= 0.6 else 0)


def procent(punkty: int, maks: int) -> str:
    """Odsetek po polsku: spacja przed znakiem procentu."""
    return f"{round(100 * punkty / maks) if maks else 0} %"


# Zegar próbnego testu liczony w przeglądarce (bez odświeżania strony): każdy element .zegar z data-koniec w ms.
SKRYPT_ZEGARA = """<script>
if (window.zegarB2) clearInterval(window.zegarB2);
window.zegarB2 = setInterval(() => {
  document.querySelectorAll(".zegar").forEach((el) => {
    const s = Math.max(0, Math.round((Number(el.dataset.koniec) - Date.now()) / 1000));
    el.textContent = Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");
  });
}, 1000);
</script>"""
