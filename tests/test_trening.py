import random
from datetime import datetime

import pandas as pd
import pytest

from interview_english.baza import polacz, zapisz_odpowiedz
from interview_english.literowki import ocen_tekst
from interview_english.materialy import POZIOMY, wczytaj
from interview_english.trening import KOLEJNOSC, PREFIKS, czy_ulozone, kafelki, kolejnosc, opcje, pelne, zestaw, znajdz


def test_pytania_wyboru_sa_poprawne():
    df = wczytaj("trening")
    assert set(df["rodzaj"]) == {"czas", "kolokacja", "falszywy", "dane", "mail"} and set(df["poziom"]) <= set(POZIOMY)
    assert df.notna().all().all() and df["zdanie"].is_unique
    for w in df.itertuples():
        o = w.opcje.split(";")
        assert w.zdanie.count("____") == 1 and len(set(o)) == 3 and w.odpowiedz in o, w.zdanie
    assert (df.groupby("rodzaj").size() >= 15).all()


def test_zdania_z_bledem_naprawde_maja_blad():
    df = wczytaj("bledy")
    assert df.notna().all().all() and set(df["poziom"]) <= set(POZIOMY)
    for w in df.itertuples():
        assert ocen_tekst(w.zle, w.dobrze, "forma") == "zle", w.zle  # samo zdanie z błędem nie przejdzie, nawet jako literówka
        for wersja in w.dobrze.split("/"):
            assert ocen_tekst(wersja, w.dobrze, "forma") == "dobrze"


def test_pelne_zdanie():
    assert pelne("She ____ late.", "is") == "She is late."


def test_opcje_te_same_ale_wymieszane():
    w = {"opcje": "a;b;c"}
    assert sorted(opcje(w, random.Random(1))) == ["a", "b", "c"]


def test_kafelki_i_sprawdzanie_kolejnosci():
    zdanie = "The more I practise, the better I speak."
    k = kafelki(zdanie, random.Random(3))
    assert sorted(k) == sorted(["the", "more", "I", "practise", "the", "better", "I", "speak"])
    assert k != ["the", "more", "I", "practise", "the", "better", "I", "speak"]
    assert czy_ulozone(["the", "more", "I", "practise", "the", "better", "I", "speak"], zdanie)
    assert not czy_ulozone(["the", "better", "I", "practise", "the", "more", "I", "speak"], zdanie)


def test_kolejnosc_najpierw_bledne_potem_nowe_potem_dobre():
    con = polacz(":memory:")
    for slowo, dobra in [("a", True), ("b", False)]:
        zapisz_odpowiedz(con, PREFIKS + slowo, "trening", dobra, czas=datetime(2026, 12, 20))
    assert kolejnosc(con, ["a", "c", "b"], random.Random(1)) == ["b", "c", "a"]


@pytest.mark.parametrize("tryb", list(KOLEJNOSC))
def test_zestaw_kazdego_rodzaju(tryb):
    con = polacz(":memory:")
    z = zestaw(con, tryb, "B1", wczytaj("zdania"), random.Random(1))
    assert len(z) == 8 and len({x["klucz"] for x in z}) == 8
    assert all(x["klucz"] and x["pl"] and x["dobrze"] for x in z)


def test_znajdz_opis_do_moich_bledow():
    zdania = pd.DataFrame({"en": ["How are you?"], "pl": ["Jak się masz?"]})
    assert znajdz("How are you?", zdania) == ("Jak się masz?", "")
    pl, czemu = znajdz("I agree with you.", zdania)
    assert pl == "Zgadzam się z tobą." and czemu
    assert znajdz("She goes to work by bus every day.", zdania)[0].startswith("Codziennie")
    assert znajdz("nie ma", zdania) == ("", "")


def test_zadania_z_moich_bledow_kazdy_rodzaj_klucza():
    from interview_english.dialogi import wczytaj_dialogi
    from interview_english.trening import zadanie_z_bledu

    m = {n: wczytaj(n) for n in ("slowka", "phrasal", "rodziny", "gramatyka", "zdania")}
    k = wczytaj_dialogi()[0]["kwestie"][0]
    t = wczytaj("trening").iloc[0]
    b = wczytaj("bledy").iloc[0]
    zdanie = next(z for z in m["zdania"]["en"] if 4 <= len(z.split()) <= 8)
    oczekiwane = {
        "data warehouse": ("wpis", "data warehouse"),
        "phrasal:give up": ("wpis", "gave up"),
        "slowotw:HAPPY": ("wpis", "happiness"),
        "gramatyka:Passive": ("wpis", None),
        f"zdania:{zdanie}": ("uklad", zdanie),
        f"dyktando:{zdanie}": ("uklad", zdanie),
        f'dialog:{k["en"]} → {k["dobra"]}': ("dialog", k["dobra"]),
        PREFIKS + pelne(t.zdanie, t.odpowiedz): (t.rodzaj, t.odpowiedz),
        PREFIKS + b.dobrze.split("/")[0]: ("bledy", b.dobrze),
    }
    for klucz, (rodzaj, wzor) in oczekiwane.items():
        z = zadanie_z_bledu(klucz, m, random.Random(1))
        assert z["zapis"] == klucz and z["rodzaj"] == rodzaj and wzor in (None, z["dobrze"]), klucz
        assert z["tresc"] and "____" not in z["klucz"]
    for nieznany in ("podrecznik:3", "rozmowa_ai", "slowko ktorego nie ma", "phrasal:nie ma"):
        assert zadanie_z_bledu(nieznany, m, random.Random(1)) is None


def test_do_poprawy_liczy_tylko_to_co_da_sie_przecwiczyc():
    from interview_english.trening import z_bledow

    m = {n: wczytaj(n) for n in ("slowka", "phrasal", "rodziny", "gramatyka", "zdania")}
    klucze = ["podrecznik:3", "data warehouse", "phrasal:give up"]
    assert [z["zapis"] for z in z_bledow(klucze, m, random.Random(1))] == klucze[1:]
    assert len(z_bledow(list(m["slowka"]["slowo"][:30]), m, random.Random(1))) == 10
