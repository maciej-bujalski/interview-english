"""Dyktando: porównanie tego, co usłyszałeś i zapisałeś, ze wzorem, słowo po słowie."""

import re
from dataclasses import dataclass
from difflib import SequenceMatcher


@dataclass(frozen=True)
class Wynik:
    slowa: list[tuple[str, bool]]  # słowa wzoru: (słowo, czy zapisane dobrze)
    trafnosc: float  # odsetek dobrze zapisanych słów wzoru


def _slowa(tekst: str) -> list[str]:
    return re.findall(r"[\w']+", tekst)


def porownaj(wpisane: str, wzor: str) -> Wynik:
    """SequenceMatcher szuka najdłuższych wspólnych fragmentów; słowa wzoru poza nimi są błędne."""
    wz = _slowa(wzor)
    a, b = [s.lower() for s in _slowa(wpisane)], [s.lower() for s in wz]
    dobre = set()
    for blok in SequenceMatcher(a=a, b=b, autojunk=False).get_matching_blocks():
        dobre.update(range(blok.b, blok.b + blok.size))
    slowa = [(s, i in dobre) for i, s in enumerate(wz)]
    return Wynik(slowa, len(dobre) / len(wz) if wz else 0.0)
