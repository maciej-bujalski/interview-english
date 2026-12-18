import random

import pandas as pd

from interview_english.quiz import luka, losuj_pytania, sprawdz

SLOWKA = pd.DataFrame({
    "slowo": ["query", "to deploy a model", "dashboard"],
    "tlumaczenie": ["zapytanie", "wdrożyć model", "pulpit (raport)"],
    "przyklad": ["This query returns ten rows.", "We deployed the model in March.", "I built a Dashboard."],
    "kategoria": ["SQL", "Python", "BI"],
})


def test_sprawdz_ignoruje_wielkosc_liter_spacje_i_to():
    assert sprawdz(" Query ", "query")
    assert sprawdz("deploy a model", "to deploy a model")
    assert sprawdz("data warehouse.", "data warehouse")


def test_sprawdz_wybacza_jedna_literowke_w_dluzszym_slowie():
    assert sprawdz("dashbord", "dashboard")
    assert not sprawdz("dashbrd", "dashboard")
    assert not sprawdz("kpi", "KPA")  # krótkie słowa muszą być dokładne


def test_luka_zastepuje_slowo_bez_wzgledu_na_wielkosc_liter():
    assert luka("I built a Dashboard.", "dashboard") == "I built a ____."


def test_luka_none_gdy_slowa_nie_ma_w_zdaniu():
    assert luka("We deployed the model in March.", "to deploy a model") is None


def test_pytania_pl_en():
    pytania = losuj_pytania(SLOWKA, "pl_en", 2, random.Random(1))
    assert len(pytania) == 2
    for p in pytania:
        wiersz = SLOWKA[SLOWKA["slowo"] == p.odpowiedz].iloc[0]
        assert p.tresc == wiersz["tlumaczenie"]


def test_pytania_z_lukami_tylko_gdy_luka_mozliwa():
    pytania = losuj_pytania(SLOWKA, "luki", 10, random.Random(1))
    assert {p.odpowiedz for p in pytania} == {"query", "dashboard"}
    assert all("____" in p.tresc for p in pytania)
    assert all(p.podpowiedz for p in pytania)


def test_sprawdz_bez_literowek_dla_gramatyki():
    assert not sprawdz("have worked", "has worked", literowki=False)
    assert sprawdz("Has worked", "has worked", literowki=False)


def test_sprawdz_akceptuje_kilka_wersji_rozdzielonych_ukosnikiem():
    assert sprawdz("I'm", "I am / I'm", literowki=False)
    assert sprawdz("i am", "I am / I'm", literowki=False)


def test_pytania_z_czasownikow_nieregularnych():
    from interview_english.quiz import pytania_nieregularne

    df = pd.DataFrame({"bezokolicznik": ["build", "learn"], "past": ["built", "learnt/learned"],
                       "participle": ["built", "learnt/learned"], "tlumaczenie": ["budować", "uczyć się"],
                       "poziom": ["A2", "A2"]})
    pytania = {p.tresc: p for p in pytania_nieregularne(df, 5, random.Random(1))}
    p = pytania["build (budować)"]
    assert sprawdz("built built", p.odpowiedz, literowki=False)
    assert sprawdz("learned learned", pytania["learn (uczyć się)"].odpowiedz, literowki=False)
    assert not sprawdz("builded built", p.odpowiedz, literowki=False)


def test_plik_nieregularnych():
    from interview_english.materialy import wczytaj

    df = wczytaj("nieregularne")
    assert df["bezokolicznik"].is_unique and df.notna().all().all() and len(df) >= 60
