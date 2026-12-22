from interview_english.nawigacja import DOMYSLNA, SEKCJE, do_adresu, z_adresu  # noqa: F401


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
    assert sorted(w_grupach) == sorted(s for s in SEKCJE if s != "Menu")  # ekran ze wszystkimi działami jest nad grupami
    assert len(GRUPY) <= 5  # pierwszy rząd menu mieści się na telefonie
    assert all(len(s) <= 6 for s in GRUPY.values())


def test_grupa_sekcji():
    from interview_english.nawigacja import GRUPY, grupa_sekcji

    for grupa, sekcje in GRUPY.items():
        for s in sekcje:
            assert grupa_sekcji(s) == grupa
    assert grupa_sekcji("nie ma takiej") is None
    assert grupa_sekcji("Menu") is None


def test_kazda_sekcja_ma_opis_do_czego_sluzy():
    from interview_english.nawigacja import OPISY

    assert set(OPISY) == set(SEKCJE)
    assert all(10 < len(o) < 140 for o in OPISY.values())


def test_plan_dnia_zaczyna_od_testu_gdy_go_nie_bylo():
    from datetime import date

    from interview_english.nawigacja import plan_dnia

    bez_testu = plan_dnia(date(2026, 12, 21), test_na_czas=False)
    assert bez_testu[0][0] == "Test poziomujący"
    z_testem = plan_dnia(date(2026, 12, 21), test_na_czas=True)
    assert [k[0] for k in z_testem[:2]] == ["Dziś", "Podręcznik"]
    assert all(k[0] in SEKCJE for k in z_testem)
    # codziennie inna umiejętność, a w tygodniu jest i rozmowa, i mówienie, i pisanie
    dni = {plan_dnia(date(2026, 12, 21 + i), True)[-1][0] for i in range(7)}
    assert {"Rozmowa", "Mówienie", "Pisanie"} <= dni


def test_start_jest_domyslny_a_stary_adres_mapy_nadal_dziala():
    assert DOMYSLNA == "Dziś"
    assert z_adresu("mapa") == "Menu"


def test_kazda_grupa_ma_opis():
    from interview_english.nawigacja import GRUPY, OPISY_GRUP

    assert set(OPISY_GRUP) == set(GRUPY)


def test_stale_menu_prowadzi_do_kazdego_dzialu():
    from interview_english.nawigacja import GRUPY, NAWIGACJA

    assert set(NAWIGACJA) == set(GRUPY) | {None}
    assert all(len(napis) <= 8 for napis, _ in NAWIGACJA.values())  # sześć przycisków obok siebie na telefonie


def test_umiejetnosc_dnia_zmienia_sie_co_dwa_tygodnie():
    from datetime import date, timedelta

    from interview_english.nawigacja import plan_dnia

    dni = [plan_dnia(date(2026, 12, 21) + timedelta(days=i), True)[-1][0] for i in range(14)]
    assert {"Dialogi", "Słuchanie i wymowa", "Trening", "B2 First"} <= set(dni) and dni[:7] != dni[7:]
    assert all("Rozmowa" in t for t in (dni[:7], dni[7:]))
