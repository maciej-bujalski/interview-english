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
