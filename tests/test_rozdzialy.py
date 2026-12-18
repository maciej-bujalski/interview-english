from datetime import date

import pandas as pd

from interview_english.fiszki import Karta
from interview_english.materialy import postep_rozdzialow, wczytaj


def test_kazde_slowko_ma_istniejacy_rozdzial_i_rozdzialy_sa_pelne():
    slowka, rozdzialy = wczytaj("slowka"), wczytaj("rozdzialy")
    assert set(slowka["rozdzial"]) == set(rozdzialy["rozdzial"])
    assert (slowka.groupby("rozdzial").size() >= 15).all()
    assert set(rozdzialy["sciezka"]) == {"ogolny", "techniczny"}


def test_postep_rozdzialow():
    slowka = pd.DataFrame({"slowo": ["a", "b", "c", "d"], "rozdzial": ["O1", "O1", "O1", "T1"]})
    karty = {"a": Karta("a", 5, 30, 2.5, date(2027, 1, 1)), "b": Karta("b", 1, 1, 2.5, date(2026, 12, 19))}
    p = postep_rozdzialow(slowka, karty).set_index("rozdzial")
    assert p.loc["O1"].to_dict() == {"slowka": 3, "opanowane": 1, "w_nauce": 1, "nowe": 1}
    assert p.loc["T1", "nowe"] == 1
