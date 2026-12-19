from datetime import date

import pytest

from interview_english.fiszki import Karta, do_powtorki, ocen, wczytaj_slowka

DZIS = date(2026, 12, 18)


def test_nowa_karta_jest_do_powtorki_od_razu():
    assert Karta("query").termin is None
    assert do_powtorki([Karta("query")], DZIS) == [Karta("query")]


def test_pierwsza_dobra_odpowiedz_daje_jeden_dzien():
    k = ocen(Karta("query"), 4, DZIS)
    assert (k.powtorzenia, k.interwal, k.termin) == (1, 1, date(2026, 12, 19))


def test_druga_dobra_odpowiedz_daje_szesc_dni():
    k = ocen(ocen(Karta("query"), 4, DZIS), 4, DZIS)
    assert (k.powtorzenia, k.interwal) == (2, 6)


def test_trzecia_mnozy_interwal_przez_latwosc():
    k = Karta("query", powtorzenia=2, interwal=6, latwosc=2.5)
    assert ocen(k, 4, DZIS).interwal == 15  # 6 * 2,5


def test_zla_odpowiedz_zeruje_powtorki_ale_nie_latwosc_ponizej_minimum():
    k = Karta("query", powtorzenia=5, interwal=40, latwosc=1.3)
    po = ocen(k, 1, DZIS)
    assert (po.powtorzenia, po.interwal, po.termin) == (0, 1, date(2026, 12, 19))
    assert po.latwosc == 1.3


def test_latwosc_wedlug_wzoru_sm2():
    assert ocen(Karta("q"), 5, DZIS).latwosc == pytest.approx(2.6)
    assert ocen(Karta("q"), 3, DZIS).latwosc == pytest.approx(2.36)


def test_ocena_spoza_zakresu():
    with pytest.raises(ValueError):
        ocen(Karta("q"), 6, DZIS)


def test_do_powtorki_pomija_karty_z_terminem_w_przyszlosci():
    jutro = Karta("a", termin=date(2026, 12, 19))
    dzis = Karta("b", termin=DZIS)
    assert do_powtorki([jutro, dzis], DZIS) == [dzis]


def test_wczytaj_slowka(tmp_path):
    plik = tmp_path / "s.csv"
    plik.write_text("slowo,tlumaczenie,przyklad,kategoria\nquery,zapytanie,A query.,SQL\n", encoding="utf-8")
    df = wczytaj_slowka(plik)
    assert list(df.columns)[:4] == ["slowo", "tlumaczenie", "przyklad", "kategoria"]
    assert df.iloc[0]["tlumaczenie"] == "zapytanie"


def test_plik_slowek_w_repo_jest_poprawny():
    df = wczytaj_slowka()
    assert df["slowo"].is_unique
    assert df.notna().all().all()
    assert set(df["kategoria"]) <= {"SQL", "Python", "BI", "ETL", "HR", "small talk", "codzienne", "praca"}


def test_slowek_jest_okolo_1500_i_maja_porzadne_przyklady():
    df = wczytaj_slowka()
    assert len(df) >= 1450
    assert df["slowo"].str.lower().str.strip().is_unique  # bez powtórek różniących się wielkością liter
    assert set(df["poziom"]) == {"A2", "B1", "B2"}
    for _, w in df.iterrows():
        assert w["slowo"] == w["slowo"].strip() and w["tlumaczenie"].strip(), w["slowo"]
        # zdanie od wielkiej litery (wyjątek: nazwa narzędzia dbt pisana małymi)
        assert (w["przyklad"][0].isupper() or w["przyklad"].startswith("dbt ")) and w["przyklad"].rstrip()[-1] in ".?!", w["slowo"]
        assert len(w["przyklad"].split()) >= 3, w["slowo"]
