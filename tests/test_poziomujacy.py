import random
from datetime import date, datetime

import pytest

from interview_english import poziomujacy as t
from interview_english.baza import polacz


# --- dane ---

def test_40_pytan_po_10_na_poziom_unikalne():
    pytania = t.wczytaj()
    assert len(pytania) == 40
    assert len({p["id"] for p in pytania}) == 40
    assert len({p["zdanie"] for p in pytania}) == 40
    for poziom in t.POZIOMY:
        assert sum(p["poziom"] == poziom for p in pytania) == 10, poziom


def test_kazde_pytanie_ma_luke_cztery_rozne_opcje_i_wyjasnienie():
    for p in t.wczytaj():
        assert p["zdanie"].count("___") == 1, p["id"]
        assert len(p["opcje"]) == 4 and len(set(p["opcje"])) == 4, p["id"]
        assert 0 <= p["poprawna"] <= 3, p["id"]
        assert p["wyjasnienie"].strip(), p["id"]
    # poprawna odpowiedź nie stoi zawsze na tym samym miejscu
    assert len({p["poprawna"] for p in t.wczytaj()}) == 4


# --- układanie i ocena ---

def test_uloz_od_najlatwiejszych_i_tasuje_w_poziomie():
    pytania = t.wczytaj()
    a = t.uloz(pytania, random.Random(1))
    b = t.uloz(pytania, random.Random(2))
    assert [p["poziom"] for p in a] == sorted((p["poziom"] for p in a), key=t.POZIOMY.index)
    assert [p["id"] for p in a] != [p["id"] for p in b]
    assert sorted(p["id"] for p in a) == sorted(p["id"] for p in pytania)


def pytanie(poziom: str, poprawna: int = 0) -> dict:
    return {"poziom": poziom, "poprawna": poprawna}


def test_wyniki_na_poziomach():
    pytania = [pytanie("A2"), pytanie("A2"), pytanie("B1", 1), pytanie("B1", 2)]
    assert t.wyniki_poziomow(pytania, [0, 3, 1, None]) == {"A2": (1, 2), "B1": (1, 2)}


@pytest.mark.parametrize("wyniki, oczekiwany", [
    ({"A2": (5, 10), "B1": (2, 10), "B2": (0, 10), "C1": (0, 10)}, "A1"),
    ({"A2": (8, 10), "B1": (4, 10), "B2": (1, 10), "C1": (0, 10)}, "A2"),
    ({"A2": (9, 10), "B1": (6, 10), "B2": (3, 10), "C1": (1, 10)}, "B1"),
    ({"A2": (9, 10), "B1": (7, 10), "B2": (5, 10), "C1": (2, 10)}, "B1+"),  # B2 w połowie: plus
    ({"A2": (10, 10), "B1": (9, 10), "B2": (7, 10), "C1": (3, 10)}, "B2"),
    ({"A2": (10, 10), "B1": (9, 10), "B2": (8, 10), "C1": (7, 10)}, "C1"),
    ({"A2": (10, 10), "B1": (5, 10), "B2": (9, 10), "C1": (9, 10)}, "A2+"),  # luka na B1: poziom nie przeskakuje
])
def test_poziom_cefr(wyniki, oczekiwany):
    assert t.poziom_cefr(wyniki) == oczekiwany


def test_wartosc_na_wykres_rosnie_z_poziomem():
    kolejne = [t.wartosc(p) for p in ["A1", "A2", "A2+", "B1", "B1+", "B2", "B2+", "C1"]]
    assert kolejne == sorted(kolejne) and len(set(kolejne)) == len(kolejne)


def test_nastepny_termin_za_miesiac():
    assert t.nastepny_termin(date(2026, 12, 19)) == date(2027, 1, 18)
    assert t.czy_pora(None, date(2026, 12, 19))
    assert not t.czy_pora(date(2026, 12, 1), date(2026, 12, 19))
    assert t.czy_pora(date(2026, 11, 1), date(2026, 12, 19))


def test_rada_dla_kazdego_poziomu():
    for p in ["A1", "A2", "A2+", "B1", "B1+", "B2", "B2+", "C1"]:
        assert t.rada(p).strip()


# --- baza ---

@pytest.fixture
def con():
    return polacz(":memory:")


def test_zapis_i_historia_testow(con):
    from interview_english.baza import testy_poziomujace, zapisz_test_poziomujacy

    zapisz_test_poziomujacy(con, "B1", 22, 40, '{"A2": [9, 10]}', czas=datetime(2026, 11, 19, 9))
    zapisz_test_poziomujacy(con, "B1+", 25, 40, '{"A2": [10, 10]}', czas=datetime(2026, 12, 19, 9))
    h = testy_poziomujace(con)
    assert list(h["poziom"]) == ["B1", "B1+"]  # od najstarszego: do wykresu
    assert list(h["dobre"]) == [22, 25]


def test_poziom_nauki_z_wyniku_testu():
    from interview_english.poziomujacy import poziom_nauki
    assert poziom_nauki("A1") == "A2"
    assert poziom_nauki("A2+") == "B1"
    assert poziom_nauki("B1") == "B1"
    assert poziom_nauki("B1+") == "B2"
    assert poziom_nauki("C1") == "B2"
