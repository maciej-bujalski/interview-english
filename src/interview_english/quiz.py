"""Quiz: tłumaczenie PL → EN i uzupełnianie luk w zdaniach."""

import random
import re
from dataclasses import dataclass

import pandas as pd

LUKA = "____"


@dataclass(frozen=True)
class Pytanie:
    tresc: str  # to, co widzi użytkownik
    odpowiedz: str  # poprawne angielskie słowo
    podpowiedz: str = ""  # w lukach: polskie tłumaczenie


def _normalizuj(tekst: str) -> str:
    tekst = re.sub(r"[^\w\s']", "", tekst.lower()).strip()
    tekst = re.sub(r"\s+", " ", tekst)
    return tekst.removeprefix("to ")


def _odleglosc(a: str, b: str) -> int:
    """Odległość Levenshteina: ile liter trzeba zmienić, dodać lub usunąć."""
    poprzedni = list(range(len(b) + 1))
    for i, znak_a in enumerate(a, 1):
        biezacy = [i]
        for j, znak_b in enumerate(b, 1):
            biezacy.append(min(poprzedni[j] + 1, biezacy[j - 1] + 1, poprzedni[j - 1] + (znak_a != znak_b)))
        poprzedni = biezacy
    return poprzedni[-1]


def sprawdz(odpowiedz: str, poprawna: str, literowki: bool = True) -> bool:
    """Czy odpowiedź jest dobra. Kilka poprawnych wersji rozdziela się ukośnikiem ("I am / I'm").

    Przy słówkach od 5 liter wybacza jedną literówkę. W gramatyce (literowki=False) forma musi być dokładna,
    bo "have worked" i "has worked" różnią się jedną literą, a to właśnie jest błąd.
    """
    a = _normalizuj(odpowiedz)
    for wersja in poprawna.split("/"):
        b = _normalizuj(wersja)
        if a == b or (literowki and len(b) >= 5 and _odleglosc(a, b) <= 1):
            return True
    return False


def luka(przyklad: str, slowo: str) -> str | None:
    """Zdanie z luką w miejscu słowa albo None, gdy słowo nie występuje w tej formie."""
    wzor = re.compile(r"\b" + re.escape(slowo) + r"\b", re.IGNORECASE)
    if not wzor.search(przyklad):
        return None
    return wzor.sub(LUKA, przyklad, count=1)


def losuj_pytania(slowka: pd.DataFrame, tryb: str, ile: int, los: random.Random) -> list[Pytanie]:
    """tryb: 'pl_en' (podaj angielskie słowo) albo 'luki' (uzupełnij zdanie)."""
    if tryb == "pl_en":
        pytania = [Pytanie(w.tlumaczenie, w.slowo) for w in slowka.itertuples()]
    else:
        pytania = [Pytanie(z, w.slowo, w.tlumaczenie) for w in slowka.itertuples()
                   if (z := luka(w.przyklad, w.slowo))]
    return los.sample(pytania, min(ile, len(pytania)))


def pytania_nieregularne(czasowniki: pd.DataFrame, ile: int, los: random.Random) -> list[Pytanie]:
    """Podaj II i III formę: odpowiedź "built built". Gdy formy mają warianty (learnt/learned), każda para jest dobra."""
    pytania = []
    for w in czasowniki.itertuples():
        pasty, imieslowy = w.past.split("/"), w.participle.split("/")
        if len(pasty) == len(imieslowy):  # warianty w parach: learnt-learnt, learned-learned
            wersje = [f"{a} {b}" for a, b in zip(pasty, imieslowy)]
        else:  # be: was/were + been
            wersje = [f"{a} {b}" for a in pasty for b in imieslowy]
        pytania.append(Pytanie(f"{w.bezokolicznik} ({w.tlumaczenie})", " / ".join(wersje), "II i III forma"))
    return los.sample(pytania, min(ile, len(pytania)))
