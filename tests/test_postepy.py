from datetime import date

from interview_english.fiszki import Karta
from interview_english.postepy import wczytaj, zapisz


def test_zapis_i_odczyt(tmp_path):
    plik = tmp_path / "postepy.json"
    karty = {"query": Karta("query", 2, 6, 2.36, date(2026, 12, 24))}
    zapisz(karty, plik)
    assert wczytaj(plik) == karty


def test_brak_pliku_to_pusty_stan(tmp_path):
    assert wczytaj(tmp_path / "nie_ma.json") == {}
