"""Podręcznik: lekcje po kolei jak w książce, od A2 do B2.

Każda lekcja to teoria (krótko po polsku z przykładami) → kilka ćwiczeń z odpowiedzią od razu → test na końcu.
Zaliczony test (80%) otwiera następną lekcję. Powtórka na końcu poziomu jest zawsze otwarta: to test na skróty,
po którym można od razu przejść dalej, jeśli dany poziom już się zna.

Dane: dane/podrecznik.csv (kolejność wierszy = kolejność lekcji). Zadania nie są przepisywane do osobnego pliku:
lekcja wskazuje, skąd je brać (temat gramatyki, rozdział słówek, części mowy w słowotwórstwie, partykuły phrasal verbs).
"""

import random
from dataclasses import dataclass

import pandas as pd

from interview_english.literowki import ocen_tekst
from interview_english.dzis import XP_ZA_DOBRA, XP_ZA_LEKCJE, Zadanie, _tekst, przyklad_z_tlumaczeniem
from interview_english.egzamin import ZALICZENIE
from interview_english.materialy import POZIOMY, wczytaj
from interview_english.phrasal import grupa
from interview_english.quiz import sprawdz as _sprawdz

RODZAJE = ("gramatyka", "slownictwo", "slowotworstwo", "phrasal", "powtorka")
NAZWY = {"gramatyka": "Gramatyka", "slownictwo": "Słownictwo", "slowotworstwo": "Słowotwórstwo",
         "phrasal": "Phrasal verbs", "powtorka": "Powtórka"}
ILE_CWICZEN = 6
ILE_TESTU = 8
ILE_TESTU_POWTORKI = 12
MIN_PULA = 12  # tyle zadań musi mieć lekcja, żeby test i ćwiczenia się nie powtarzały
# które grupy afiksów (kolumna tworzy w afiksy.csv) pokazać w teorii lekcji słowotwórstwa
AFIKSY = {"rzeczownik": "rzeczownik", "przymiotnik": "przymiotnik", "przyslowek": "przysłówek",
          "czasownik": "czasownik", "przeciwienstwo": "przeciwieństwo"}


@dataclass(frozen=True)
class Materialy:
    """Wszystkie pliki z zadaniami, na wszystkich poziomach (lekcja sama wybiera poziom)."""
    gramatyka: pd.DataFrame
    slowka: pd.DataFrame
    rodziny: pd.DataFrame
    phrasal: pd.DataFrame


def materialy() -> Materialy:
    return Materialy(wczytaj("gramatyka"), wczytaj("slowka"), wczytaj("rodziny"), wczytaj("phrasal"))


def wczytaj_lekcje() -> pd.DataFrame:
    return wczytaj("podrecznik")


def czesci(zakres: str) -> list[str]:
    """Zakres z kilku części, np. „up+down” albo „przyslowek+czasownik”."""
    return [c.strip() for c in zakres.split("+")]


def przyklady(lekcja: dict) -> list[str]:
    return [p.strip() for p in str(lekcja["przyklady"]).split("|") if p.strip()]


def _swoj_poziom(df: pd.DataFrame, poziom: str) -> pd.DataFrame:
    """Najpierw zadania z poziomu lekcji (nowe treści); gdy jest ich za mało, dochodzą niższe poziomy."""
    tylko = df[df["poziom"] == poziom]
    if len(tylko) >= MIN_PULA:
        return tylko
    return df[df["poziom"].isin(POZIOMY[: POZIOMY.index(poziom) + 1])]


def pula(lekcja: dict, m: Materialy, lekcje: pd.DataFrame | None = None) -> list[Zadanie]:
    """Wszystkie zadania, z których losują się ćwiczenia i test tej lekcji."""
    rodzaj, zakres, poziom = lekcja["rodzaj"], lekcja["zakres"], lekcja["poziom"]
    if rodzaj == "gramatyka":  # temat gramatyki ma zdania z kilku poziomów: lekcja bierze cały temat
        df = m.gramatyka[m.gramatyka["temat"] == zakres]
        return [Zadanie("gramatyka", w.zdanie, w.odpowiedz, w.podpowiedz if isinstance(w.podpowiedz, str) else "",
                        temat=zakres, tlumaczenie=_tekst(getattr(w, "zdanie_pl", ""))) for w in df.itertuples()]
    if rodzaj == "slownictwo":
        df = _swoj_poziom(m.slowka[m.slowka["rozdzial"] == zakres], poziom)
        return [Zadanie("slowko", w.tlumaczenie, w.slowo, przyklad=w.przyklad, temat=w.slowo,
                        tlumaczenie=przyklad_z_tlumaczeniem(w.przyklad, getattr(w, "przyklad_pl", "")))
                for w in df.itertuples()]
    if rodzaj == "slowotworstwo":
        df = _swoj_poziom(m.rodziny[m.rodziny["czesc"].isin(czesci(zakres))], poziom)
        return [Zadanie("slowotworstwo", w.zdanie, w.odpowiedz, w.haslo, temat=w.haslo,
                        tlumaczenie=_tekst(getattr(w, "zdanie_pl", ""))) for w in df.itertuples()]
    if rodzaj == "phrasal":
        df = _swoj_poziom(m.phrasal[m.phrasal["czasownik"].map(grupa).isin(czesci(zakres))], poziom)
        return [Zadanie("phrasal", w.zdanie, w.odpowiedz, w.znaczenie, przyklad=w.wzor, temat=w.czasownik,
                        tlumaczenie=_tekst(getattr(w, "zdanie_pl", ""))) for w in df.itertuples()]
    if rodzaj == "powtorka":  # wszystko z lekcji tego poziomu
        if lekcje is None:
            raise ValueError("Powtórka potrzebuje listy lekcji")
        z_poziomu = lekcje[(lekcje["poziom"] == zakres) & (lekcje["rodzaj"] != "powtorka")]
        return [z for w in z_poziomu.to_dict("records") for z in pula(w, m)]
    raise ValueError(f"Nieznany rodzaj lekcji: {rodzaj}")


def rozmiar(lekcja: dict) -> tuple[int, int]:
    """(ćwiczenia, pytania w teście). Powtórka to od razu dłuższy test, bez ćwiczeń."""
    if lekcja["rodzaj"] == "powtorka":
        return 0, ILE_TESTU_POWTORKI
    return ILE_CWICZEN, ILE_TESTU


def uloz(pula: list[Zadanie], ile_cwiczen: int, ile_testu: int, los: random.Random) -> tuple[list[Zadanie], list[Zadanie]]:
    """Ćwiczenia i test bez wspólnych zadań. Przy małej puli test ma pierwszeństwo, ćwiczenia dostają resztę."""
    zadania = list(pula)
    los.shuffle(zadania)
    test = zadania[:ile_testu]
    cwiczenia = zadania[len(test): len(test) + ile_cwiczen]
    return cwiczenia, test


def sprawdz(z: Zadanie, odpowiedz: str) -> bool:
    """W słówkach jedna literówka jest wybaczona; w gramatyce, słowotwórstwie i phrasal verbs forma musi być dokładna."""
    if z.rodzaj == "slowko":
        return ocen_tekst(odpowiedz, z.odpowiedz) != "zle"
    return _sprawdz(odpowiedz, z.odpowiedz, literowki=False)


def zrobione(najlepsze: dict[str, float], lekcje: pd.DataFrame, rozdzialy: dict[str, float] | None = None) -> set[str]:
    """Lekcje z dokończonym testem, bez względu na wynik (słownictwo także testem rozdziału w Kursie).

    Wyjątek: powtórka poziomu zrobiona na skróty (bez lekcji przed nią) liczy się dopiero od 80%."""
    rozdzialy = rozdzialy or {}
    wynik, poprzednia = set(), None
    for w in lekcje.itertuples():
        na_skroty = w.rodzaj == "powtorka" and poprzednia not in wynik
        if (w.lekcja in najlepsze and (not na_skroty or najlepsze[w.lekcja] >= ZALICZENIE)) or (
                w.rodzaj == "slownictwo" and w.zakres in rozdzialy):
            wynik.add(w.lekcja)
        poprzednia = w.lekcja
    return wynik


def dostepne(lekcje: pd.DataFrame, ukonczone: set[str], dodatkowe: int = 0) -> set[str]:
    """Otwarte lekcje: wszystkie do ostatniej zrobionej i jedna za nią, plus każda powtórka (test na skróty).

    dodatkowe: ile lekcji otworzyć ponad to (po jednej za każdą ukończoną lekcję dnia)."""
    ids = list(lekcje["lekcja"])
    ostatnia = max((i for i, l in enumerate(ids) if l in ukonczone), default=-1)
    powtorki = set(lekcje.loc[lekcje["rodzaj"] == "powtorka", "lekcja"])
    return set(ids[: ostatnia + 2 + dodatkowe]) | powtorki


def nastepna(lekcje: pd.DataFrame, ukonczone: set[str]) -> str:
    """Pierwsza otwarta i niezaliczona lekcja; gdy wszystko zaliczone, ostatnia."""
    otwarte = dostepne(lekcje, ukonczone)
    for lekcja in lekcje["lekcja"]:
        if lekcja in otwarte and lekcja not in ukonczone:
            return lekcja
    return lekcje["lekcja"].iloc[-1]


def xp_za_test(dobre: int, wszystkie: int) -> int:
    """Punkty za dobre odpowiedzi w teście i premia, gdy test zaliczony."""
    zaliczony = wszystkie > 0 and dobre / wszystkie >= ZALICZENIE
    return dobre * XP_ZA_DOBRA + (XP_ZA_LEKCJE if zaliczony else 0)


def afiksy_lekcji(lekcja: dict, afiksy: pd.DataFrame) -> pd.DataFrame:
    """Przedrostki i przyrostki do teorii lekcji słowotwórstwa (np. rzeczownik → także rzeczownik (osoba))."""
    szukane = [AFIKSY[c] for c in czesci(lekcja["zakres"]) if c in AFIKSY]
    if szukane == ["przeciwieństwo"]:
        return afiksy[afiksy["tworzy"] == "przeciwieństwo"]
    return afiksy[afiksy["tworzy"].map(lambda t: any(s in t for s in szukane))]


def rozwiazanie(z: Zadanie) -> str:
    """Poprawna odpowiedź pokazywana po sprawdzeniu: słówko z tłumaczeniem albo całe zdanie z wypełnioną luką."""
    if z.rodzaj == "slowko":
        return f"{z.tresc} → {z.odpowiedz}"
    zdanie = z.tresc.replace("____", z.odpowiedz.split("/")[0].strip())
    return f"{zdanie} ({z.podpowiedz})" if z.rodzaj == "phrasal" else zdanie


ZYGZAK = (0, 1, 2, 1, 0, -1, -2, -1)  # przesunięcie kolejnych punktów ścieżki: wije się jak w Duolingo


def mapa(lekcje: pd.DataFrame, ukonczone: set[str], otwarte: set[str], nastepna: str,
         poziom: str | None = None) -> list[dict]:
    """Punkty ścieżki lekcji: numer, tytuł, stan (zaliczona / nastepna / otwarta / zamknieta), przesunięcie
    w bok i znacznik początku poziomu. Z poziomem tylko lekcje tego poziomu (numery zostają z całej książki)."""
    punkty, poprzedni = [], None
    for nr, w in enumerate(lekcje.itertuples(), 1):
        if poziom is None or w.poziom == poziom:
            stan = ("zaliczona" if w.lekcja in ukonczone else "nastepna" if w.lekcja == nastepna
                    else "otwarta" if w.lekcja in otwarte else "zamknieta")
            punkty.append({"nr": nr, "lekcja": w.lekcja, "tytul": w.tytul, "poziom": w.poziom, "stan": stan,
                           "przesuniecie": ZYGZAK[len(punkty) % len(ZYGZAK)], "nowy_poziom": w.poziom != poprzedni})
        poprzedni = w.poziom
    return punkty


def okno(punkty: list[dict], przed: int = 2, po: int = 4) -> list[dict]:
    """Fragment ścieżki wokół następnej lekcji (na ekran telefonu), zawsze przed + 1 + po punktów, jeśli tyle jest."""
    i = next((k for k, p in enumerate(punkty) if p["stan"] == "nastepna"), 0)
    dlugosc = przed + 1 + po
    start = max(0, min(i - przed, len(punkty) - dlugosc))
    return punkty[start:start + dlugosc]
