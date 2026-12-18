from interview_english.dyktando import porownaj


def test_identyczne_bez_wzgledu_na_wielkosc_liter_i_interpunkcje():
    w = porownaj("i have worked here for five years", "I have worked here for five years.")
    assert w.trafnosc == 1.0
    assert all(ok for _, ok in w.slowa)


def test_brakujace_i_zle_slowa_sa_oznaczone():
    w = porownaj("I work here for years", "I have worked here for five years.")
    assert [s for s, ok in w.slowa if not ok] == ["have", "worked", "five"]
    assert w.trafnosc == 4 / 7


def test_skroty_traktowane_jak_slowa():
    assert porownaj("I'm not sure", "I'm not sure.").trafnosc == 1.0
