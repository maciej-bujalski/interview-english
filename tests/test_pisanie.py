from datetime import datetime

import pytest

from interview_english import pisanie as p
from interview_english.baza import polacz


# --- dane ---

def test_zadania_unikalne_id_i_wszystkie_pola():
    zadania = p.wczytaj_zadania()
    assert len({z["id"] for z in zadania}) == len(zadania) >= 15
    for z in zadania:
        assert z["typ"] in p.TYPY, z["id"]
        assert z["grupa"] in p.GRUPY, z["id"]
        assert z["rejestr"] in p.REJESTRY, z["id"]
        assert z["tytul"].strip() and z["polecenie"].strip() and z["wskazowki"].strip()
        assert 50 <= z["min_slow"] < z["max_slow"] <= 300, z["id"]
        assert len(z["punkty"]) >= 2, z["id"]


def test_kazdy_typ_i_obie_grupy_maja_zadania():
    zadania = p.wczytaj_zadania()
    assert {z["typ"] for z in zadania} == set(p.TYPY)
    assert {z["grupa"] for z in zadania} == set(p.GRUPY)
    assert sum(z["grupa"] == "W pracy" for z in zadania) >= 4


def test_wzorcowe_odpowiedzi_spelniaja_cala_liste_kontrolna():
    """Wzór ma być przykładem do naśladowania: mieści się w limicie i przechodzi każdy punkt listy."""
    for z in p.wczytaj_zadania():
        niespelnione = [k.nazwa for k in p.lista_kontrolna(z["wzor"], z) if not k.ok]
        assert not niespelnione, (z["id"], niespelnione, p.liczba_slow(z["wzor"]))


def test_bank_zwrotow_bez_powtorzen_i_dla_kazdego_typu():
    zwroty = p.wczytaj_zwroty()
    assert len(zwroty) >= 80
    assert not zwroty["en"].duplicated().any()
    assert set(zwroty["rejestr"]) <= set(p.REJESTRY)
    assert zwroty[["kategoria", "en", "pl"]].map(lambda s: bool(str(s).strip())).all().all()
    for typ in p.TYPY:
        assert len(p.zwroty_dla(zwroty, typ)) >= 8, typ


# --- liczenie ---

def test_liczba_slow():
    assert p.liczba_slow("") == 0
    assert p.liczba_slow("  Dear Anna,\n\nI'm writing to say thank-you!  ") == 7
    assert p.liczba_slow("Sales grew by 12 % in 2026.") == 6  # sam znak procentu to nie słowo


def test_stan_limitu():
    assert p.stan_limitu(100, 140, 190) == "malo"
    assert p.stan_limitu(140, 140, 190) == "ok"
    assert p.stan_limitu(191, 140, 190) == "duzo"


def test_akapity_to_bloki_oddzielone_pusta_linia():
    assert p.akapity("") == 0
    assert p.akapity("Dear Tom,\n\nFirst part.\nSecond part.\n\n\nBest,\nAnn") == 3
    assert p.akapity("One.\n   \nTwo.") == 2


def test_laczniki_znajduje_wyrazenia_bez_powtorzen_i_bez_czesci_slow():
    t = "However, I agree. In addition, it is cheap. However, it is slow. On the other hand, therefore..."
    assert p.laczniki(t) == ["however", "in addition", "on the other hand", "therefore"]
    assert p.laczniki("The whatsoever thereforehand") == []


def test_skroty_bez_dopelniacza():
    assert p.skroty("I'm sure it's fine, but we don't know. The company's data is ok.") == ["I'm", "it's", "don't"]
    assert p.skroty("I am sure it is fine.") == []


# --- lista kontrolna ---

def zadanie(**zmiany) -> dict:
    z = {"id": "T", "typ": "esej", "grupa": "B2 First", "rejestr": "neutralny", "min_slow": 10, "max_slow": 60,
         "punkty": ["a", "b"]}
    z.update(zmiany)
    return z


ESEJ = ("Many people work from home today.\n\n"
        "Firstly, it saves time. In addition, people can focus better.\n\n"
        "However, some workers feel lonely. Therefore, offices are still useful.\n\n"
        "In conclusion, I believe a mix of both is the best solution.")


def nazwy(tekst, z) -> dict[str, bool]:
    return {k.nazwa: k.ok for k in p.lista_kontrolna(tekst, z)}


def test_esej_spelnia_liste():
    wynik = nazwy(ESEJ, zadanie())
    assert all(wynik.values()), wynik
    assert {"Długość", "Akapity", "Łączniki", "Zakończenie", "Własna opinia"} <= set(wynik)


def test_esej_za_krotki_bez_akapitow_i_bez_opinii():
    wynik = nazwy("Working from home is good. It saves time.", zadanie())
    assert not wynik["Długość"] and not wynik["Akapity"] and not wynik["Łączniki"]
    assert not wynik["Zakończenie"] and not wynik["Własna opinia"]


def test_formalny_rejestr_bez_skrotow_i_potocznych_slow():
    z = zadanie(typ="email", rejestr="formalny")
    tekst = "Dear Sir or Madam,\n\nI'm gonna apply. However, I have questions. Moreover, I am free. Firstly, ok. Therefore ok.\n\nYours faithfully,\nMaciej"
    wynik = {k.nazwa: k for k in p.lista_kontrolna(tekst, z)}
    assert not wynik["Rejestr"].ok
    assert "I'm" in wynik["Rejestr"].porada and "gonna" in wynik["Rejestr"].porada
    assert wynik["Powitanie i pożegnanie"].ok


def test_nieformalny_email_moze_miec_skroty_ale_potrzebuje_powitania():
    z = zadanie(typ="email", rejestr="nieformalny")
    bez = nazwy("I'm fine. However, it's late. Also, ok.\n\nSee you.\n\nBye", z)
    assert bez["Rejestr"] and not bez["Powitanie i pożegnanie"]
    z_powitaniem = nazwy("Hi Tom,\n\nI'm fine, thanks.\n\nBest wishes,\nAnn", z)
    assert z_powitaniem["Powitanie i pożegnanie"]


def test_recenzja_raport_i_podsumowanie_maja_swoje_punkty():
    assert "Rekomendacja" in nazwy("x", zadanie(typ="recenzja"))
    assert nazwy("I would definitely recommend it.", zadanie(typ="recenzja"))["Rekomendacja"]
    raport = nazwy("Introduction\nThe aim of this report is to x.\n\nFindings\nIt is fine.", zadanie(typ="raport"))
    assert raport["Nagłówki"] and raport["Cel raportu"]
    assert not nazwy("It is fine. It is fine.", zadanie(typ="raport"))["Nagłówki"]
    pods = nazwy("Sales grew by 12% in May. I recommend we keep the campaign.", zadanie(typ="podsumowanie"))
    assert pods["Liczby"] and pods["Rekomendacja lub kolejny krok"]


def test_xp_za_prace():
    lista = [p.Punkt("a", True, ""), p.Punkt("b", False, ""), p.Punkt("c", True, "")]
    assert p.xp_za_prace(lista) == p.XP_ZA_PRACE + 2 * p.XP_ZA_PUNKT
    assert p.xp_za_prace([]) == p.XP_ZA_PRACE


def test_podswietl_laczniki_escapuje_i_zaznacza():
    h = p.podswietl_laczniki("However, <b> & therefore.\n\nNext")
    assert "<mark>However</mark>" in h and "<mark>therefore</mark>" in h
    assert "&lt;b&gt; &amp;" in h and h.count("<p>") == 2


# --- baza ---

@pytest.fixture
def con():
    return polacz(":memory:")


def test_prace_zapis_i_historia(con):
    from interview_english.baza import prace, zapisz_prace

    zapisz_prace(con, "W-01", "First text", 2, 3, 5, czas=datetime(2026, 12, 19, 9))
    zapisz_prace(con, "W-01", "Second text", 2, 5, 5, czas=datetime(2026, 12, 19, 10))
    h = prace(con)
    assert list(h["tekst"]) == ["Second text", "First text"]  # najnowsze na górze
    assert list(h["spelnione"]) == [5, 3]
