"""Dialogi: rozmówca coś mówi, a ja wybieram najlepszą odpowiedź. Słabsze są zrozumiałe, ale niegrzeczne, niejasne albo z błędem."""

import json
import random
import re
from difflib import SequenceMatcher

from interview_english.literowki import odleglosc, znane_slowa
from interview_english.materialy import DANE, POZIOMY

TRYBY = {"Wybieram odpowiedź": "dialog", "Piszę z pamięci": "dialog_pisanie"}  # nazwa → rodzaj zapisanego wyniku
BLISKO = 0.7
NIE_WIEM = "(nie wiem)"
XP_ZA_DOBRA, XP_ZA_DIALOG = 2, 5


def wczytaj_dialogi() -> list[dict]:
    return json.loads((DANE / "dialogi.json").read_text(encoding="utf-8"))


def dla_poziomu(poziom: str) -> list[dict]:
    """Dialogi do wybranego poziomu włącznie, od najłatwiejszych."""
    return sorted((d for d in wczytaj_dialogi() if d["poziom"] <= poziom and d["poziom"] in POZIOMY), key=lambda d: d["poziom"])


def odpowiedzi(kwestia: dict, los: random.Random) -> list[str]:
    o = [kwestia["dobra"], *(z["en"] for z in kwestia["zle"])]
    return los.sample(o, len(o))


def _slowa(tekst: str) -> list[str]:
    return re.findall(r"[^\W_]+(?:'[^\W_]+)*", tekst.replace("’", "'"))


def ocen_wlasna(wpisane: str, wzor: str) -> tuple[str, list[tuple[str, bool]]]:
    """Moja kwestia napisana z pamięci: ("dobrze"/"blisko"/"zle", słowa wzoru z informacją, czy były).

    Literówka w dłuższym słowie nie przeszkadza, bo w rozmowie liczy się zdanie. „blisko” to zwykle brak przedimka albo przyimka."""
    slowa = _slowa(wzor)
    b = [s.lower() for s in slowa]
    a = []
    for s in (x.lower() for x in _slowa(wpisane)):
        if s not in b and len(s) >= 4 and s not in znane_slowa():
            s = next((w for w in b if len(w) >= 4 and odleglosc(s, w) == 1), s)
        a.append(s)
    byly = set()
    for blok in SequenceMatcher(a=a, b=b, autojunk=False).get_matching_blocks():
        byly.update(range(blok.b, blok.b + blok.size))
    wynik = [(s, i in byly) for i, s in enumerate(slowa)]
    if a == b:
        return "dobrze", wynik
    return ("blisko" if len(byly) / len(slowa) >= BLISKO else "zle"), wynik
