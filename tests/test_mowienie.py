from datetime import datetime

import pytest

from interview_english import mowienie as m
from interview_english.baza import polacz
from interview_english.pisanie import liczba_slow


# --- dane ---

def test_zadania_unikalne_id_i_liczebnosc():
    d = m.wczytaj()
    ids = [z["id"] for rodzaj in m.RODZAJE for z in d[rodzaj]]
    assert len(ids) == len(set(ids))
    assert len(d["monologi"]) >= 10
    assert sum(z["part"] == 1 for z in d["pytania"]) >= 15
    assert sum(z["part"] == 4 for z in d["pytania"]) >= 15
    assert len(d["praca"]) >= 8


def test_monologi_maja_dwie_sytuacje_pytanie_i_wzor_z_porownaniem_i_spekulacja():
    for z in m.wczytaj()["monologi"]:
        assert z["tytul"].strip() and z["sytuacja_a"].strip() and z["sytuacja_b"].strip(), z["id"]
        assert z["pytanie"].endswith("?"), z["id"]
        assert 100 <= liczba_slow(z["wzor"]) <= 170, (z["id"], liczba_slow(z["wzor"]))
        assert m.porownania(z["wzor"]) and m.spekulacje(z["wzor"]), z["id"]
        niespelnione = [k.nazwa for k in m.analiza(z["wzor"], 60.0, "monolog").lista if not k.ok]
        assert not niespelnione, (z["id"], niespelnione)  # wzór powiedziany w minutę przechodzi całą listę


def test_pytania_i_praca_maja_wzory_odpowiedniej_dlugosci():
    d = m.wczytaj()
    for z in d["pytania"]:
        assert z["part"] in (1, 4) and z["pytanie"].endswith("?"), z["id"]
        assert 20 <= liczba_slow(z["wzor"]) <= 90, (z["id"], liczba_slow(z["wzor"]))
    for z in d["praca"]:
        assert z["polecenie"].strip() and z["wskazowki"].strip(), z["id"]
        assert 90 <= liczba_slow(z["wzor"]) <= 220, (z["id"], liczba_slow(z["wzor"]))
        assert len(m.laczniki_mowione(z["wzor"])) >= 3, z["id"]


# --- analiza ---

def test_ocena_tempa():
    assert "wolno" in m.ocena_tempa(70).lower()
    assert m.ocena_tempa(125) != m.ocena_tempa(70)
    assert "szybko" in m.ocena_tempa(175).lower()


def test_laczniki_mowione_lacza_pisemne_i_typowe_dla_mowy():
    t = "Well, to be honest I prefer the first one. However, the second one looks more fun. Actually, I mean it."
    assert m.laczniki_mowione(t) == ["well", "to be honest", "however", "actually", "i mean"]
    assert m.laczniki_mowione("It is social as well.") == []  # „as well” to nie łącznik „well”


def test_porownania_i_spekulacje():
    assert m.porownania("In the first picture they work, whereas in the second they relax. Both look happy.")
    assert m.spekulacje("They might be tired. It looks as if they are on holiday. Perhaps they are friends.") == [
        "might", "it looks as if", "perhaps"]
    assert m.porownania("They work.") == [] and m.spekulacje("They work.") == []


def test_wypelniacze():
    # like liczy się jako wypełniacz tylko po przecinku (", like the job"); „I like” i „would like” to czasownik
    assert m.wypelniacze("Um, I like, you know, like the job, er, sort of") == {"um": 1, "like": 1, "you know": 1,
                                                                                "er": 1, "sort of": 1}
    assert m.wypelniacze("I would like to work") == {}


def test_analiza_monologu_dobra_i_slaba():
    tekst = ("Both pictures show people at work. In the first one they are in an office, whereas in the second "
             "they are probably working from home. They might feel more relaxed at home. However, it can be lonely.")
    a = m.analiza(tekst, 60.0, "monolog")
    assert a.slowa == liczba_slow(tekst) and a.tempo == round(a.slowa / 60 * 60)
    nazwy = {k.nazwa: k.ok for k in a.lista}
    assert nazwy["Porównanie"] and nazwy["Spekulacja"] and nazwy["Czas"]
    slaba = m.analiza("Office. Home.", 12.0, "monolog")
    nazwy = {k.nazwa: k.ok for k in slaba.lista}
    assert not nazwy["Czas"] and not nazwy["Porównanie"] and not nazwy["Łączniki"]


def test_analiza_bez_czasu_gdy_tekst_wpisany():
    a = m.analiza("I live in a flat in Warsaw. Actually, I really like it, because it is close to work.", None, "pytanie")
    assert a.tempo is None
    assert "Czas" not in {k.nazwa for k in a.lista}
    assert {k.nazwa for k in a.lista} >= {"Długość", "Łączniki"}


def test_xp_za_wypowiedz_rosnie_z_dlugoscia_i_ma_limit():
    assert m.xp_za_wypowiedz(0) == m.XP_ZA_WYPOWIEDZ
    assert m.xp_za_wypowiedz(50) > m.xp_za_wypowiedz(10)
    assert m.xp_za_wypowiedz(10_000) == m.XP_ZA_WYPOWIEDZ + m.XP_MAKS_ZA_SLOWA


def test_czas_slownie():
    assert m.czas_slownie(48.4) == "0:48"
    assert m.czas_slownie(75) == "1:15"


# --- baza ---

@pytest.fixture
def con():
    return polacz(":memory:")


def test_wypowiedzi_zapis_i_historia(con):
    from interview_english.baza import wypowiedzi, zapisz_wypowiedz

    zapisz_wypowiedz(con, "monolog", "M-01", "first try", 40.0, 2, czas=datetime(2026, 12, 19, 9))
    zapisz_wypowiedz(con, "pytanie", "Q1-01", "typed answer", None, 2, czas=datetime(2026, 12, 19, 10))
    h = wypowiedzi(con)
    assert list(h["zadanie"]) == ["Q1-01", "M-01"]
    assert h["sekundy"].isna().tolist() == [True, False]


def test_podswietlenie_wypowiedzi_zaznacza_tez_laczniki_mowy():
    h = m.podswietl("Actually, I think so. However, to be honest...")
    assert "<mark>Actually</mark>" in h and "<mark>However</mark>" in h and "<mark>to be honest</mark>" in h
