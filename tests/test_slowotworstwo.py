import random
from datetime import date

import pandas as pd

from interview_english.fiszki import Karta
from interview_english.materialy import POZIOMY, wczytaj
from interview_english.quiz import LUKA
from interview_english.slowotworstwo import (CZESCI, PORADY, formy, kolejka, opanowane, sprawdz, zasada, zestaw)

DZIS = date(2026, 12, 19)


def test_plik_rodzin_slow():
    df = wczytaj("rodziny")
    assert len(df) >= 150
    assert df["haslo"].is_unique
    assert set(df["poziom"]) == set(POZIOMY)
    assert (df.groupby("poziom").size() >= 30).all()
    assert df[["haslo", "poziom", "znaczenie", "zdanie", "odpowiedz", "czesc"]].notna().all().all()
    assert set(df["czesc"]) <= set(CZESCI)
    for w in df.to_dict("records"):
        f = formy(w)
        wszystkie = {s for lista in f.values() for s in lista}
        assert w["haslo"].isupper(), w["haslo"]
        assert w["haslo"].lower() in wszystkie, w["haslo"]  # słowo-klucz należy do rodziny
        assert w["zdanie"].count(LUKA) == 1, w["zdanie"]
        for odp in w["odpowiedz"].split("/"):
            assert odp in f[w["czesc"]], (w["haslo"], odp)  # odpowiedź jest w kolumnie podanej części mowy
            assert odp != w["haslo"].lower(), w["haslo"]  # trzeba coś przekształcić


def test_plik_afiksow():
    df = wczytaj("afiksy")
    assert len(df) >= 30
    assert set(df["typ"]) == {"przedrostek", "przyrostek"}
    assert df[["afiks", "typ", "tworzy", "zasada", "przyklady"]].notna().all().all()
    for w in df.itertuples():
        assert w.afiks.endswith("-") if w.typ == "przedrostek" else w.afiks.startswith("-"), w.afiks


def test_formy_rozdzielaja_warianty_i_pomijaja_puste():
    w = {"czasownik": "employ", "rzeczownik": "employment/employer/employee", "przymiotnik": "employed",
         "przyslowek": None, "przeciwienstwo": "unemployed/unemployment"}
    f = formy(w)
    assert f["rzeczownik"] == ["employment", "employer", "employee"]
    assert f["przyslowek"] == []
    assert f["przeciwienstwo"] == ["unemployed", "unemployment"]


def test_sprawdz_wymaga_dokladnej_pisowni_ale_nie_wielkich_liter():
    assert sprawdz("Unfortunately", "unfortunately")
    assert sprawdz(" decision ", "decision")
    assert sprawdz("intense", "intensive/intense")
    assert not sprawdz("desicion", "decision")  # w słowotwórstwie pisownia się liczy
    assert not sprawdz("decide", "decision")


def test_zasada_dobiera_afiks_do_odpowiedzi():
    afiksy = wczytaj("afiksy")
    assert zasada("unreliable", "przeciwienstwo", afiksy)["afiks"] == "un-"
    assert zasada("illegal", "przeciwienstwo", afiksy)["afiks"] == "il-"
    assert zasada("improvement", "rzeczownik", afiksy)["afiks"] == "-ment"
    assert zasada("happiness", "rzeczownik", afiksy)["afiks"] == "-ness"
    assert zasada("carefully", "przyslowek", afiksy)["afiks"] == "-ly"
    assert zasada("xyz", "rzeczownik", afiksy) is None


def test_porady_dla_kazdej_czesci_mowy():
    assert set(PORADY) == set(CZESCI)
    assert all(PORADY.values())


RODZINY = pd.DataFrame({
    "haslo": [f"W{i}" for i in range(12)], "poziom": ["B1"] * 12, "zdanie": [f"zdanie {i} {LUKA}." for i in range(12)],
    "odpowiedz": [f"x{i}" for i in range(12)], "czesc": ["rzeczownik"] * 12,
})


def test_zestaw_jak_b2_first_bez_powtorzen():
    z = zestaw(RODZINY, 8, random.Random(3))
    assert len(z) == 8
    assert len({w["haslo"] for w in z}) == 8
    assert zestaw(RODZINY, 8, random.Random(3)) == z  # to samo ziarno, ten sam zestaw
    assert len(zestaw(RODZINY.head(3), 8, random.Random(1))) == 3


def test_kolejka_najpierw_zalegle_potem_nowe_do_limitu():
    karty = {"slowotw:W5": Karta("slowotw:W5", 1, 1, 2.5, date(2026, 12, 18)),
             "slowotw:W6": Karta("slowotw:W6", 2, 6, 2.5, date(2026, 12, 25))}
    k = kolejka(RODZINY, karty, DZIS, nowych=3)
    assert k[0] == "W5"  # zaległa powtórka pierwsza
    assert "W6" not in k  # jeszcze nie jej termin
    assert len(k) == 4  # 1 zaległa + 3 nowe


def test_opanowane():
    karty = {"slowotw:W1": Karta("slowotw:W1", 4, 30, 2.5, date(2027, 1, 20)),
             "slowotw:W2": Karta("slowotw:W2", 1, 1, 2.5, date(2026, 12, 20))}
    assert opanowane(RODZINY, karty) == 1
