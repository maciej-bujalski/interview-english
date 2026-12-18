from interview_english.mowa import ocen_wymowe, slowa_na_minute, sekundy, slownie


def test_slownie_zamienia_cyfry_na_slowa():
    assert slownie("I have worked for 5 years and 20 days") == "I have worked for five years and twenty days"


def test_ocena_wymowy_nie_karze_za_cyfry():
    w = ocen_wymowe("I have worked with data for 5 years", "I have worked with data for five years.")
    assert w.trafnosc == 1.0


def test_ocena_wymowy_wskazuje_niezrozumiane_slowa():
    w = ocen_wymowe("I have work with data", "I have worked with data.")
    assert [s for s, ok in w.slowa if not ok] == ["worked"]


def test_tempo_i_dlugosc_nagrania():
    audio = {"bytes": b"\x00" * 16000 * 2 * 3, "sample_rate": 16000, "sample_width": 2}
    assert sekundy(audio) == 3.0
    assert slowa_na_minute("one two three four five six", 3.0) == 120
    assert slowa_na_minute("", 0) == 0
