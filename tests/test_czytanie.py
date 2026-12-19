from interview_english.czytanie import oceniaj, podswietl, wczytaj_teksty
from interview_english.materialy import POZIOMY


def test_teksty_sa_poprawne():
    teksty = wczytaj_teksty()
    assert len(teksty) >= 12
    assert len({t["id"] for t in teksty}) == len(teksty)
    for t in teksty:
        assert t["poziom"] in POZIOMY
        assert len(t["pytania"]) >= 3
        for p in t["pytania"]:
            assert 0 <= p["poprawna"] < len(p["odpowiedzi"])
        for en, _ in t["slowniczek"]:
            assert en.lower() in t["tekst"].lower() or en.split()[0].lower() in t["tekst"].lower(), (t["id"], en)


def test_podswietl_oznacza_slowa_ze_slowniczka_i_akapity():
    html = podswietl("I check it.\n\nThen I check again.", [["to check", "sprawdzać"]])
    assert html.count("<p>") == 2
    assert html.count('title="sprawdzać"') >= 1


def test_oceniaj():
    pytania = [{"poprawna": 1}, {"poprawna": 0}, {"poprawna": 2}]
    assert oceniaj([1, 0, 0], pytania) == 2
    assert oceniaj([None, 0, 2], pytania) == 2


def test_teksty_czytane_raz_i_kopia_jest_niezalezna():
    pierwsze = wczytaj_teksty()
    pierwsze[0]["tytul"] = "zepsute"
    drugie = wczytaj_teksty()
    assert drugie[0]["tytul"] != "zepsute"
    from interview_english.czytanie import _teksty

    assert _teksty.cache_info().hits >= 1  # plik czytany raz, potem z pamięci
