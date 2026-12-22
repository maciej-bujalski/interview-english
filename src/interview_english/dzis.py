"""Ekran „Dziś”: lekcja dnia jednym przyciskiem, punkty XP, poziom gracza i odznaki (jak w Duolingo).

Lekcja miesza wszystko po trochu: powtórki słówek (SM-2), jeden temat gramatyki, zdania do powiedzenia na głos,
jedno zadanie ze słowotwórstwa (słowo-klucz jak w B2 First) i jeden phrasal verb.
"""

import random
from dataclasses import dataclass
from datetime import date

import pandas as pd

from interview_english.notatnik import MOJE
from interview_english.fiszki import Karta, do_powtorki

XP_ZA_DOBRA = 10
XP_ZA_LEKCJE = 20
ROZDZIAL_PHRASAL = "O10"
SLOWOTWORSTWO = "Słowotwórstwo"
ILE = {"slowko": 5, "slowko_en": 2, "gramatyka": 3, "zdanie": 3, "slowotworstwo": 1, "phrasal": 1}


@dataclass(frozen=True)
class Zadanie:
    rodzaj: str  # slowko / slowko_en / gramatyka / zdanie / slowotworstwo / phrasal
    tresc: str  # to, co widać (po polsku albo zdanie z luką)
    odpowiedz: str
    podpowiedz: str = ""
    przyklad: str = ""  # pokazywany po odpowiedzi
    temat: str = ""  # gramatyka: temat; słówko: klucz karty SM-2
    tlumaczenie: str = ""  # polskie tłumaczenie całego zdania (słowotwórstwo, phrasal), pokazywane po odpowiedzi


def _tekst(x) -> str:
    """Pusta komórka z CSV (NaN) jako pusty tekst."""
    return x if isinstance(x, str) else ""


def przyklad_z_tlumaczeniem(przyklad, przyklad_pl) -> str:
    """Zdanie z przykładem i jego tłumaczeniem, pokazywane po odpowiedzi na słówko."""
    en, pl = _tekst(przyklad), _tekst(przyklad_pl)
    return f"{en} ({pl})" if en and pl else en or pl


@dataclass(frozen=True)
class Odznaka:
    nazwa: str
    opis: str
    zdobyta: bool


# nazwa, opis, warunek na (seria, opanowane, xp, lekcje)
ODZNAKI = [
    ("Pierwsza lekcja", "Ukończ pierwszą lekcję dnia", lambda s, o, x, l: l >= 1),
    ("3 dni z rzędu", "Ucz się trzy dni pod rząd", lambda s, o, x, l: s >= 3),
    ("Tydzień z rzędu", "Seria 7 dni", lambda s, o, x, l: s >= 7),
    ("Miesiąc z rzędu", "Seria 30 dni", lambda s, o, x, l: s >= 30),
    ("10 lekcji", "Ukończ 10 lekcji dnia", lambda s, o, x, l: l >= 10),
    ("50 lekcji", "Ukończ 50 lekcji dnia", lambda s, o, x, l: l >= 50),
    ("10 słówek", "10 słówek opanowanych (powtórka co 21+ dni)", lambda s, o, x, l: o >= 10),
    ("100 słówek", "100 słówek opanowanych", lambda s, o, x, l: o >= 100),
    ("500 słówek", "500 słówek opanowanych", lambda s, o, x, l: o >= 500),
    ("1000 XP", "Zbierz 1000 punktów", lambda s, o, x, l: x >= 1000),
    ("5000 XP", "Zbierz 5000 punktów", lambda s, o, x, l: x >= 5000),
]


def poziom_gracza(xp: int) -> tuple[int, int, int]:
    """(poziom, XP zdobyte w tym poziomie, XP potrzebne na cały poziom). Poziom 1 to 100 XP, każdy kolejny o 50 więcej."""
    poziom, potrzeba = 1, 100
    while xp >= potrzeba:
        xp -= potrzeba
        poziom, potrzeba = poziom + 1, potrzeba + 50
    return poziom, xp, potrzeba


def temat_dnia(dostepne: list[str], wyniki: dict[str, tuple[int, int]]) -> str | None:
    """Pierwszy temat jeszcze nie ćwiczony (w kolejności nauki), a gdy wszystkie były: ten z najniższym wynikiem."""
    if not dostepne:
        return None
    nowe = [t for t in dostepne if t not in wyniki]
    if nowe:
        return nowe[0]
    return min(dostepne, key=lambda t: wyniki[t][0] / wyniki[t][1])


def xp_za_lekcje(dobre: int, wszystkie: int) -> int:
    """Punkty za dobre odpowiedzi plus premia za ukończenie; lekcja bez błędu daje podwójną premię."""
    premia = 2 * XP_ZA_LEKCJE if wszystkie and dobre == wszystkie else XP_ZA_LEKCJE
    return dobre * XP_ZA_DOBRA + premia


def uloz_lekcje(slowka: pd.DataFrame, gramatyka: pd.DataFrame, zdania: pd.DataFrame, karty: dict[str, Karta],
                dzis: date, wyniki_gram: dict[str, tuple[int, int]], los: random.Random,
                rodziny: pd.DataFrame | None = None, phrasal: pd.DataFrame | None = None,
                mnoznik: int = 1, poziom: str | None = None) -> list[Zadanie]:
    """Lekcja dnia; mnoznik 2 lub 3 to dłuższa lekcja (więcej zadań każdego rodzaju).

    Nowe słówka najpierw z mojego poziomu (poziom), żeby na B2 nie dostawać w kółko słówek z A2."""
    ile = {k: v * mnoznik for k, v in ILE.items()}
    zadania: list[Zadanie] = []

    # phrasal verb: z modułu Phrasal verbs (zdanie z luką), a gdy go nie podano, ze słówek z rozdziału O10;
    # wybieramy go najpierw, żeby nie pojawił się drugi raz wśród słówek
    p = pv = None
    if phrasal is not None and len(phrasal):
        pv = phrasal.sample(min(ile["phrasal"], len(phrasal)), random_state=_ziarno(los))
    else:
        z_rozdzialu = slowka[slowka["rozdzial"] == ROZDZIAL_PHRASAL]
        if len(z_rozdzialu):
            p = z_rozdzialu.sample(1, random_state=_ziarno(los)).iloc[0]

    # słówka: zaległe powtórki SM-2 (najstarsze pierwsze), dopełnione nowymi kartami
    pula = slowka[slowka["slowo"] != (p["slowo"] if p is not None else None)].set_index("slowo")
    karty_puli = [karty.get(s, Karta(s)) for s in pula.index]
    do_nauki = do_powtorki(karty_puli, dzis)
    zalegle = sorted((k for k in do_nauki if k.termin is not None), key=lambda k: k.termin)
    nowe = [k for k in do_nauki if k.termin is None]
    los.shuffle(nowe)
    if poziom is not None and "poziom" in pula.columns:
        nowe.sort(key=lambda k: pula.loc[k.slowo, "poziom"] != poziom)  # sortowanie stabilne: reszta losowo
    if "rozdzial" in pula.columns:  # słówka z mojego notatnika przed resztą nowych
        nowe.sort(key=lambda k: pula.loc[k.slowo, "rozdzial"] != MOJE)
    kolejka = zalegle + nowe
    for k in kolejka[:ile["slowko"]]:
        w = pula.loc[k.slowo]
        zadania.append(Zadanie("slowko", w["tlumaczenie"], k.slowo, przyklad=w["przyklad"], temat=k.slowo,
                               tlumaczenie=przyklad_z_tlumaczeniem(w["przyklad"], w.get("przyklad_pl"))))
    # w drugą stronę (angielskie słowo → polskie), żeby rozpoznawać słowa, a nie tylko je przywoływać
    reszta = kolejka[ile["slowko"]:] or kolejka
    for k in reszta[:ile["slowko_en"]]:
        w = pula.loc[k.slowo]
        zadania.append(Zadanie("slowko_en", k.slowo, w["tlumaczenie"], przyklad=w["przyklad"], temat=k.slowo,
                               tlumaczenie=przyklad_z_tlumaczeniem(w["przyklad"], w.get("przyklad_pl"))))

    # gramatyka: jeden temat dnia, 3 zdania z luką
    bez_slowotw = gramatyka[gramatyka["temat"] != SLOWOTWORSTWO]
    dostepne = list(dict.fromkeys(bez_slowotw["temat"]))
    temat = temat_dnia(dostepne, wyniki_gram)
    if temat:
        z_tematu = bez_slowotw[bez_slowotw["temat"] == temat]
        for w in z_tematu.sample(min(ile["gramatyka"], len(z_tematu)), random_state=_ziarno(los)).itertuples():
            zadania.append(Zadanie("gramatyka", w.zdanie, w.odpowiedz, w.podpowiedz or "", temat=temat,
                                   tlumaczenie=_tekst(getattr(w, "zdanie_pl", ""))))

    # zdania do powiedzenia na głos: samoocena po odkryciu wzoru
    for w in zdania.sample(min(ile["zdanie"], len(zdania)), random_state=_ziarno(los)).itertuples():
        zadania.append(Zadanie("zdanie", w.pl, w.en))

    # słowotwórstwo: zdanie z luką i słowo-klucz wielkimi literami (format B2 First Part 3)
    # źródło: rodziny słów (wszystkie poziomy), a gdy ich nie podano, ćwiczenia z gramatyki
    if rodziny is not None and len(rodziny):
        for w in rodziny.sample(min(ile["slowotworstwo"], len(rodziny)), random_state=_ziarno(los)).itertuples():
            zadania.append(Zadanie("slowotworstwo", w.zdanie, w.odpowiedz, w.haslo, temat=SLOWOTWORSTWO,
                                   tlumaczenie=getattr(w, "zdanie_pl", "") or ""))
    else:
        slowotw = gramatyka[gramatyka["temat"] == SLOWOTWORSTWO]
        for w in slowotw.sample(min(ile["slowotworstwo"], len(slowotw)), random_state=_ziarno(los)).itertuples():
            zadania.append(Zadanie("slowotworstwo", w.zdanie, w.odpowiedz, w.podpowiedz, temat=SLOWOTWORSTWO))

    if pv is not None:  # podpowiedź to znaczenie po polsku, temat to klucz karty SM-2 (phrasal:call off)
        for w in pv.to_dict("records"):
            zadania.append(Zadanie("phrasal", w["zdanie"], w["odpowiedz"], w["znaczenie"], przyklad=w["wzor"],
                                   temat=w["czasownik"], tlumaczenie=w.get("zdanie_pl") or ""))
    elif p is not None:
        zadania.append(Zadanie("phrasal", p["tlumaczenie"], p["slowo"], przyklad=p["przyklad"], temat=p["slowo"]))
    return zadania


def _ziarno(los: random.Random) -> int:
    """Ziarno dla pandas.sample z naszego generatora: ta sama lekcja dla tego samego ziarna (testy)."""
    return los.randrange(2**32)


def odznaki(seria: int, opanowane: int, xp: int, lekcje: int) -> list[Odznaka]:
    return [Odznaka(n, o, bool(w(seria, opanowane, xp, lekcje))) for n, o, w in ODZNAKI]


# forma dla 1, dla 2–4 i dla 5+
OPISY = {"slowko": ("słówko", "słówka", "słówek", " (najpierw powtórki)"),
         "slowko_en": ("słówko", "słówka", "słówek", " z angielskiego na polski"),
         "gramatyka": ("zdanie", "zdania", "zdań", " z gramatyki z jednego tematu"),
         "zdanie": ("zdanie", "zdania", "zdań", " do powiedzenia na głos"),
         "slowotworstwo": ("zadanie", "zadania", "zadań", " ze słowotwórstwa"),
         "phrasal": ("phrasal verb", "phrasal verbs", "phrasal verbs", "")}


def odmien(n: int, jeden: str, kilka: str, wiele: str) -> str:
    """Polska odmiana po liczbie: 1 zadanie, 2 zadania, 5 zadań, 12 zadań, 22 zadania."""
    if n == 1:
        return jeden
    return kilka if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else wiele


def kolejka_poprawek(poprawki: list[int], nr: int, dobra: bool) -> list[int]:
    """Numery zadań do powtórzenia na końcu lekcji: dobre wypada z kolejki, złe trafia na jej koniec."""
    reszta = [p for p in poprawki if p != nr]
    return reszta if dobra else reszta + [nr]


def do_poznania(zadania: list[Zadanie], nr: int, nowe: set[str], pokazane: set[str], ile: int = 5) -> list[Zadanie]:
    """Nowe słówka do obejrzenia, zanim lekcja o nie zapyta: to z zadania nr i najbliższe następne. Pusto, gdy nie trzeba."""
    czekaja = [z for z in zadania[nr:] if z.rodzaj in ("slowko", "slowko_en") and z.temat in nowe - pokazane]
    return czekaja[:ile] if czekaja and czekaja[0] is zadania[nr] else []


def opis_lekcji(zadania: list[Zadanie]) -> str:
    """Opis lekcji z tym, co naprawdę w niej jest (np. słowotwórstwo jest dopiero od poziomu B2)."""
    ile: dict[str, int] = {}
    for z in zadania:
        ile[z.rodzaj] = ile.get(z.rodzaj, 0) + 1
    czesci = [f"{n} {odmien(n, *OPISY[r][:3])}{OPISY[r][3]}" for r, n in ile.items()]
    lista = ", ".join(czesci[:-1]) + " i " + czesci[-1] if len(czesci) > 1 else "".join(czesci)
    return f"{lista[0].upper()}{lista[1:]}. Za każdą dobrą odpowiedź {XP_ZA_DOBRA} XP, za ukończenie premia, a bez błędu podwójna."
