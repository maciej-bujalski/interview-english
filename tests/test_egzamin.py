import random

from interview_english.egzamin import ZALICZENIE, uloz_egzamin
from interview_english.materialy import do_poziomu, wczytaj


def test_egzamin_ma_rozne_typy_zadan_z_poziomu():
    s, g = do_poziomu(wczytaj("slowka"), "B1"), do_poziomu(wczytaj("gramatyka"), "B1")
    zadania = uloz_egzamin(s, g, random.Random(3))
    assert len(zadania) == 20
    typy = [z.typ for z in zadania]
    assert typy.count("slowko") == 10 and typy.count("gramatyka") == 6 and typy.count("luka") == 4
    assert all(z.odpowiedz for z in zadania)
    assert ZALICZENIE == 0.8
