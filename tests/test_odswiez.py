import types

from interview_english.odswiez import przeladuj_zmienione


def _modul(nazwa, plik):
    m = types.ModuleType(nazwa)
    m.__file__ = plik
    return m


def test_przeladowuje_tylko_moduly_aplikacji_ktore_sie_zmienily():
    stary, nowy, obcy = _modul("pakiet.stary", "a.py"), _modul("pakiet.nowy", "b.py"), _modul("pandas", "c.py")
    nowy._mtime = 5.0
    stary._mtime = 1.0
    czasy = {"a.py": 2.0, "b.py": 5.0, "c.py": 9.0}
    przeladowane = []
    wynik = przeladuj_zmienione({"pakiet.stary": stary, "pakiet.nowy": nowy, "pandas": obcy}, "pakiet.",
                                czas_pliku=czasy.__getitem__, przeladuj=lambda m: przeladowane.append(m.__name__) or m)
    assert wynik == przeladowane == ["pakiet.stary"]
    assert stary._mtime == 2.0


def test_modul_bez_znacznika_jest_przeladowany_raz():
    m = _modul("pakiet.x", "x.py")
    licznik = []
    kwargs = dict(czas_pliku=lambda p: 3.0, przeladuj=lambda mod: licznik.append(1) or mod)
    przeladuj_zmienione({"pakiet.x": m}, "pakiet.", **kwargs)
    przeladuj_zmienione({"pakiet.x": m}, "pakiet.", **kwargs)
    assert len(licznik) == 1
