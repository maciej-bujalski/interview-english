import random
from datetime import date, datetime

import pandas as pd

from interview_english.baza import polacz, zapisz_odpowiedz
from interview_english.dzis import uloz_lekcje
from interview_english.materialy import do_poziomu, wczytaj
from interview_english.notatnik import MOJE, dodaj, dolacz, moje_slowka, rozbij, usun
from interview_english.statystyki import do_sprawdzenia, ostatni_sprawdzian, slowka_dnia

DZIS = date(2026, 12, 22)


def test_rozbij_linie_z_roznymi_znakami():
    tekst = "bottleneck - wąskie gardło\nwell-known – znany\n\nto churn = odchodzić ; Customers churn every month.\nstakeholder"
    assert rozbij(tekst) == [("bottleneck", "wąskie gardło", ""), ("well-known", "znany", ""),
                             ("to churn", "odchodzić", "Customers churn every month."), ("stakeholder", "", "")]


def test_rozbij_usuwa_znaki_ktore_psuja_klucz_i_strone():
    assert rozbij("<b>a:b</b> - x") == [("bab/b", "x", "")]


def test_dodaj_popraw_usun_i_dodaj_znowu():
    con = polacz(":memory:")
    dodaj(con, "bottleneck", "gardło", "", czas=datetime(2026, 12, 1, 10))
    dodaj(con, "bottleneck", "wąskie gardło", "", czas=datetime(2026, 12, 1, 11))
    dodaj(con, "churn", "odpływ", "", czas=datetime(2026, 12, 1, 12))
    assert moje_slowka(con)[["slowo", "tlumaczenie"]].values.tolist() == [["churn", "odpływ"], ["bottleneck", "wąskie gardło"]]
    usun(con, "churn", czas=datetime(2026, 12, 2))
    assert list(moje_slowka(con)["slowo"]) == ["bottleneck"]
    dodaj(con, "churn", "odejścia klientów", "", czas=datetime(2026, 12, 3))
    assert list(moje_slowka(con)["slowo"]) == ["churn", "bottleneck"]


def _moje(*wiersze):
    return pd.DataFrame(wiersze, columns=["slowo", "tlumaczenie", "przyklad"])


def test_dolacz_wlasne_na_poczatek_i_bez_powtorzen():
    bank = wczytaj("slowka")
    a2 = do_poziomu(bank, "A2")
    trudne = bank[bank["poziom"] == "B2"].iloc[0]["slowo"]
    w = dolacz(a2, bank, _moje(("zzz", "nic", ""), (trudne, "", "")), "A2")
    assert list(w["slowo"][:2]) == ["zzz", trudne] and set(w["rozdzial"][:2]) == {MOJE}
    assert w["slowo"].is_unique and len(w) == len(a2) + 2 and w.index.is_unique
    x = w.iloc[1]
    assert x["poziom"] == "A2" and x["przyklad"] and x["tlumaczenie"]  # reszta danych z aplikacji
    assert dolacz(a2, bank, _moje(), "A2").equals(a2)


def test_wlasne_slowka_wchodza_pierwsze_do_lekcji():
    bank = wczytaj("slowka")
    w = dolacz(do_poziomu(bank, "B1"), bank, _moje(("zzz", "nic", "")), "B1")
    lekcja = uloz_lekcje(w, wczytaj("gramatyka"), wczytaj("zdania"), {}, DZIS, {}, random.Random(1), poziom="B1")
    assert [z.temat for z in lekcja if z.rodzaj == "slowko"][0] == "zzz"


def test_sprawdzian_bierze_najdawniejsze_nauczone():
    con = polacz(":memory:")
    for slowo, dzien, dobra in [("a", 1, True), ("b", 3, True), ("c", 2, False), ("d", 21, True), ("e", 1, True), ("e", 20, False)]:
        zapisz_odpowiedz(con, slowo, "fiszki", dobra, czas=datetime(2026, 12, dzien, 10))
    assert do_sprawdzenia(con, ["a", "b", "c", "d", "e"], DZIS) == ["a", "b"]  # c, e ostatnio źle, d zbyt świeże
    assert do_sprawdzenia(con, ["b"], DZIS) == ["b"]
    assert do_sprawdzenia(con, [], DZIS) == []
    assert ostatni_sprawdzian(con) is None
    zapisz_odpowiedz(con, "a", "sprawdzian", True, czas=datetime(2026, 12, 22, 9))
    assert ostatni_sprawdzian(con) == DZIS


def test_slowka_dnia_tylko_slowka_z_dzisiaj_bledne_najpierw():
    con = polacz(":memory:")
    for slowo, dzien, dobra in [("a", 22, True), ("b", 22, False), ("b", 22, True), ("phrasal:x", 22, False), ("c", 21, True)]:
        zapisz_odpowiedz(con, slowo, "fiszki", dobra, czas=datetime(2026, 12, dzien, 10))
    zapisz_odpowiedz(con, "d", "oznaczenie", True, czas=datetime(2026, 12, 22, 11))
    assert slowka_dnia(con, DZIS, ["a", "b", "c", "d"]) == [("b", False), ("a", True)]  # choć raz źle = do zapisania
