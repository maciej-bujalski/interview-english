import random

import pandas as pd

from interview_english.materialy import wczytaj
from interview_english.rozmowa import ETAPY, ocen_odpowiedz, ulozona_rozmowa

PYTANIA = pd.DataFrame({
    "etap": ["powitanie", "o sobie", "doswiadczenie", "doswiadczenie", "techniczne", "zakonczenie"],
    "pytanie": list("abcdef"), "poziom": ["A2"] * 6,
})


def test_rozmowa_idzie_po_etapach_po_jednym_pytaniu():
    r = ulozona_rozmowa(PYTANIA, random.Random(1))
    assert [p["etap"] for p in r] == ["powitanie", "o sobie", "doswiadczenie", "techniczne", "zakonczenie"]


def test_ocena_odpowiedzi_liczy_slowa_i_zwroty():
    o = ocen_odpowiedz("I have worked with SQL for five years. I was responsible for reports.",
                       "I have worked | responsible for | stakeholders")
    assert o.slowa == 13
    assert o.uzyte == ["I have worked", "responsible for"]
    assert o.brakujace == ["stakeholders"]


def test_ocena_pustej_odpowiedzi():
    o = ocen_odpowiedz("", "a | b")
    assert o.slowa == 0 and o.uzyte == []


def test_plik_pytan():
    df = wczytaj("pytania")
    assert set(df["etap"]) == set(ETAPY)
    assert df[["pytanie", "wskazowka", "wzor", "zwroty"]].notna().all().all()
    assert (df["zwroty"].str.count(r"\|") >= 2).all()


def test_bank_pytan_rekrutacyjnych_50_kompletnych():
    p = wczytaj("pytania")
    assert len(p) >= 50
    assert not p["pytanie"].duplicated().any()
    assert set(p["etap"]) == set(ETAPY)
    assert set(p["poziom"]) <= {"A2", "B1", "B2"}
    for w in p.itertuples():
        assert w.pytanie.strip().endswith("?") or w.pytanie.strip().endswith("."), w.pytanie
        assert w.tlumaczenie.strip() and w.wskazowka.strip() and w.wzor.strip(), w.pytanie
        # każdy podany zwrot naprawdę występuje we wzorze, żeby ocena „użyte zwroty” była uczciwa
        assert ocen_odpowiedz(w.wzor, w.zwroty).brakujace == [], w.pytanie
