"""Darmowe sprawdzanie gramatyki i pisowni: publiczne API LanguageTool (bez klucza, limit ok. 20 zapytań na minutę)."""

import html
from dataclasses import dataclass

API = "https://api.languagetool.org/v2/check"


@dataclass(frozen=True)
class Uwaga:
    start: int
    dlugosc: int
    fragment: str  # co jest źle
    komunikat: str  # wyjaśnienie (po angielsku, z LanguageTool)
    propozycje: list[str]
    kategoria: str  # Grammar, Typos, Punctuation...


def sprawdz_tekst(tekst: str, klient, jezyk: str = "en-GB") -> list[Uwaga]:
    """klient: httpx (albo atrapa w testach). Błąd sieci przepuszczamy wyżej, aplikacja pokaże komunikat."""
    if not tekst.strip():
        return []
    odp = klient.post(API, data={"text": tekst, "language": jezyk}, timeout=20)
    odp.raise_for_status()
    return [Uwaga(m["offset"], m["length"], tekst[m["offset"]:m["offset"] + m["length"]], m["message"],
                  [r["value"] for r in m["replacements"][:3]], m["rule"]["category"]["name"])
            for m in odp.json()["matches"]]


def oznacz(tekst: str, uwagi: list[Uwaga]) -> str:
    """HTML: błędny fragment przekreślony, obok pierwsza propozycja pogrubiona."""
    wynik, poz = [], 0
    for u in sorted(uwagi, key=lambda u: u.start):
        if u.start < poz:  # nakładające się uwagi pomijamy
            continue
        wynik.append(html.escape(tekst[poz:u.start]))
        poprawka = f" <b>{html.escape(u.propozycje[0])}</b>" if u.propozycje else ""
        wynik.append(f"<s>{html.escape(u.fragment)}</s>{poprawka}")
        poz = u.start + u.dlugosc
    wynik.append(html.escape(tekst[poz:]))
    return "".join(wynik)
