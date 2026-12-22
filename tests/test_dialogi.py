import random

from interview_english.dialogi import dla_poziomu, odpowiedzi, wczytaj_dialogi
from interview_english.materialy import POZIOMY


def test_kazda_kwestia_ma_jedna_najlepsza_i_dwie_slabsze_z_wyjasnieniem():
    d = wczytaj_dialogi()
    assert len({x["id"] for x in d}) == len(d) >= 12
    for x in d:
        assert x["poziom"] in POZIOMY and x["tytul"] and x["rozmowca"] and len(x["kwestie"]) >= 3
        for k in x["kwestie"]:
            assert all(k[p] for p in ("en", "pl", "dobra", "dobra_pl")) and len(k["zle"]) == 2, k["en"]
            assert len({k["dobra"], *(z["en"] for z in k["zle"])}) == 3 and all(len(z["czemu"]) > 15 for z in k["zle"])


def test_dialogi_do_poziomu_od_najlatwiejszych():
    assert {d["poziom"] for d in dla_poziomu("A2")} == {"A2"}
    p = [d["poziom"] for d in dla_poziomu("B2")]
    assert p == sorted(p) and set(p) == {"A2", "B1", "B2"}


def test_odpowiedzi_wymieszane_powtarzalnie():
    k = wczytaj_dialogi()[0]["kwestie"][0]
    o = odpowiedzi(k, random.Random(5))
    assert o == odpowiedzi(k, random.Random(5)) and k["dobra"] in o and len(o) == 3


def test_wlasna_odpowiedz_porownana_ze_wzorem():
    from interview_english.dialogi import ocen_wlasna

    wzor = "Can I have a large coffee with milk, please?"
    assert ocen_wlasna("can i have a large coffee with milk please", wzor)[0] == "dobrze"
    assert ocen_wlasna("Can I have a large cofee with milk, please?", wzor)[0] == "dobrze"  # literówka nie psuje rozmowy
    assert ocen_wlasna("Can I have large coffee with milk, please?", wzor)[0] == "blisko"  # brakuje przedimka
    assert ocen_wlasna("I want coffee", wzor)[0] == "zle"
    stan, slowa = ocen_wlasna("Can I have large coffee with milk, please?", wzor)
    assert [s for s, ok in slowa if not ok] == ["a"]
