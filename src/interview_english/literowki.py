"""Literówka czy błąd? Literówkę można poprawić bez straty punktu, ale zły czas, forma albo inne słowo to błąd.

Zasada: literówka to jedna pomylona, zgubiona, dodana albo zamieniona miejscami litera (w długim słowie dwie), a wpisane
słowo nie istnieje. „Work” zamiast „worked” istnieje, więc to pomylony czas. W gramatyce musi się też zgadzać końcówka
(-ed, -ing, -s), dlatego „maked” zamiast „make” zostaje błędem.
"""

import difflib
import re
import unicodedata
from functools import lru_cache

from interview_english.materialy import wczytaj
from interview_english.quiz import _normalizuj

_KOLUMNY = {"slowka": ["slowo", "przyklad"], "zdania": ["en"], "gramatyka": ["zdanie", "odpowiedz", "podpowiedz"],
            "rodziny": ["zdanie", "odpowiedz", "haslo"], "phrasal": ["zdanie", "odpowiedz", "czasownik"],
            "nieregularne": ["bezokolicznik", "past", "participle"]}


@lru_cache(maxsize=1)
def znane_slowa() -> frozenset[str]:
    """Wszystkie angielskie słowa, które są w materiałach: wpisanie takiego słowa to wybór, a nie literówka."""
    slowa: set[str] = {"form", "from", "whether", "weather", "quite", "quiet", "then", "than", "loose", "lose"}
    for plik, kolumny in _KOLUMNY.items():
        df = wczytaj(plik)
        for k in kolumny:
            for tekst in df[k].dropna():
                slowa.update(re.findall(r"[a-z']+", str(tekst).lower()))
    return frozenset(slowa)


def odleglosc(a: str, b: str) -> int:
    """Ile liter zmienić, dodać, usunąć albo zamienić miejscami z sąsiednią (recieve → receive to jedna zmiana)."""
    d = [[i + j if i * j == 0 else 0 for j in range(len(b) + 1)] for i in range(len(a) + 1)]
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] != b[j - 1]))
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[-1][-1]


def _koncowka(slowo: str) -> str:
    return next((k for k in ("ing", "ly", "d", "s") if slowo.endswith(k)), "")


def _blisko(a: str, b: str) -> bool:
    return len(b) >= 4 and odleglosc(a, b) <= (2 if len(b) >= 8 else 1)


def _literowka(a: str, b: str, forma: bool) -> bool:
    if a == b:
        return True
    if not _blisko(a, b):
        return False
    if forma:
        return a not in znane_slowa() and _koncowka(a) == _koncowka(b) and a[:2] == b[:2]
    return a not in znane_slowa() or a in (b + "s", b + "es") or b in (a + "s", a + "es")


def _bez_ogonkow(tekst: str) -> str:
    rozlozony = unicodedata.normalize("NFD", tekst.lower().replace("ł", "l"))
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", "", "".join(z for z in rozlozony if not unicodedata.combining(z)))).strip()


def ocen_tekst(odpowiedz: str, wzor: str, rodzaj: str = "slowko") -> str:
    """„dobrze”, „literowka” (do poprawienia) albo „zle”. Rodzaj: slowko, forma (gramatyka, odmiana) albo polski.

    Po polsku liczy się znaczenie, więc brak ogonków i drobna literówka to po prostu dobra odpowiedź."""
    if rodzaj == "polski":
        a = _bez_ogonkow(odpowiedz)
        wersje = [_bez_ogonkow(re.sub(r"\(.*?\)", "", w)) for w in [wzor, *re.split(r"[,/;]", wzor)]]
        return "dobrze" if a and any(a == w or _blisko(a, w) for w in wersje if w) else "zle"
    a = _normalizuj(odpowiedz)
    wersje = [_normalizuj(w) for w in wzor.split("/")]
    if a in wersje:
        return "dobrze"
    if not a:
        return "zle"
    for b in wersje:
        x, y = a.split(), b.split()
        if a.replace(" ", "") == b.replace(" ", ""):  # razem zamiast osobno
            return "literowka"
        if len(x) == len(y) and sum(i != j for i, j in zip(x, y)) <= 2 and all(_literowka(i, j, rodzaj == "forma") for i, j in zip(x, y)):
            return "literowka"
    return "zle"


def zaznacz(odpowiedz: str, wzor: str) -> list[tuple[str, bool]]:
    """Moja odpowiedź w kawałkach: (tekst, czy dobrze). Brakująca litera to „_”, żeby wskazać miejsce bez podpowiadania."""
    a = odpowiedz.strip().lower()
    wersje = [w.strip().lower() for w in wzor.split("/")]
    if not a.startswith("to "):
        wersje = [w.removeprefix("to ") for w in wersje]
    b = min(wersje, key=lambda w: odleglosc(a, w))
    kawalki = []
    for co, i1, i2, _, _ in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        kawalki.append((a[i1:i2] or "_", co == "equal"))
    return kawalki
