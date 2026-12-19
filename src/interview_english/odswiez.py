"""Przeładowanie zmienionych modułów aplikacji.

Na Streamlit Cloud po `git push` serwer pobiera nowy kod i uruchamia nowe app.py, ale w tym samym procesie Pythona.
Moduły z src/ zaimportowane wcześniej zostają w pamięci w starej wersji, więc np. nowa funkcja nie istnieje
(ImportError). Przed importami app.py sprawdza datę zmiany każdego pliku i przeładowuje tylko zmienione.
"""

import importlib
import os
from types import ModuleType
from typing import Callable


def przeladuj_zmienione(moduly: dict[str, ModuleType], prefiks: str,
                        czas_pliku: Callable[[str], float] = os.path.getmtime,
                        przeladuj: Callable[[ModuleType], ModuleType] = importlib.reload) -> list[str]:
    """Przeładowuje moduły z prefiksem, których plik zmienił się od ostatniego wczytania. Zwraca ich nazwy.

    Moduł bez znacznika `_mtime` (wczytany przez starszą wersję aplikacji) przeładowujemy raz, bo nie wiemy, czy jest aktualny."""
    przeladowane = []
    for nazwa, modul in sorted(moduly.items()):
        plik = getattr(modul, "__file__", None)
        if not nazwa.startswith(prefiks) or not plik or nazwa == __name__:  # siebie nie przeładowujemy w trakcie
            continue
        teraz = czas_pliku(plik)
        if getattr(modul, "_mtime", None) != teraz:
            modul = przeladuj(modul)
            modul._mtime = teraz
            przeladowane.append(nazwa)
    return przeladowane
