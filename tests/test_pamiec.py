from datetime import date, datetime

import pytest

from interview_english.baza import polacz, suma_xp, wyniki, zapisz_odpowiedz, zapisz_wynik, zapisz_xp
from interview_english.pamiec import Pamiec, Polaczenie
from interview_english.statystyki import podsumowanie


class Licznik:
    """Kursor, który liczy zapytania wysłane do bazy."""

    def __init__(self, con):
        self.con, self.ile = con, 0

    def execute(self, *a):
        self.ile += 1
        return self.con.execute(*a)


@pytest.fixture
def licznik():
    return Licznik(polacz(":memory:"))


@pytest.fixture
def con(licznik):
    return Polaczenie(lambda: licznik, Pamiec())


def test_drugi_odczyt_nie_pyta_bazy(con, licznik):
    assert suma_xp(con) == suma_xp(con) == 0
    assert licznik.ile == 1


def test_zapis_uniewaznia_tylko_swoja_tabele(con, licznik):
    suma_xp(con)
    zapisz_odpowiedz(con, "query", "fiszki", True)
    przed = licznik.ile
    assert suma_xp(con) == 0
    assert licznik.ile == przed  # tabela xp bez zmian, więc bez zapytania
    zapisz_xp(con, "lekcja", 50)
    assert suma_xp(con) == 50


def test_inne_parametry_to_inny_wynik(con):
    zapisz_odpowiedz(con, "query", "fiszki", True, czas=datetime(2026, 12, 22, 20))
    assert podsumowanie(con, date(2026, 12, 22))["dzis"] == 1
    assert podsumowanie(con, date(2026, 12, 23))["dzis"] == 0


def test_zmiana_tabeli_u_mnie_nie_psuje_zapamietanej(con):
    zapisz_wynik(con, "egzamin", "B1", 10, 20)
    w = wyniki(con)
    w["dobre"] = 0
    assert wyniki(con)["dobre"].iloc[0] == 10


def test_sesje_maja_wspolna_pamiec(licznik):
    pamiec = Pamiec()
    laptop, tablet = Polaczenie(lambda: licznik, pamiec), Polaczenie(lambda: licznik, pamiec)
    assert suma_xp(laptop) == 0
    zapisz_xp(tablet, "lekcja", 30)
    assert suma_xp(laptop) == 30


def test_polaczenie_otwiera_sie_dopiero_gdy_potrzebne(licznik):
    otwarte = []
    pamiec = Pamiec()
    suma_xp(Polaczenie(lambda: licznik, pamiec))
    suma_xp(Polaczenie(lambda: otwarte.append(1) or licznik, pamiec))
    assert otwarte == []


def test_po_czasie_waznosci_pyta_znowu(licznik):
    zegar = [0.0]
    con = Polaczenie(lambda: licznik, Pamiec(waznosc=60, zegar=lambda: zegar[0]))
    suma_xp(con)
    zegar[0] = 61
    suma_xp(con)
    assert licznik.ile == 2


def test_odczyt_zaczety_przed_zapisem_nie_zostaje_w_pamieci():
    pamiec = Pamiec()
    wersja = pamiec.wersja({"xp"})
    pamiec.uniewaznij({"xp"})
    pamiec.zapisz("k", {"xp"}, wersja, 1)
    assert pamiec.odczytaj("k") is None
