from interview_english.materialy import POZIOMY, wczytaj
from interview_english.pisownia import litery, poprawnie


def test_poprawnie_jest_scisle_ale_ignoruje_spacje_na_brzegach():
    assert poprawnie(" necessary ", "necessary")
    assert not poprawnie("neccessary", "necessary")
    assert not poprawnie("wednesday", "Wednesday")  # dni tygodnia z wielkiej litery


def test_litery_pokazuja_brakujace_i_zbedne():
    wynik = litery("neccesary", "necessary")
    # (znak, stan): ok / zbedna (wpisana, a nie powinno jej być) / brak (powinna być)
    assert ("c", "zbedna") in wynik
    assert ("s", "brak") in wynik
    assert "".join(z for z, s in wynik if s != "zbedna") == "necessary"


def test_litery_dla_dobrej_odpowiedzi_wszystkie_ok():
    assert all(s == "ok" for _, s in litery("queue", "queue"))


def test_plik_pisowni():
    df = wczytaj("pisownia")
    assert set(df["typ"]) == {"slowo", "reg"}
    assert set(df["poziom"]) <= set(POZIOMY)
    assert df[["zadanie", "odpowiedz", "wskazowka"]].notna().all().all()
    slowa = df[df["typ"] == "slowo"]
    assert (slowa["zadanie"] == slowa["odpowiedz"]).all()
