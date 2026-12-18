from types import SimpleNamespace

from interview_english.korekta import MODEL
from interview_english.rekruter import PROSBA_O_OCENE, instrukcja, odpowiedz


class Klient:
    def __init__(self, wynik):
        self.argumenty = None
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))
        self._wynik = wynik

    def _create(self, **kwargs):
        self.argumenty = kwargs
        return self._wynik


def blok(tekst, typ="text"):
    return SimpleNamespace(type=typ, text=tekst)


def test_instrukcja_zawiera_role_i_poziom():
    tekst = instrukcja("Data engineer", "InPost", "B1")
    assert "Data engineer" in tekst and "InPost" in tekst and "B1" in tekst


def test_pierwsza_wiadomosc_startuje_rozmowe():
    k = Klient(SimpleNamespace(stop_reason="end_turn", content=[blok("Hello! Tell me about yourself.")]))
    assert odpowiedz([], "Data analyst", "Allegro", "B1", k) == "Hello! Tell me about yourself."
    assert k.argumenty["model"] == MODEL
    assert k.argumenty["messages"][0]["role"] == "user"  # API wymaga zaczęcia od użytkownika


def test_laczy_tylko_bloki_tekstowe():
    k = Klient(SimpleNamespace(stop_reason="end_turn", content=[blok("", "thinking"), blok("A"), blok("B")]))
    assert odpowiedz([{"role": "user", "content": "hi"}], "x", "y", "B1", k) == "A\nB"


def test_odmowa():
    k = Klient(SimpleNamespace(stop_reason="refusal", content=[]))
    assert "nie" in odpowiedz([{"role": "user", "content": "hi"}], "x", "y", "B1", k).lower()


def test_prosba_o_ocene_po_polsku():
    assert "Polish" in PROSBA_O_OCENE
