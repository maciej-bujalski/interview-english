from datetime import date, datetime

import pytest

from interview_english.baza import polacz, zapisz_odpowiedz
from interview_english.statystyki import dzienne, nowe_dzisiaj, oznacz, podsumowanie, seria, slabe

DZIS = date(2026, 12, 18)


@pytest.fixture
def con():
    con = polacz(":memory:")
    wpisy = [
        (datetime(2026, 12, 15, 9), "query", "fiszki", True),
        (datetime(2026, 12, 16, 9), "query", "fiszki", True),
        (datetime(2026, 12, 17, 9), "index", "pl_en", False),
        (datetime(2026, 12, 17, 9, 5), "index", "luki", False),
        (datetime(2026, 12, 18, 8), "index", "fiszki", True),
        (datetime(2026, 12, 18, 8, 1), "KPI", "fiszki", True),
        (datetime(2026, 12, 18, 8, 2), "zdania:Hi", "zdania", False),
    ]
    for czas, slowo, tryb, dobra in wpisy:
        zapisz_odpowiedz(con, slowo, tryb, dobra, czas=czas)
    return con


def test_seria_liczy_dni_pod_rzad_do_dzis(con):
    assert seria(con, DZIS) == 4  # 15, 16, 17, 18


def test_seria_gdy_dzis_jeszcze_nic_liczy_do_wczoraj(con):
    assert seria(con, date(2026, 12, 19)) == 4
    assert seria(con, date(2026, 12, 21)) == 0


def test_nowe_dzisiaj_liczy_pierwsze_odpowiedzi_w_trybie(con):
    assert nowe_dzisiaj(con, "fiszki", DZIS) == 2  # KPI i index (index wcześniej tylko w quizie)
    assert nowe_dzisiaj(con, "fiszki", date(2026, 12, 16)) == 0  # query było już 15.
    assert nowe_dzisiaj(con, "zdania", DZIS) == 1


def test_slabe_slowa(con):
    s = slabe(con, ile=5)
    assert s.iloc[0]["slowo"] == "index"
    assert s.iloc[0]["bledy"] == 2


def test_dzienne_i_podsumowanie(con):
    d = dzienne(con, DZIS, dni=7)
    assert len(d) == 7 and d["odpowiedzi"].sum() == 7
    p = podsumowanie(con, DZIS)
    assert p["dzis"] == 3 and p["seria"] == 4
    assert p["skutecznosc_7d"] == pytest.approx(4 / 7)


def test_wyniki_gramatyki():
    from interview_english.statystyki import wyniki_gramatyki

    con = polacz(":memory:")
    for dobra in (True, True, False):
        zapisz_odpowiedz(con, "gramatyka:Passive", "gramatyka", dobra)
    assert wyniki_gramatyki(con) == {"Passive": (2, 3)}


def test_moje_bledy_wszystkie_rodzaje_najpierw_jeszcze_nie_poprawione():
    from interview_english.statystyki import moje_bledy

    c = polacz(":memory:")
    for czas, slowo, dobra in [(datetime(2026, 12, 10), "query", False), (datetime(2026, 12, 11), "query", True),
                               (datetime(2026, 12, 12), "phrasal:give up", False),
                               (datetime(2026, 12, 13), "slowotw:DECIDE", False),
                               (datetime(2026, 12, 14), "slowotw:DECIDE", False),
                               (datetime(2026, 12, 14), "deploy", True),
                               (datetime(2026, 10, 1), "stare", False)]:
        zapisz_odpowiedz(c, slowo, "x", dobra, czas=czas)
    b = moje_bledy(c, DZIS, dni=30)
    assert list(b["slowo"]) == ["slowotw:DECIDE", "phrasal:give up", "query"]
    assert list(b["poprawione"]) == [False, False, True]
    assert list(b["bledy"]) == [2, 1, 1]


def test_nowe_dzisiaj_liczone_tylko_dla_kluczy_tej_talii():
    from interview_english.statystyki import nowe_dzisiaj_z

    c = polacz(":memory:")
    zapisz_odpowiedz(c, "query", "fiszki", True, czas=datetime(2026, 12, 18, 8))
    zapisz_odpowiedz(c, "family", "fiszki", True, czas=datetime(2026, 12, 18, 9))
    zapisz_odpowiedz(c, "join", "fiszki", True, czas=datetime(2026, 12, 17, 9))
    zapisz_odpowiedz(c, "join", "fiszki", True, czas=datetime(2026, 12, 18, 9))
    assert nowe_dzisiaj_z(c, ["query", "join", "table"], DZIS) == 1
    assert nowe_dzisiaj_z(c, [], DZIS) == 0


def test_stan_kluczy_ostatnia_odpowiedz_decyduje():
    from interview_english.statystyki import stan_kluczy

    c = polacz(":memory:")
    for czas, k, d in [(datetime(2026, 12, 1), "a", False), (datetime(2026, 12, 2), "a", True),
                       (datetime(2026, 12, 3), "b", True), (datetime(2026, 12, 4), "b", False),
                       (datetime(2026, 12, 5), "z", True)]:
        zapisz_odpowiedz(c, k, "x", d, czas=czas)
    s = stan_kluczy(c, ["a", "b", "c"]).set_index("slowo")
    assert list(s.index) == ["b", "a"]  # do poprawy najpierw; "c" nieruszane, "z" spoza listy
    assert bool(s.loc["a", "ostatnia_dobra"]) and not bool(s.loc["b", "ostatnia_dobra"])
    assert s.loc["a", "dobre"] == 1 and s.loc["a", "bledy"] == 1


def test_nowe_dzisiaj_z_tylko_z_tej_zakladki():
    from interview_english.statystyki import nowe_dzisiaj_z

    c = polacz(":memory:")
    zapisz_odpowiedz(c, "query", "kurs_slowka", True, czas=datetime(2026, 12, 18, 8))
    zapisz_odpowiedz(c, "join", "slowka", True, czas=datetime(2026, 12, 18, 9))
    assert nowe_dzisiaj_z(c, ["query", "join"], DZIS, tryb="slowka") == 1
    assert nowe_dzisiaj_z(c, ["query", "join"], DZIS) == 2


def test_oznacz_pamietam_usuwa_z_bledow_i_przenosi_do_nauczonych():
    from interview_english.statystyki import moje_bledy, oznacz, stan_kluczy

    c = polacz(":memory:")
    zapisz_odpowiedz(c, "child", "kurs", False, czas=datetime(2026, 12, 14))
    zapisz_odpowiedz(c, "deploy", "kurs", True, czas=datetime(2026, 12, 14))
    oznacz(c, ["child"], pamietam=True, czas=datetime(2026, 12, 15))
    assert "child" not in set(moje_bledy(c, DZIS, dni=30)["slowo"])
    s = stan_kluczy(c, ["child", "deploy"]).set_index("slowo")
    assert bool(s.loc["child", "ostatnia_dobra"]) and s.loc["child", "bledy"] == 1 and s.loc["child", "dobre"] == 0
    oznacz(c, ["deploy"], pamietam=False, czas=datetime(2026, 12, 15))
    s = stan_kluczy(c, ["deploy"]).set_index("slowo")
    assert not bool(s.loc["deploy", "ostatnia_dobra"]) and s.loc["deploy", "bledy"] == 0


def test_przebiegi_zapis_i_odczyt():
    from interview_english.statystyki import przebiegi, zapisz_przebieg

    c = polacz(":memory:")
    hist = [{"rodzaj": "Gramatyka", "zadanie": "I ____ here.", "wpisane": "am", "poprawnie": "I am here.",
             "dobra": True, "tlumaczenie": "Jestem tu."}]
    zapisz_przebieg(c, "Lekcja dnia", "Średnia", hist, czas=datetime(2026, 12, 14, 10))
    zapisz_przebieg(c, "Test rozdziału", "O1", [], czas=datetime(2026, 12, 15, 10))
    p = przebiegi(c)
    assert [x["rodzaj"] for x in p] == ["Test rozdziału", "Lekcja dnia"]
    assert p[1]["zadania"] == hist and p[1]["dobre"] == 1 and p[1]["wszystkie"] == 1


def test_oznacz_pamietam_ustawia_karte_jako_nauczona(tmp_path):
    from interview_english.baza import polacz, wczytaj_karty, zapisz_karte
    from interview_english.fiszki import Karta
    con = polacz(tmp_path / "t.duckdb")
    zapisz_karte(con, Karta("relative", 0, 1, 2.5, date(2026, 12, 19)))
    oznacz(con, ["relative", "engaged"], pamietam=True, czas=datetime(2026, 12, 20, 10))
    karty = wczytaj_karty(con)
    assert karty["relative"].interwal >= 21 and karty["engaged"].interwal >= 21
    oznacz(con, ["relative"], pamietam=False, czas=datetime(2026, 12, 20, 11))
    assert wczytaj_karty(con)["relative"].termin <= date(2026, 12, 20)


def test_polacz_przenosi_dobrze_zrobione_karty_do_nauczonych(tmp_path):
    from interview_english.baza import polacz, wczytaj_karty, zapisz_karte, zapisz_odpowiedz
    from interview_english.fiszki import Karta
    sciezka = tmp_path / "t.duckdb"
    con = polacz(sciezka)
    zapisz_karte(con, Karta("far", 1, 1, 2.5, date(2026, 12, 19)))
    zapisz_karte(con, Karta("near", 0, 1, 2.5, date(2026, 12, 19)))
    zapisz_odpowiedz(con, "far", "fiszki", True, 4)
    zapisz_odpowiedz(con, "near", "fiszki", False, 1)
    con.close()
    karty = wczytaj_karty(polacz(sciezka))
    assert karty["far"].interwal >= 21 and karty["near"].interwal == 1


def test_zrobione_dzis_wedlug_sekcji():
    from interview_english.baza import zapisz_wynik, zapisz_xp
    from interview_english.statystyki import zrobione_dzis

    c = polacz(":memory:")
    dzien, wczoraj = date(2026, 12, 22), datetime(2026, 12, 21, 12)
    assert zrobione_dzis(c, dzien) == set()
    zapisz_xp(c, "lekcja", 100, czas=datetime(2026, 12, 22, 9))
    zapisz_xp(c, "podrecznik", 50, czas=wczoraj)
    zapisz_odpowiedz(c, "rozmowa:Tell me", "rozmowa", True, czas=datetime(2026, 12, 22, 10))
    zapisz_wynik(c, "czytanie", "t1", 3, 4, czas=datetime(2026, 12, 22, 11))
    assert zrobione_dzis(c, dzien) == {"Dziś", "Rozmowa", "Czytanie"}
