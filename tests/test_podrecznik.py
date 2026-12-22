import random

import pandas as pd

from interview_english import podrecznik as pd_
from interview_english.materialy import POZIOMY, wczytaj
from interview_english.phrasal import grupa

LEKCJE = pd_.wczytaj_lekcje()
M = pd_.materialy()


def test_plik_lekcji():
    assert len(LEKCJE) >= 30
    assert LEKCJE["lekcja"].is_unique
    assert set(LEKCJE["rodzaj"]) == set(pd_.RODZAJE)
    assert LEKCJE[["lekcja", "poziom", "rodzaj", "zakres", "tytul", "teoria", "przyklady"]].notna().all().all()
    # ścieżka od A2 do B2: poziomy nie cofają się, a każdy poziom kończy powtórka tego poziomu
    numery = [POZIOMY.index(p) for p in LEKCJE["poziom"]]
    assert numery == sorted(numery) and set(LEKCJE["poziom"]) == set(POZIOMY)
    for poziom, grupa_lekcji in LEKCJE.groupby("poziom"):
        ostatnia = grupa_lekcji.iloc[-1]
        assert ostatnia["rodzaj"] == "powtorka" and ostatnia["zakres"] == poziom
        assert (grupa_lekcji["rodzaj"] == "powtorka").sum() == 1
    for w in LEKCJE.to_dict("records"):
        assert w["tytul"] != w["tytul"].upper(), w["tytul"]
        przyklady = pd_.przyklady(w)
        assert len(przyklady) >= 2, w["lekcja"]
        assert all(p[-1] in ".?!" and p[0].isupper() for p in przyklady), w["lekcja"]


def test_lekcje_przeplatane():
    # jak w podręczniku: nigdy dwie lekcje tego samego rodzaju pod rząd
    rodzaje = list(LEKCJE["rodzaj"])
    assert all(a != b for a, b in zip(rodzaje, rodzaje[1:]))
    # na ścieżce są wszystkie tematy gramatyki (bez słowotwórstwa, które ma własne lekcje)
    gramatyka = set(M.gramatyka["temat"]) - {"Słowotwórstwo"}
    assert set(LEKCJE.loc[LEKCJE["rodzaj"] == "gramatyka", "zakres"]) == gramatyka


def test_kazda_lekcja_ma_dosc_zadan_i_istniejacy_zakres():
    for w in LEKCJE.to_dict("records"):
        pula = pd_.pula(w, M, LEKCJE)
        assert len(pula) >= pd_.MIN_PULA, (w["lekcja"], len(pula))
        assert len({(z.tresc, z.odpowiedz) for z in pula}) == len(pula), w["lekcja"]


def test_pula_gramatyki_to_caly_temat():
    lekcja = {"lekcja": "X", "poziom": "A2", "rodzaj": "gramatyka", "zakres": "Present Perfect"}
    pula = pd_.pula(lekcja, M)
    assert len(pula) == (M.gramatyka["temat"] == "Present Perfect").sum()
    assert {z.rodzaj for z in pula} == {"gramatyka"}


def test_pula_bierze_najpierw_swoj_poziom_a_gdy_za_malo_dobiera_nizsze():
    lekcja = {"lekcja": "X", "poziom": "A2", "rodzaj": "slownictwo", "zakres": "O1"}
    slowka = M.slowka[M.slowka["rozdzial"] == "O1"]
    pula = pd_.pula(lekcja, M)
    assert {z.odpowiedz for z in pula} == set(slowka.loc[slowka["poziom"] == "A2", "slowo"])
    # gdy słówek z poziomu lekcji jest za mało, dochodzą niższe poziomy (wyższe nigdy)
    n = pd_.MIN_PULA - 1
    malo = pd.DataFrame({"poziom": ["B2"] * n + ["B1", "A2", "C1"]})
    assert list(pd_._swoj_poziom(malo, "B2")["poziom"]) == ["B2"] * n + ["B1", "A2"]
    dosc = pd.DataFrame({"poziom": ["B2"] * pd_.MIN_PULA + ["B1"]})
    assert list(pd_._swoj_poziom(dosc, "B2")["poziom"]) == ["B2"] * pd_.MIN_PULA


def test_pula_phrasal_i_slowotworstwa():
    lekcja = {"lekcja": "X", "poziom": "A2", "rodzaj": "phrasal", "zakres": "up+down"}
    pula = pd_.pula(lekcja, M)
    assert {grupa(z.temat) for z in pula} == {"up", "down"}
    assert all(z.rodzaj == "phrasal" for z in pula)
    sl = pd_.pula({"lekcja": "X", "poziom": "A2", "rodzaj": "slowotworstwo", "zakres": "rzeczownik"}, M)
    hasla = M.rodziny.set_index("haslo")
    assert all(hasla.loc[z.podpowiedz, "czesc"] == "rzeczownik" for z in sl)


def test_powtorka_laczy_lekcje_poziomu():
    powtorka = LEKCJE[(LEKCJE["rodzaj"] == "powtorka") & (LEKCJE["poziom"] == "A2")].iloc[0].to_dict()
    pula = pd_.pula(powtorka, M, LEKCJE)
    lekcje_a2 = LEKCJE[(LEKCJE["poziom"] == "A2") & (LEKCJE["rodzaj"] != "powtorka")]
    rodzaje = {z.rodzaj for z in pula}
    assert len(pula) == sum(len(pd_.pula(w, M, LEKCJE)) for w in lekcje_a2.to_dict("records"))
    assert {"gramatyka", "slowko", "phrasal", "slowotworstwo"} <= rodzaje


def test_uloz_rozlaczne_cwiczenia_i_test():
    pula = [pd_.Zadanie("gramatyka", f"z{i} ____", f"o{i}") for i in range(20)]
    cw, test = pd_.uloz(pula, pd_.ILE_CWICZEN, pd_.ILE_TESTU, random.Random(1))
    assert len(cw) == pd_.ILE_CWICZEN and len(test) == pd_.ILE_TESTU
    assert not set(cw) & set(test)
    assert pd_.uloz(pula, 6, 8, random.Random(1)) == (cw, test)  # to samo ziarno, ta sama lekcja
    # mała pula: test ma pierwszeństwo, ćwiczenia dostają resztę
    cw, test = pd_.uloz(pula[:12], 6, 8, random.Random(2))
    assert (len(cw), len(test)) == (4, 8)


def test_rozmiar_powtorki_to_dluzszy_test_bez_cwiczen():
    assert pd_.rozmiar({"rodzaj": "gramatyka"}) == (pd_.ILE_CWICZEN, pd_.ILE_TESTU)
    cw, test = pd_.rozmiar({"rodzaj": "powtorka"})
    assert cw == 0 and test > pd_.ILE_TESTU


def test_sprawdz_slowka_wybacza_literowke_a_gramatyka_nie():
    assert pd_.sprawdz(pd_.Zadanie("slowko", "zapytanie", "query"), "querry")
    assert not pd_.sprawdz(pd_.Zadanie("gramatyka", "She ____ it.", "has done"), "have done")
    assert pd_.sprawdz(pd_.Zadanie("phrasal", "He ____ smoking.", "gave up"), "Gave up")
    assert not pd_.sprawdz(pd_.Zadanie("slowotworstwo", "Very ____.", "useful"), "usefull")


def test_odblokowanie_lekcji():
    lekcje = pd.DataFrame({"lekcja": ["L1", "L2", "L3", "P1", "L4", "L5"],
                           "rodzaj": ["gramatyka", "slownictwo", "gramatyka", "powtorka", "phrasal", "gramatyka"]})
    # na starcie: pierwsza lekcja i powtórki (test na skróty)
    assert pd_.dostepne(lekcje, set()) == {"L1", "P1"}
    assert pd_.dostepne(lekcje, {"L1"}) == {"L1", "L2", "P1"}
    # zaliczona powtórka otwiera wszystko do niej i następną lekcję
    assert pd_.dostepne(lekcje, {"P1"}) == {"L1", "L2", "L3", "P1", "L4"}
    assert pd_.nastepna(lekcje, set()) == "L1"
    assert pd_.nastepna(lekcje, {"L1", "L2"}) == "L3"
    assert pd_.nastepna(lekcje, {"P1"}) == "L1"  # najpierw pierwsza niezaliczona dostępna
    assert pd_.nastepna(lekcje, set(lekcje["lekcja"])) == "L5"


def test_xp_za_test():
    assert pd_.xp_za_test(8, 8) > pd_.xp_za_test(7, 8) > pd_.xp_za_test(6, 8)
    assert pd_.xp_za_test(7, 8) - pd_.xp_za_test(6, 8) > pd_.xp_za_test(6, 8) - pd_.xp_za_test(5, 8)  # premia za zaliczenie
    assert pd_.xp_za_test(0, 8) == 0


def test_afiksy_lekcji_slowotworstwa():
    afiksy = wczytaj("afiksy")
    rzecz = pd_.afiksy_lekcji({"rodzaj": "slowotworstwo", "zakres": "rzeczownik"}, afiksy)
    assert len(rzecz) >= 12 and rzecz["tworzy"].str.contains("rzeczownik").all()
    przec = pd_.afiksy_lekcji({"rodzaj": "slowotworstwo", "zakres": "przeciwienstwo"}, afiksy)
    assert set(przec["tworzy"]) == {"przeciwieństwo"}


def test_rozwiazanie_do_pokazania_po_odpowiedzi():
    assert pd_.rozwiazanie(pd_.Zadanie("slowko", "zapytanie", "query")) == "zapytanie → query"
    assert pd_.rozwiazanie(pd_.Zadanie("gramatyka", "She ____ SQL.", "uses/is using")) == "She uses SQL."
    assert pd_.rozwiazanie(pd_.Zadanie("phrasal", "I ____ early.", "got up", "wstać")) == "I got up early. (wstać)"


def test_mapa_sciezki_stany_i_zygzak():
    import pandas as pd

    from interview_english.podrecznik import mapa

    lekcje = pd.DataFrame({"lekcja": [f"L{i}" for i in range(1, 11)], "poziom": ["A2"] * 5 + ["B1"] * 5,
                           "tytul": [f"Lekcja {i}" for i in range(1, 11)]})
    punkty = mapa(lekcje, ukonczone={"L1", "L2"}, otwarte={"L1", "L2", "L3"}, nastepna="L3")
    assert [p["stan"] for p in punkty[:4]] == ["zaliczona", "zaliczona", "nastepna", "zamknieta"]
    assert [p["nr"] for p in punkty] == list(range(1, 11))
    assert {p["przesuniecie"] for p in punkty} <= {-2, -1, 0, 1, 2}
    assert punkty[0]["przesuniecie"] != punkty[2]["przesuniecie"]  # ścieżka się wije
    assert punkty[5]["nowy_poziom"] and not punkty[4]["nowy_poziom"] and punkty[0]["nowy_poziom"]
    tylko_b1 = mapa(lekcje, set(), {"L1"}, "L1", poziom="B1")
    assert [p["nr"] for p in tylko_b1] == [6, 7, 8, 9, 10]
    assert {p["stan"] for p in tylko_b1} == {"zamknieta"}


def test_okno_mapy_wokol_nastepnej_lekcji():
    from interview_english.podrecznik import okno

    punkty = [{"nr": i, "stan": "nastepna" if i == 5 else "zaliczona" if i < 5 else "zamknieta"} for i in range(1, 21)]
    assert [p["nr"] for p in okno(punkty, przed=2, po=3)] == [3, 4, 5, 6, 7, 8]
    assert [p["nr"] for p in okno(punkty[:3], przed=2, po=3)] == [1, 2, 3]  # bez następnej: od początku
    koniec = [{"nr": i, "stan": "zaliczona"} for i in range(1, 9)] + [{"nr": 9, "stan": "nastepna"}]
    assert [p["nr"] for p in okno(koniec, przed=2, po=3)] == [4, 5, 6, 7, 8, 9]  # przy końcu okno się nie kurczy


def test_zrobiona_lekcja_z_dowolnym_wynikiem_otwiera_nastepna():
    lekcje = pd_.wczytaj_lekcje()
    ids = list(lekcje["lekcja"])
    zrobione = pd_.zrobione({ids[0]: 0.3}, lekcje)
    assert zrobione == {ids[0]}
    assert ids[1] in pd_.dostepne(lekcje, zrobione)
    assert pd_.nastepna(lekcje, zrobione) == ids[1]


def test_test_rozdzialu_z_dowolnym_wynikiem_tez_robi_lekcje_slownictwa():
    lekcje = pd_.wczytaj_lekcje()
    w = lekcje[lekcje["rodzaj"] == "slownictwo"].iloc[0]
    assert w["lekcja"] in pd_.zrobione({}, lekcje, {w["zakres"]: 0.5})


def test_slaba_powtorka_na_skroty_nie_otwiera_kolejnego_poziomu():
    lekcje = pd_.wczytaj_lekcje()
    ids = list(lekcje["lekcja"])
    p = lekcje.loc[lekcje["rodzaj"] == "powtorka", "lekcja"].iloc[0]
    przed = ids[ids.index(p) - 1]
    assert p not in pd_.zrobione({p: 0.2}, lekcje)
    assert p in pd_.zrobione({p: 0.8}, lekcje)
    assert p in pd_.zrobione({przed: 0.2, p: 0.2}, lekcje)


def test_kazda_lekcja_dnia_otwiera_jedna_lekcje_wiecej():
    lekcje = pd_.wczytaj_lekcje()
    ids = list(lekcje["lekcja"])
    otwarte = pd_.dostepne(lekcje, set(ids[:3]), dodatkowe=1)
    assert ids[4] in otwarte and ids[5] not in otwarte
