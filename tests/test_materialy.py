import random

import pandas as pd

from interview_english.materialy import POZIOMY, TEMATY, cwiczenia, do_poziomu, wczytaj

DF = pd.DataFrame({"x": [1, 2, 3], "poziom": ["A2", "B1", "B2"]})


def test_do_poziomu_bierze_ten_i_nizsze():
    assert list(do_poziomu(DF, "B1")["x"]) == [1, 2]
    assert list(do_poziomu(DF, "B2")["x"]) == [1, 2, 3]


def test_cwiczenia_z_tematu():
    df = pd.DataFrame({"temat": ["Past Simple"] * 3 + ["Passive"], "poziom": ["A2"] * 4,
                       "zdanie": list("abcd"), "odpowiedz": list("wxyz"), "podpowiedz": [""] * 4})
    wynik = cwiczenia(df, "Past Simple", 2, random.Random(1))
    assert len(wynik) == 2 and set(wynik["temat"]) == {"Past Simple"}


def test_pliki_materialow_sa_poprawne():
    for nazwa in ["slowka", "gramatyka", "zdania"]:
        df = wczytaj(nazwa)
        assert set(df["poziom"]) <= set(POZIOMY), nazwa
        kolumny = [k for k in df.columns if k != "podpowiedz"]
        assert df[kolumny].notna().all().all(), nazwa
    gram = wczytaj("gramatyka")
    assert set(gram["temat"]) <= set(TEMATY)
    assert gram["zdanie"].str.contains("____").all()
    assert (gram.groupby("temat").size() >= 12).all()
    assert wczytaj("tematy")["temat"].tolist() == list(TEMATY)


def test_wczytaj_czyta_plik_raz_i_zwraca_kopie(monkeypatch):
    import interview_english.materialy as mat

    mat._plik.cache_clear()
    odczyty = []
    oryginal = mat.pd.read_csv
    monkeypatch.setattr(mat.pd, "read_csv", lambda *a, **k: odczyty.append(1) or oryginal(*a, **k))
    pierwszy = mat.wczytaj("tematy")
    pierwszy.loc[0, "temat"] = "zepsute"
    drugi = mat.wczytaj("tematy")
    assert len(odczyty) == 1
    assert drugi.loc[0, "temat"] == TEMATY[0]  # zmiana kopii nie psuje pamięci podręcznej
    mat._plik.cache_clear()
