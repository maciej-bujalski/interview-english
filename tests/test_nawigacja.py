from interview_english.nawigacja import DOMYSLNA, SEKCJE, do_adresu, z_adresu


def test_sekcje_maja_unikalne_adresy_bez_polskich_znakow():
    adresy = list(SEKCJE.values())
    assert len(set(adresy)) == len(adresy)
    assert all(a.isascii() and a.islower() and " " not in a for a in adresy)
    assert DOMYSLNA in SEKCJE


def test_adres_w_obie_strony():
    for nazwa in SEKCJE:
        assert z_adresu(do_adresu(nazwa)) == nazwa


def test_nieznany_albo_pusty_adres_daje_domyslna_sekcje():
    assert z_adresu(None) == DOMYSLNA
    assert z_adresu("cos-dziwnego") == DOMYSLNA


def test_kazda_sekcja_w_dokladnie_jednej_grupie_menu():
    from interview_english.nawigacja import GRUPY

    w_grupach = [s for sekcje in GRUPY.values() for s in sekcje]
    assert sorted(w_grupach) == sorted(SEKCJE)
    assert len(GRUPY) <= 5  # pierwszy rząd menu mieści się na telefonie
    assert all(len(s) <= 6 for s in GRUPY.values())


def test_grupa_sekcji():
    from interview_english.nawigacja import GRUPY, grupa_sekcji

    for grupa, sekcje in GRUPY.items():
        for s in sekcje:
            assert grupa_sekcji(s) == grupa
    assert grupa_sekcji("nie ma takiej") == grupa_sekcji(DOMYSLNA)
