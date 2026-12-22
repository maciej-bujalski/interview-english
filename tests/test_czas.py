import os
import time
from datetime import date, datetime

from interview_english.czas import ustaw_polski_czas


def test_dzien_zmienia_sie_o_polnocy_w_polsce(monkeypatch):
    monkeypatch.setenv("TZ", "UTC")  # tak ustawiony jest serwer w chmurze
    time.tzset()
    chwila = 1798067580  # 2026-12-23 23:13 UTC
    assert date.fromtimestamp(chwila) == date(2026, 12, 23)
    ustaw_polski_czas()
    assert datetime.fromtimestamp(chwila) == datetime(2026, 12, 24, 0, 13)
    lato = 1783549800  # 2026-07-08 22:30 UTC, czas letni
    assert datetime.fromtimestamp(lato) == datetime(2026, 7, 9, 0, 30)
    assert os.environ["TZ"] == "Europe/Warsaw"
