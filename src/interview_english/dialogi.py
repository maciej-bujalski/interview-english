"""Dialogi: rozmówca coś mówi, a ja wybieram najlepszą odpowiedź. Słabsze są zrozumiałe, ale niegrzeczne, niejasne albo z błędem."""

import json
import random

from interview_english.materialy import DANE, POZIOMY

XP_ZA_DOBRA, XP_ZA_DIALOG = 2, 5


def wczytaj_dialogi() -> list[dict]:
    return json.loads((DANE / "dialogi.json").read_text(encoding="utf-8"))


def dla_poziomu(poziom: str) -> list[dict]:
    """Dialogi do wybranego poziomu włącznie, od najłatwiejszych."""
    return sorted((d for d in wczytaj_dialogi() if d["poziom"] <= poziom and d["poziom"] in POZIOMY), key=lambda d: d["poziom"])


def odpowiedzi(kwestia: dict, los: random.Random) -> list[str]:
    o = [kwestia["dobra"], *(z["en"] for z in kwestia["zle"])]
    return los.sample(o, len(o))
