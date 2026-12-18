"""Próbna rozmowa rekrutacyjna: pytania po kolei jak na prawdziwej rozmowie i prosta ocena odpowiedzi."""

import random
import re
from dataclasses import dataclass

import pandas as pd

# kolejność jak na rozmowie: small talk, przedstawienie się, doświadczenie, technika, zachowanie, pytania na koniec
ETAPY = ("powitanie", "o sobie", "doswiadczenie", "techniczne", "behawioralne", "zakonczenie")


@dataclass(frozen=True)
class Ocena:
    slowa: int  # długość odpowiedzi; na rozmowie dobra odpowiedź to zwykle 40-120 słów
    uzyte: list[str]  # przydatne zwroty, które padły
    brakujace: list[str]  # zwroty do wypróbowania następnym razem


def ulozona_rozmowa(pytania: pd.DataFrame, los: random.Random) -> list[dict]:
    """Po jednym losowym pytaniu z każdego etapu, w kolejności ETAPY (etapy bez pytań są pomijane)."""
    rozmowa = []
    for etap in ETAPY:
        z_etapu = pytania[pytania["etap"] == etap]
        if len(z_etapu):
            rozmowa.append(z_etapu.iloc[los.randrange(len(z_etapu))].to_dict())
    return rozmowa


def ocen_odpowiedz(odpowiedz: str, zwroty: str) -> Ocena:
    """Zwroty w pliku rozdzielone są znakiem |. Szukane bez względu na wielkość liter."""
    lista = [z.strip() for z in zwroty.split("|") if z.strip()]
    tekst = odpowiedz.lower()
    uzyte = [z for z in lista if z.lower() in tekst]
    return Ocena(len(re.findall(r"[\w']+", odpowiedz)), uzyte, [z for z in lista if z not in uzyte])
