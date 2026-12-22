from datetime import date, datetime, timedelta

from interview_english.baza import polacz, umowiona_rozmowa, zapisz_odpowiedz, zapisz_rozmowe
from interview_english.nawigacja import SEKCJE
from interview_english.przygotowanie import TEMATY, krok_do_rozmowy
from interview_english.statystyki import tydzien

START = date(2026, 12, 22)


def test_ostatni_dzien_to_proba_a_dzien_rozmowy_to_rozgrzewka():
    rozmowa = START + timedelta(days=5)
    kroki = [krok_do_rozmowy(START + timedelta(days=i), START, rozmowa) for i in range(6)]
    assert [k.tytul for k in kroki[:4]] == [t.tytul for t in TEMATY[:4]]  # najważniejsze tematy najpierw
    assert "Próbna rozmowa" in kroki[4].tytul
    assert "Rozgrzewka" in kroki[5].tytul
    assert all(k.sekcja in SEKCJE for k in kroki)


def test_gdy_dni_jest_wiecej_niz_tematow_wracamy_do_najwazniejszych():
    rozmowa = START + timedelta(days=30)
    assert krok_do_rozmowy(START + timedelta(days=len(TEMATY)), START, rozmowa) == TEMATY[0]


def test_rozmowa_jutro_i_po_terminie():
    assert "Próbna rozmowa" in krok_do_rozmowy(START, START, START + timedelta(days=1)).tytul
    assert krok_do_rozmowy(START + timedelta(days=1), START, START) is None


def test_zapis_rozmowy_liczy_sie_ostatni():
    con = polacz(":memory:")
    assert umowiona_rozmowa(con) is None
    zapisz_rozmowe(con, date(2027, 1, 10), "InPost", czas=datetime(2026, 12, 22, 10))
    zapisz_rozmowe(con, date(2027, 1, 12), "Allegro", czas=datetime(2026, 12, 23, 10))
    assert umowiona_rozmowa(con) == (date(2026, 12, 23), date(2027, 1, 12), "Allegro")
    zapisz_rozmowe(con, None, "", czas=datetime(2026, 12, 24, 10))
    assert umowiona_rozmowa(con) is None


def test_tydzien_porownuje_z_poprzednim_i_pomija_male_proby():
    con = polacz(":memory:")
    for i in range(10):
        zapisz_odpowiedz(con, f"a{i}", "fiszki", i < 4, czas=datetime(2026, 12, 12, 10, i))  # poprzednio 40 %
        zapisz_odpowiedz(con, f"a{i}", "slowka", i < 8, czas=datetime(2026, 12, 20, 10, i))  # teraz 80 %
        zapisz_odpowiedz(con, "gramatyka:Passive", "gramatyka", i < 3, czas=datetime(2026, 12, 21, 10, i))
    zapisz_odpowiedz(con, "phrasal:get up", "phrasal", False, czas=datetime(2026, 12, 21, 11))
    zapisz_odpowiedz(con, "stare", "fiszki", True, czas=datetime(2026, 12, 1))
    t = tydzien(con, START)
    assert (t["odpowiedzi"], t["poprzednio"]) == (21, 10)
    assert t["dzialy"] == {"Słówka": (0.8, 0.4), "Gramatyka": (0.3, None)}  # phrasal: jedna odpowiedź to za mało
    assert t["najslabszy"] == "Gramatyka"


def test_pusty_tydzien():
    t = tydzien(polacz(":memory:"), START)
    assert t == {"odpowiedzi": 0, "poprzednio": 0, "dzialy": {}, "najslabszy": None}
