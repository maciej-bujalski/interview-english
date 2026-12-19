import random
from datetime import date

import pandas as pd

from interview_english.fiszki import Karta
from interview_english.materialy import POZIOMY, wczytaj
from interview_english.phrasal import (GRUPY, RODZAJE, TEMATY, grupa, kolejka, odpowiedz_zamiany, opanowane,
                                       opcje_znaczen, rodzaj, sprawdz, zestaw)
from interview_english.quiz import LUKA

DZIS = date(2026, 12, 19)


def test_plik_phrasal_verbs():
    df = wczytaj("phrasal")
    assert len(df) >= 200
    assert df["czasownik"].is_unique
    assert set(df["poziom"]) == set(POZIOMY)
    assert set(df["temat"]) == set(TEMATY)
    assert df[["czasownik", "wzor", "temat", "poziom", "znaczenie", "zdanie", "odpowiedz"]].notna().all().all()
    for w in df.to_dict("records"):
        slowa = w["czasownik"].split()
        assert len(slowa) >= 2 and not w["czasownik"].startswith("to "), w["czasownik"]
        # wzór to ten sam czasownik z miejscem na dopełnienie (sb/sth), np. turn sth off
        assert [s for s in w["wzor"].split() if s not in ("sb", "sth", "sb/sth")] == slowa, w["czasownik"]
        assert w["zdanie"].count(LUKA) == 1, w["czasownik"]
        for odp in w["odpowiedz"].split("/"):
            assert odp.split()[-1] == slowa[-1], (w["czasownik"], odp)  # w luce cały phrasal verb, z partykułą
            assert odp.strip() == odp and odp.islower(), (w["czasownik"], odp)


def test_kazda_glowna_partykula_i_temat_dobrze_obsadzone():
    df = wczytaj("phrasal")
    ile = df["czasownik"].map(grupa).value_counts()
    for g in GRUPY[:-1]:  # bez „inne”
        assert ile.get(g, 0) >= 10, g
    assert (df.groupby("temat").size() >= 40).all()
    assert df["zwykly"].notna().sum() >= 100  # do ćwiczenia „zamień zwykły czasownik”


def test_grupa_po_pierwszej_partykule():
    assert grupa("give up") == "up"
    assert grupa("look forward to") == "inne"
    assert grupa("get on with") == "on"
    assert grupa("look after") == "inne"


def test_rodzaj_z_wzoru():
    assert rodzaj("turn sth off") == "rozdzielny"
    assert rodzaj("let sb down") == "rozdzielny"
    assert rodzaj("look after sb") == "nierozdzielny"
    assert rodzaj("look forward to sth") == "nierozdzielny"
    assert rodzaj("break down") == "bez dopełnienia"
    assert set(RODZAJE) == {"rozdzielny", "nierozdzielny", "bez dopełnienia"}
    assert all(RODZAJE.values())


def test_sprawdz_forma_musi_byc_dokladna():
    assert sprawdz("Called off", "called off")
    assert sprawdz("to call off", "call off")  # bezokolicznik z „to” też jest dobry
    assert sprawdz("came up with", "came up with/come up with")
    assert not sprawdz("call off", "called off")  # zły czas to błąd
    assert not sprawdz("called of", "called off")


DF = pd.DataFrame({
    "czasownik": [f"v{i} up" for i in range(12)],
    "znaczenie": [f"znaczenie {i}" for i in range(10)] + ["znaczenie 0", "znaczenie 1"],
    "poziom": ["B1"] * 12,
})


def test_opcje_znaczen_maja_poprawne_i_rozne():
    opcje = opcje_znaczen(DF, "v3 up", 4, random.Random(1))
    assert len(opcje) == 4
    assert "znaczenie 3" in opcje
    assert len(set(opcje)) == 4
    # dwa phrasal verbs o tym samym znaczeniu nie mogą dać dwóch „poprawnych” odpowiedzi
    assert opcje_znaczen(DF, "v10 up", 4, random.Random(2)).count("znaczenie 0") == 1


def test_zestaw_bez_powtorzen_i_powtarzalny():
    z = zestaw(DF, 10, random.Random(5))
    assert len(z) == 10 and len({w["czasownik"] for w in z}) == 10
    assert zestaw(DF, 10, random.Random(5)) == z
    assert len(zestaw(DF.head(3), 10, random.Random(1))) == 3


def test_kolejka_i_opanowane_na_kartach_z_prefiksem():
    karty = {"phrasal:v5 up": Karta("phrasal:v5 up", 1, 1, 2.5, date(2026, 12, 18)),
             "phrasal:v6 up": Karta("phrasal:v6 up", 4, 30, 2.5, date(2027, 1, 25))}
    k = kolejka(DF, karty, DZIS, nowych=2)
    assert k[0] == "v5 up"
    assert "v6 up" not in k
    assert len(k) == 3
    assert opanowane(DF, karty) == 1


ZAIMKI = {"it", "them", "him", "me", "us", "you"}


def test_rozdzielne_bez_zaimka_po_luce():
    """Przy rozdzielnych zaimek musi stać w środku (turn it off), więc zdanie „turn off it” byłoby błędne."""
    df = wczytaj("phrasal")
    for w in df.to_dict("records"):
        po_luce = w["zdanie"].split(LUKA)[1].split()
        if rodzaj(w["wzor"]) == "rozdzielny" and po_luce:
            slowo = po_luce[0].strip(".,!?").lower()
            assert slowo not in ZAIMKI, w["czasownik"]
            # „her” bywa dzierżawcze (set up her company), zaimkiem jest dopiero na końcu zdania lub przed przecinkiem
            assert not (slowo == "her" and (len(po_luce) == 1 or po_luce[0] != slowo)), w["czasownik"]


def test_zamiana_przyjmuje_kazdy_phrasal_o_tym_samym_zwyklym_czasowniku():
    df = pd.DataFrame({"czasownik": ["give back", "come back", "call off"], "zwykly": ["return", "return", "cancel"]})
    assert set(odpowiedz_zamiany(df, "return").split("/")) == {"give back", "come back"}
    assert odpowiedz_zamiany(df, "cancel") == "call off"
    assert sprawdz("to come back", odpowiedz_zamiany(df, "return"))
