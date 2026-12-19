from datetime import date, datetime

import pytest

from interview_english.baza import historia, polacz, wczytaj_karty, zapisz_karte, zapisz_odpowiedz
from interview_english.fiszki import Karta


@pytest.fixture
def con():
    return polacz(":memory:")


def test_karta_zapis_odczyt_i_nadpisanie(con):
    zapisz_karte(con, Karta("query", 1, 1, 2.5, date(2026, 12, 19)))
    zapisz_karte(con, Karta("query", 2, 6, 2.36, date(2026, 12, 25)))
    assert wczytaj_karty(con) == {"query": Karta("query", 2, 6, 2.36, date(2026, 12, 25))}


def test_pusta_baza(con):
    assert wczytaj_karty(con) == {}
    assert historia(con).empty


def test_historia_odpowiedzi(con):
    zapisz_odpowiedz(con, "query", "fiszki", True, ocena=4, czas=datetime(2026, 12, 18, 20, 0))
    zapisz_odpowiedz(con, "index", "luki", False, czas=datetime(2026, 12, 18, 20, 1))
    h = historia(con)
    assert list(h["slowo"]) == ["query", "index"]
    assert list(h["dobra"]) == [True, False]
    assert h["ocena"].isna().tolist() == [False, True]


def test_moje_odpowiedzi_ostatnia_wersja_wygrywa(con):
    from interview_english.baza import moje_odpowiedzi, zapisz_moja

    zapisz_moja(con, "Tell me about yourself.", "v1", czas=datetime(2026, 12, 18, 9))
    zapisz_moja(con, "Tell me about yourself.", "v2", czas=datetime(2026, 12, 18, 10))
    zapisz_moja(con, "Why us?", "bo tak", czas=datetime(2026, 12, 18, 11))
    assert moje_odpowiedzi(con) == {"Tell me about yourself.": "v2", "Why us?": "bo tak"}


def test_wyniki_testow(con):
    from interview_english.baza import wyniki, zapisz_wynik

    zapisz_wynik(con, "rozdzial", "T2", 7, 10, czas=datetime(2026, 12, 18, 9))
    zapisz_wynik(con, "rozdzial", "T2", 9, 10, czas=datetime(2026, 12, 19, 9))
    zapisz_wynik(con, "egzamin", "B1", 16, 20, czas=datetime(2026, 12, 19, 10))
    w = wyniki(con)
    assert len(w) == 3 and w.iloc[0]["zakres"] == "B1"  # najnowsze pierwsze
    from interview_english.baza import najlepsze

    assert najlepsze(con, "rozdzial") == {"T2": 0.9}


def test_kursor_sesji_widzi_tabele(tmp_path):
    from interview_english.baza import kursor

    glowne = polacz(tmp_path / "x.duckdb")
    k = kursor(glowne)
    assert wczytaj_karty(k) == {}


def test_xp_suma_dzien_i_lekcje(con):
    from interview_english.baza import liczba_lekcji, suma_xp, xp_dnia, zapisz_xp

    assert suma_xp(con) == 0 and xp_dnia(con, date(2026, 12, 19)) == 0
    zapisz_xp(con, "lekcja", 120, czas=datetime(2026, 12, 18, 21, 0))
    zapisz_xp(con, "lekcja", 80, czas=datetime(2026, 12, 19, 8, 0))
    zapisz_xp(con, "quiz", 10, czas=datetime(2026, 12, 19, 9, 0))
    assert suma_xp(con) == 210
    assert xp_dnia(con, date(2026, 12, 19)) == 90
    assert liczba_lekcji(con) == 2


def test_kursor_dotwarza_nowe_tabele_na_starym_polaczeniu(tmp_path):
    # w chmurze połączenie żyje dłużej niż wersja kodu: po wdrożeniu nowa tabela musi powstać przy nowej sesji
    import duckdb

    from interview_english.baza import kursor, suma_xp

    stare = duckdb.connect(str(tmp_path / "stara.duckdb"))
    stare.execute("CREATE TABLE karty (slowo VARCHAR PRIMARY KEY, powtorzenia INTEGER, interwal INTEGER, latwosc DOUBLE, termin DATE)")
    assert suma_xp(kursor(stare)) == 0
