import pytest

from interview_english.literowki import ocen_tekst, zaznacz


@pytest.mark.parametrize("odp, wzor", [("warehose", "warehouse"), ("recieve", "receive"), ("data warehosue", "data warehouse"),
                                       ("datawarehouse", "data warehouse"), ("meetings", "meeting"), ("neighborhood", "neighbourhood")])
def test_literowka_w_slowku(odp, wzor):
    assert ocen_tekst(odp, wzor) == "literowka"


@pytest.mark.parametrize("odp, wzor", [("weather", "whether"), ("form", "from"), ("quiet", "quite"), ("cat", "car"), ("", "query"),
                                       ("to look at", "to look for"), ("deadline", "headline")])
def test_inne_slowo_to_blad_a_nie_literowka(odp, wzor):
    assert ocen_tekst(odp, wzor) == "zle"


@pytest.mark.parametrize("odp, wzor", [("work", "worked"), ("works", "worked"), ("maked", "made"), ("maked", "make"), ("has worked", "have worked"),
                                       ("write", "wrote"), ("goed", "went"), ("call off", "called off"), ("is", "was"),
                                       ("informations", "information"), ("inpossible", "impossible"), ("runing", "runs")])
def test_pomylony_czas_albo_forma_to_blad(odp, wzor):
    assert ocen_tekst(odp, wzor, "forma") == "zle"


@pytest.mark.parametrize("odp, wzor", [("have workked", "have worked"), ("stoped", "stopped"), ("studyed", "studied"), ("succesful", "successful"),
                                       ("writting", "writing"), ("have writen", "have written / 've written")])
def test_literowka_w_dobrej_formie(odp, wzor):
    assert ocen_tekst(odp, wzor, "forma") == "literowka"


def test_dobre_odpowiedzi_i_warianty():
    assert ocen_tekst("Data Warehouse", "data warehouse") == "dobrze"
    assert ocen_tekst("deploy", "to deploy") == "dobrze"
    assert ocen_tekst("i'm", "I am / I'm", "forma") == "dobrze"


def test_polskie_znaczenie_bez_ogonkow_i_z_drobna_literowka_jest_dobre():
    assert ocen_tekst("wartosc domyslna", "wartość domyślna", "polski") == "dobrze"
    assert ocen_tekst("zapytanje", "zapytanie, kwerenda", "polski") == "dobrze"
    assert ocen_tekst("kwerenda", "zapytanie, kwerenda", "polski") == "dobrze"
    assert ocen_tekst("odfiltrowac", "odfiltrować (usunąć)", "polski") == "dobrze"
    assert ocen_tekst("tabela", "zapytanie, kwerenda", "polski") == "zle"
    assert ocen_tekst("", "zapytanie", "polski") == "zle"


def test_zaznacz_pokazuje_gdzie_jest_blad_ale_nie_zdradza_litery():
    assert zaznacz("warehose", "warehouse") == [("wareho", True), ("_", False), ("se", True)]
    assert zaznacz("runnning", "running")[1][1] is False
    assert "u" not in "".join(t for t, ok in zaznacz("warehose", "warehouse"))
