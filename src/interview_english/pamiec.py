"""Pamięć podręczna zapytań: Streamlit wykonuje cały skrypt po każdym kliknięciu, a baza w chmurze jest daleko.

Wynik SELECT-a zostaje w pamięci serwera, dopóki ktoś nie zapisze do którejś z jego tabel. Wszystkie zapisy idą
przez aplikację, a pamięć jest wspólna dla sesji, więc laptop i tablet widzą te same postępy.
"""

import re
import threading
import time
from typing import Any, Callable

_TABELE = re.compile(r"\b(karty|odpowiedzi|wyniki|moje|xp|prace|wypowiedzi|przebiegi|poziom_testy|rozmowy|notatnik)\b")


class Pamiec:
    def __init__(self, waznosc: float = 600, zegar: Callable[[], float] = time.monotonic):
        self.waznosc, self.zegar = waznosc, zegar  # ważność na wypadek zmian w bazie poza aplikacją
        self._wyniki: dict[Any, tuple[float, set[str], Any]] = {}
        self._wersje: dict[str, int] = {}
        self._blokada = threading.Lock()

    def wersja(self, tabele: set[str]) -> dict[str, int]:
        with self._blokada:
            return {t: self._wersje.get(t, 0) for t in tabele}

    def odczytaj(self, klucz: Any) -> Any:
        with self._blokada:
            wpis = self._wyniki.get(klucz)
            return wpis[2] if wpis and self.zegar() - wpis[0] <= self.waznosc else None

    def zapisz(self, klucz: Any, tabele: set[str], wersja: dict[str, int], wynik: Any) -> None:
        with self._blokada:
            # zapis do tabeli w trakcie odczytu: wynik może być już nieaktualny, więc go nie zatrzymujemy
            if all(self._wersje.get(t, 0) == n for t, n in wersja.items()):
                self._wyniki[klucz] = (self.zegar(), set(tabele), wynik)

    def uniewaznij(self, tabele: set[str]) -> None:
        with self._blokada:
            for t in tabele:
                self._wersje[t] = self._wersje.get(t, 0) + 1
            teraz = self.zegar()
            self._wyniki = {k: w for k, w in self._wyniki.items()
                            if not w[1] & tabele and teraz - w[0] <= self.waznosc}


class _Wynik:
    """Wynik zapytania: baza jest pytana dopiero przy fetchall, fetchone albo df i tylko, gdy nie ma go w pamięci."""

    def __init__(self, con: "Polaczenie", sql: str, parametry: list):
        self.con, self.sql, self.parametry = con, sql, parametry

    def _pobierz(self, metoda: str) -> Any:
        klucz = (metoda, self.sql, repr(self.parametry))
        pamiec = self.con.pamiec
        if (jest := pamiec.odczytaj(klucz)) is not None:
            return jest
        tabele = set(_TABELE.findall(self.sql))
        wersja = pamiec.wersja(tabele)
        with self.con.blokada:
            wynik = getattr(self.con.kursor().execute(self.sql, self.parametry), metoda)()
        pamiec.zapisz(klucz, tabele, wersja, wynik)
        return wynik

    def fetchall(self) -> list:
        return list(self._pobierz("fetchall"))

    def fetchone(self) -> Any:
        wiersze = self._pobierz("fetchall")
        return wiersze[0] if wiersze else None

    def df(self):
        return self._pobierz("df").copy()


class Polaczenie:
    """Zastępuje kursor DuckDB: odczyty idą przez pamięć, zapis unieważnia wyniki ze zmienionych tabel."""

    def __init__(self, otworz: Callable[[], Any], pamiec: Pamiec):
        self._otworz, self._kursor, self.pamiec = otworz, None, pamiec
        self.blokada = threading.RLock()  # szybkie kliknięcia nie użyją tego samego kursora naraz

    def kursor(self) -> Any:
        if self._kursor is None:
            self._kursor = self._otworz()
        return self._kursor

    def execute(self, sql: str, parametry: list | None = None) -> Any:
        parametry = parametry or []
        if sql.lstrip().upper().startswith("SELECT"):
            return _Wynik(self, sql, parametry)
        try:
            with self.blokada:
                return self.kursor().execute(sql, parametry)
        finally:
            self.pamiec.uniewaznij(set(_TABELE.findall(sql)))
