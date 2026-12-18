from interview_english.korektor import Uwaga, oznacz, sprawdz_tekst


class Odp:
    def __init__(self, dane):
        self._d = dane

    def raise_for_status(self):
        pass

    def json(self):
        return self._d


class Klient:
    def __init__(self, dane):
        self.dane, self.wyslane = dane, None

    def post(self, url, data, timeout):
        self.wyslane = data
        return Odp(self.dane)


DANE = {"matches": [{"offset": 3, "length": 2, "message": "Use 'goes'.", "replacements": [{"value": "goes"}, {"value": "went"}],
                     "rule": {"category": {"name": "Grammar"}}}]}


def test_sprawdz_tekst_zwraca_uwagi_z_fragmentem():
    k = Klient(DANE)
    uwagi = sprawdz_tekst("He go to work.", k)
    assert uwagi == [Uwaga(3, 2, "go", "Use 'goes'.", ["goes", "went"], "Grammar")]
    assert k.wyslane["language"] == "en-GB"


def test_pusty_tekst_nie_wysyla_zapytania():
    k = Klient(DANE)
    assert sprawdz_tekst("  ", k) == [] and k.wyslane is None


def test_oznacz_wstawia_poprawke_w_tekst():
    uwagi = [Uwaga(3, 2, "go", "x", ["goes"], "Grammar")]
    html = oznacz("He go to <work>.", uwagi)
    assert "<s>go</s>" in html and "<b>goes</b>" in html and "&lt;work&gt;" in html
