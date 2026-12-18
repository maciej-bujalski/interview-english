"""Pisownia: ścisłe sprawdzanie (każda litera się liczy) i pokazanie, które litery są źle."""

from difflib import SequenceMatcher


def poprawnie(wpisane: str, wzor: str) -> bool:
    """Bez tolerancji literówek i z rozróżnieniem wielkich liter; tylko spacje na brzegach nie mają znaczenia."""
    return wpisane.strip() == wzor


def litery(wpisane: str, wzor: str) -> list[tuple[str, str]]:
    """Porównanie znak po znaku: ok, zbedna (wpisana niepotrzebnie) albo brak (pominięta litera wzoru).

    Zamieniona litera to para: zbędna (wpisana) + brak (poprawna)."""
    a, b = wpisane.strip(), wzor
    wynik: list[tuple[str, str]] = []
    for op, i1, i2, j1, j2 in SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes():
        if op == "equal":
            wynik += [(z, "ok") for z in a[i1:i2]]
        else:
            wynik += [(z, "zbedna") for z in a[i1:i2]]
            wynik += [(z, "brak") for z in b[j1:j2]]
    return wynik
