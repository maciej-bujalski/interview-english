import random
import re
from datetime import datetime, timedelta

from interview_english import b2first as b


def zestawy_partu(part: int) -> list[dict]:
    return [z for z in b.wczytaj_zestawy() if z["part"] == part]


# --- dane ---

def test_co_najmniej_10_zestawow_kazdego_typu_i_unikalne_id():
    zestawy = b.wczytaj_zestawy()
    assert len({z["id"] for z in zestawy}) == len(zestawy)
    for part in (1, 2, 3, 4):
        assert len(zestawy_partu(part)) >= 10, part
    for z in zestawy:
        assert z["tytul"].strip()
        assert z["id"].startswith(f"P{z['part']}-")


def test_teksty_maja_luki_po_kolei_i_tyle_ile_zadan():
    for z in [z for z in b.wczytaj_zestawy() if z["part"] in (1, 2, 3)]:
        assert len(z["luki"]) == 8, z["id"]
        assert b.numery_luk(z["tekst"]) == list(range(1, 9)), z["id"]


def test_part1_cztery_rozne_opcje_i_poprawna_w_zakresie():
    for z in zestawy_partu(1):
        for luka in z["luki"]:
            assert len(luka["opcje"]) == 4 and len(set(luka["opcje"])) == 4, (z["id"], luka)
            assert 0 <= luka["poprawna"] <= 3
            assert luka["wyjasnienie"].strip()


def test_part2_jedno_slowo_w_luce():
    for z in zestawy_partu(2):
        for luka in z["luki"]:
            for wersja in luka["odpowiedz"].split("/"):
                assert re.fullmatch(r"[a-z']+", wersja), (z["id"], wersja)
            assert luka["wyjasnienie"].strip()


def test_part3_slowo_klucz_wielkimi_i_odpowiedz_inna_niz_klucz():
    for z in zestawy_partu(3):
        for luka in z["luki"]:
            assert luka["slowo"].isupper(), (z["id"], luka["slowo"])
            for wersja in luka["odpowiedz"].split("/"):
                assert re.fullmatch(r"[a-z-]+", wersja), (z["id"], wersja)
                assert wersja != luka["slowo"].lower(), (z["id"], wersja)
            assert luka["czesc"] in b.CZESCI_MOWY


def test_part4_od_2_do_5_slow_ze_slowem_kluczem():
    for z in zestawy_partu(4):
        assert len(z["luki"]) == 6, z["id"]
        for luka in z["luki"]:
            assert luka["klucz"].isupper()
            assert luka["zdanie"].strip() and luka["wyjasnienie"].strip()
            assert len(luka["czesci"]) == 2 and all(luka["czesci"])
            for pelna in b.pelne_odpowiedzi(luka):
                assert 2 <= b.liczba_slow(pelna) <= 5, (z["id"], pelna)
                assert b.ma_klucz(pelna, luka["klucz"]), (z["id"], pelna)


def test_porady_dla_kazdego_partu():
    for part in (1, 2, 3, 4):
        info = b.PARTY[part]
        assert info["nazwa"] and info["polecenie"] and info["porady"]


# --- ocena ---

LUKA4 = {"klucz": "ABLE", "czesci": [["was able"], ["to finish"]]}


def test_liczba_slow_liczy_skroty_jako_dwa():
    assert b.liczba_slow("was able to finish") == 4
    assert b.liczba_slow("didn't use to") == 4
    assert b.liczba_slow("  had   been  ") == 2


def test_ma_klucz_wymaga_niezmienionego_slowa():
    assert b.ma_klucz("was able to", "ABLE")
    assert not b.ma_klucz("was unable to", "ABLE")
    assert not b.ma_klucz("had ability to", "ABLE")


def test_part4_dwa_punkty_za_cala_i_jeden_za_polowe():
    assert b.punkty_part4("was able to finish", LUKA4) == 2
    assert b.punkty_part4("Was able to finish.", LUKA4) == 2
    assert b.punkty_part4("was able finishing", LUKA4) == 1  # pierwsza część dobra
    assert b.punkty_part4("is able to finish", LUKA4) == 1  # druga część dobra
    assert b.punkty_part4("could finish", LUKA4) == 0  # bez słowa-klucza zero
    assert b.punkty_part4("was able to finish the whole report", LUKA4) == 0  # ponad 5 słów
    assert b.punkty_part4("", LUKA4) == 0


def test_punkty_luki_dla_kazdego_partu():
    assert b.punkty_luki(1, {"poprawna": 2}, 2) == 1
    assert b.punkty_luki(1, {"poprawna": 2}, None) == 0
    assert b.punkty_luki(2, {"odpowiedz": "which/that"}, "That") == 1
    assert b.punkty_luki(2, {"odpowiedz": "which"}, "wich") == 0  # pisownia się liczy
    assert b.punkty_luki(3, {"odpowiedz": "unreliable"}, " Unreliable ") == 1
    assert b.punkty_luki(4, LUKA4, "was able to finish") == 2


def test_ocen_zestaw_i_maksimum():
    z1 = {"part": 1, "luki": [{"poprawna": 0}, {"poprawna": 1}]}
    assert b.maks_punktow(z1) == 2
    assert b.ocen(z1, [0, 3]) == (1, [1, 0])
    z4 = {"part": 4, "luki": [LUKA4, LUKA4]}
    assert b.maks_punktow(z4) == 4
    assert b.ocen(z4, ["was able to finish", "was able"]) == (3, [2, 1])


def test_poprawna_odpowiedz_do_pokazania():
    assert b.poprawna(1, {"opcje": ["a", "b", "c", "d"], "poprawna": 2}) == "c"
    assert b.poprawna(2, {"odpowiedz": "which/that"}) == "which / that"
    assert b.poprawna(4, {"czesci": [["was able", "managed"], ["to finish"]]}) == "was able to finish"


def test_tekst_html_zamienia_luki_i_escapuje():
    t = "Tom & Ann [1] the job [2]."
    h = b.tekst_html(t)
    assert "&amp;" in h and "[1]" not in h and h.count('class="luka"') == 2
    h2 = b.tekst_html(t, {1: "got", 2: "<b>"})
    assert "got" in h2 and "&lt;b&gt;" in h2


# --- próbny test ---

def test_probny_test_ma_po_jednym_zestawie_z_kazdego_partu_najpierw_nierobione():
    zestawy = b.wczytaj_zestawy()
    zrobione = {z["id"] for z in zestawy if z["part"] in (1, 2) and not z["id"].endswith("01")}
    proba = b.uloz_probe(zestawy, zrobione, random.Random(1))
    assert [z["part"] for z in proba] == [1, 2, 3, 4]
    assert proba[0]["id"] == "P1-01" and proba[1]["id"] == "P2-01"  # jedyne nierobione


def test_pozostalo_i_ocena_slowna():
    start = datetime(2026, 12, 19, 10, 0)
    assert b.pozostalo(start, start + timedelta(minutes=5)) == (b.CZAS_PROBY - 5) * 60
    assert b.pozostalo(start, start + timedelta(minutes=b.CZAS_PROBY + 3)) == 0
    assert "B2" in b.ocena_slowna(0.8)
    assert b.ocena_slowna(0.3) != b.ocena_slowna(0.65)


def test_xp_za_zestaw_punkty_i_premia_od_60_procent():
    assert b.xp_za_zestaw(0, 8) == 0
    assert b.xp_za_zestaw(4, 8) == 4 * b.XP_ZA_PUNKT
    assert b.xp_za_zestaw(5, 8) == 5 * b.XP_ZA_PUNKT + b.XP_PREMIA


def test_procent_po_polsku():
    assert b.procent(27, 36) == "75 %"
    assert b.procent(0, 0) == "0 %"
