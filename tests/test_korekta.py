from types import SimpleNamespace

from interview_english.korekta import MODEL, Blad, Korekta, popraw, wiadomosc


class FalszywyKlient:
    """Udaje klienta API: zapamiętuje argumenty i zwraca przygotowaną odpowiedź."""

    def __init__(self, odpowiedz):
        self.argumenty = None
        self.beta = SimpleNamespace(messages=SimpleNamespace(parse=self._parse))
        self._odpowiedz = odpowiedz

    def _parse(self, **kwargs):
        self.argumenty = kwargs
        return self._odpowiedz


KOREKTA = Korekta(poprawiona="I have worked here for five years.",
                  bledy=[Blad(oryginal="I work here since five years", poprawka="I have worked here for five years",
                              wyjasnienie="Present Perfect + for przy czasie trwającym do dziś.")],
                  naturalniej="I've been working here for five years.", poziom="B1", wskazowka="Dodaj przykład.")


def test_wiadomosc_zawiera_pytanie_i_odpowiedz():
    tekst = wiadomosc("Tell me about yourself.", "I work here since five years")
    assert "Tell me about yourself." in tekst and "I work here since five years" in tekst


def test_popraw_zwraca_korekte_i_wysyla_model_oraz_schemat():
    klient = FalszywyKlient(SimpleNamespace(stop_reason="end_turn", parsed_output=KOREKTA))
    assert popraw("Q?", "I work here since five years", klient) == KOREKTA
    assert klient.argumenty["model"] == MODEL
    assert klient.argumenty["output_format"] is Korekta


def test_popraw_przy_odmowie_zwraca_none():
    klient = FalszywyKlient(SimpleNamespace(stop_reason="refusal", parsed_output=None))
    assert popraw("Q?", "abc", klient) is None


def test_pusta_odpowiedz_nie_wywoluje_api():
    klient = FalszywyKlient(None)
    assert popraw("Q?", "   ", klient) is None
    assert klient.argumenty is None
