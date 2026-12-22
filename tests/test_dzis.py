import random
from datetime import date

import pandas as pd

from interview_english.dzis import Zadanie  # noqa: F401
from interview_english.dzis import (ODZNAKI, XP_ZA_DOBRA, XP_ZA_LEKCJE, odznaki, poziom_gracza, temat_dnia,
                                    uloz_lekcje, xp_za_lekcje)
from interview_english.fiszki import Karta

DZIS = date(2026, 12, 19)

SLOWKA = pd.DataFrame({
    "slowo": [f"w{i}" for i in range(10)] + ["to give up", "to look for"],
    "tlumaczenie": [f"s{i}" for i in range(10)] + ["poddawać się", "szukać"],
    "przyklad": [f"I like w{i}." for i in range(10)] + ["Never give up.", "I am looking for a job."],
    "kategoria": ["praca"] * 12, "poziom": ["B1"] * 12, "rozdzial": ["O1"] * 10 + ["O10"] * 2,
})
GRAMATYKA = pd.DataFrame({
    "temat": ["Past Simple"] * 4 + ["Passive"] * 4 + ["Słowotwórstwo"] * 2,
    "poziom": ["A2"] * 10,
    "zdanie": [f"zdanie {i} ____." for i in range(10)],
    "odpowiedz": [f"o{i}" for i in range(10)],
    "podpowiedz": [""] * 8 + ["DECIDE", "IMPROVE"],
})
ZDANIA = pd.DataFrame({"pl": [f"pl{i}" for i in range(5)], "en": [f"en{i}" for i in range(5)],
                       "kategoria": ["rozmowa"] * 5, "poziom": ["B1"] * 5})


def test_poziom_gracza_kazdy_kolejny_wymaga_wiecej_xp():
    assert poziom_gracza(0) == (1, 0, 100)
    assert poziom_gracza(99) == (1, 99, 100)
    assert poziom_gracza(100) == (2, 0, 150)
    assert poziom_gracza(120) == (2, 20, 150)
    assert poziom_gracza(250) == (3, 0, 200)


def test_temat_dnia_najpierw_nowy_potem_najslabszy():
    tematy = ["Past Simple", "Passive", "Articles"]
    assert temat_dnia(tematy, {"Past Simple": (5, 5)}) == "Passive"
    assert temat_dnia(tematy, {"Past Simple": (9, 10), "Passive": (3, 10), "Articles": (5, 10)}) == "Passive"
    assert temat_dnia([], {}) is None


def test_lekcja_ma_wszystkie_rodzaje_zadan():
    lekcja = uloz_lekcje(SLOWKA, GRAMATYKA, ZDANIA, {}, DZIS, {}, random.Random(1))
    rodzaje = [z.rodzaj for z in lekcja]
    assert rodzaje.count("slowko") == 5
    assert rodzaje.count("gramatyka") == 3
    assert rodzaje.count("zdanie") == 3
    assert rodzaje.count("slowotworstwo") == 1
    assert rodzaje.count("phrasal") == 1
    gram = [z for z in lekcja if z.rodzaj == "gramatyka"]
    assert len({z.temat for z in gram}) == 1 and gram[0].temat != "Słowotwórstwo"
    slowo = next(z for z in lekcja if z.rodzaj == "slowotworstwo")
    assert slowo.podpowiedz in {"DECIDE", "IMPROVE"}  # słowo-klucz jak w B2 First
    phrasal = next(z for z in lekcja if z.rodzaj == "phrasal")
    assert phrasal.odpowiedz in {"to give up", "to look for"}
    assert all(z.odpowiedz != phrasal.odpowiedz for z in lekcja if z.rodzaj == "slowko")


def test_najpierw_zalegle_powtorki_slowek():
    karty = {"w7": Karta("w7", 1, 1, 2.5, date(2026, 12, 18)), "w8": Karta("w8", 1, 6, 2.5, date(2026, 12, 30))}
    lekcja = uloz_lekcje(SLOWKA, GRAMATYKA, ZDANIA, karty, DZIS, {}, random.Random(2))
    slowka = [z.odpowiedz for z in lekcja if z.rodzaj == "slowko"]
    assert slowka[0] == "w7"  # zaległa powtórka pierwsza
    assert "w8" not in slowka  # jeszcze nie jej termin


def test_xp_za_lekcje():
    assert xp_za_lekcje(0, 13) == XP_ZA_LEKCJE
    assert xp_za_lekcje(10, 13) == 10 * XP_ZA_DOBRA + XP_ZA_LEKCJE
    assert xp_za_lekcje(13, 13) == 13 * XP_ZA_DOBRA + 2 * XP_ZA_LEKCJE  # bez błędów: podwójna premia


def test_odznaki():
    wynik = odznaki(seria=7, opanowane=5, xp=1200, lekcje=1)
    zdobyte = {o.nazwa for o in wynik if o.zdobyta}
    assert "Tydzień z rzędu" in zdobyte and "Pierwsza lekcja" in zdobyte and "1000 XP" in zdobyte
    assert "100 słówek" not in zdobyte
    assert len(wynik) == len(ODZNAKI)
    assert all(o.opis for o in wynik)


def test_opis_lekcji_tylko_z_dostepnymi_zadaniami():
    from interview_english.dzis import opis_lekcji

    lekcja = uloz_lekcje(SLOWKA, GRAMATYKA, ZDANIA, {}, DZIS, {}, random.Random(1))
    opis = opis_lekcji(lekcja)
    assert "5 słówek" in opis and "1 zadanie ze słowotwórstwa" in opis
    bez = uloz_lekcje(SLOWKA, GRAMATYKA[GRAMATYKA["temat"] != "Słowotwórstwo"], ZDANIA, {}, DZIS, {}, random.Random(1))
    assert "słowotwórstwa" not in opis_lekcji(bez)


def test_slowotworstwo_z_rodzin_slow_gdy_podane():
    rodziny = pd.DataFrame({"haslo": ["DECIDE", "HAPPY"], "zdanie": ["We made a ____.", "Money can't buy ____."],
                            "odpowiedz": ["decision", "happiness"], "czesc": ["rzeczownik", "rzeczownik"]})
    bez = GRAMATYKA[GRAMATYKA["temat"] != "Słowotwórstwo"]
    lekcja = uloz_lekcje(SLOWKA, bez, ZDANIA, {}, DZIS, {}, random.Random(4), rodziny=rodziny)
    z = next(z for z in lekcja if z.rodzaj == "slowotworstwo")
    assert (z.podpowiedz, z.odpowiedz) in {("DECIDE", "decision"), ("HAPPY", "happiness")}


def test_phrasal_z_osobnego_pliku_jako_zdanie_z_luka():
    phrasal = pd.DataFrame({"czasownik": ["call off", "put off"], "znaczenie": ["odwołać", "odłożyć"],
                            "wzor": ["call sth off", "put sth off"],
                            "zdanie": ["They ____ the meeting.", "Don't ____ your homework."],
                            "odpowiedz": ["called off", "put off"]})
    lekcja = uloz_lekcje(SLOWKA, GRAMATYKA, ZDANIA, {}, DZIS, {}, random.Random(4), phrasal=phrasal)
    z = [z for z in lekcja if z.rodzaj == "phrasal"]
    assert len(z) == 1
    assert (z[0].tresc, z[0].odpowiedz, z[0].podpowiedz) in {
        ("They ____ the meeting.", "called off", "odwołać"), ("Don't ____ your homework.", "put off", "odłożyć")}
    assert z[0].temat in {"call off", "put off"}  # klucz karty SM-2


def test_dluzsza_lekcja_ma_wiecej_zadan():
    karty = {}
    krotka = uloz_lekcje(SLOWKA, GRAMATYKA, ZDANIA, karty, DZIS, {}, random.Random(1))
    dluga = uloz_lekcje(SLOWKA, GRAMATYKA, ZDANIA, karty, DZIS, {}, random.Random(1), mnoznik=2)
    assert len(dluga) > len(krotka)
    assert sum(z.rodzaj == "slowko" for z in dluga) == 2 * sum(z.rodzaj == "slowko" for z in krotka)


def test_lekcja_ma_tez_slowka_w_druga_strone():
    zadania = uloz_lekcje(SLOWKA, GRAMATYKA, ZDANIA, {}, DZIS, {}, random.Random(3), mnoznik=2)
    en_pl = [z for z in zadania if z.rodzaj == "slowko_en"]
    assert en_pl
    for z in en_pl:  # treść po angielsku, odpowiedź to polskie tłumaczenie
        w = SLOWKA.set_index("slowo").loc[z.tresc]
        assert z.odpowiedz == w["tlumaczenie"]


def test_nowe_slowka_najpierw_z_mojego_poziomu():
    slowka = SLOWKA.assign(poziom=["A2"] * 6 + ["B2"] * 6)
    zadania = uloz_lekcje(slowka, GRAMATYKA, ZDANIA, {}, DZIS, {}, random.Random(5), poziom="B2")
    nowe = [z.temat for z in zadania if z.rodzaj == "slowko"]
    poziomy = slowka.set_index("slowo").loc[nowe, "poziom"]
    assert (poziomy == "B2").all()


def test_zle_zadanie_wraca_na_koncu_az_do_dobrej_odpowiedzi():
    from interview_english.dzis import kolejka_poprawek

    poprawki = kolejka_poprawek([], 3, dobra=False)
    poprawki = kolejka_poprawek(poprawki, 7, dobra=False)
    assert poprawki == [3, 7]
    poprawki = kolejka_poprawek(poprawki, 3, dobra=False)  # znowu źle: idzie na koniec kolejki
    assert poprawki == [7, 3]
    assert kolejka_poprawek(poprawki, 7, dobra=True) == [3]


def test_dobra_odpowiedz_nie_dodaje_poprawki():
    from interview_english.dzis import kolejka_poprawek

    assert kolejka_poprawek([], 3, dobra=True) == []


def test_opis_lekcji_ma_poprawna_odmiane():
    from interview_english.dzis import Zadanie, opis_lekcji

    z = [Zadanie("slowotworstwo", "a", "b")] * 2 + [Zadanie("phrasal", "a", "b")] * 2
    assert "2 zadania ze słowotwórstwa i 2 phrasal verbs" in opis_lekcji(z)
    z = [Zadanie("gramatyka", "a", "b")] * 6 + [Zadanie("zdanie", "a", "b")]
    assert opis_lekcji(z).startswith("6 zdań z gramatyki z jednego tematu i 1 zdanie do powiedzenia na głos")


def test_nowe_slowka_sa_pokazane_przed_pytaniem_po_piec():
    from interview_english.dzis import do_poznania

    zadania = [Zadanie("slowko", f"pl{i}", f"en{i}", temat=f"en{i}") for i in range(8)] + [Zadanie("gramatyka", "x", "y", temat="Passive")]
    nowe = {f"en{i}" for i in range(1, 8)}
    assert do_poznania(zadania, 0, nowe, set()) == []  # powtórka: od razu pytanie
    pierwsze = do_poznania(zadania, 1, nowe, set())
    assert [z.temat for z in pierwsze] == ["en1", "en2", "en3", "en4", "en5"]
    assert do_poznania(zadania, 2, nowe, {z.temat for z in pierwsze}) == []
    assert [z.temat for z in do_poznania(zadania, 6, nowe, {z.temat for z in pierwsze})] == ["en6", "en7"]
    assert do_poznania(zadania, 8, nowe, nowe) == [] and do_poznania(zadania, 9, nowe, nowe) == []
