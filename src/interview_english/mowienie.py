"""Mówienie i swoboda: monolog na czas (jak B2 First Speaking Part 2), pytania Part 1 i Part 4, opowieści z pracy
i shadowing (powtarzanie za lektorem).

Dane: dane/mowienie.json z trzema listami: monologi, pytania, praca. Nagranie rozpoznaje mowa.rozpoznaj (darmowe);
tutaj jest analiza rozpoznanego (albo wpisanego) tekstu: długość, czas, tempo, łączniki, wypełniacze (um, you know)
oraz to, czego egzaminator słucha w Part 2: porównania dwóch sytuacji i spekulacji (might, probably, it looks as if).
"""

import copy
import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from interview_english.pisanie import Punkt, _wzorzec, laczniki, liczba_slow, podswietl_laczniki

PLIK = Path(__file__).resolve().parents[2] / "dane" / "mowienie.json"
RODZAJE = ("monologi", "pytania", "praca")

# łączniki typowe dla mowy, dodawane do pisemnych z pisanie.LACZNIKI
LACZNIKI_MOWY = ("actually", "to be honest", "i mean", "anyway", "the thing is", "as far as i'm concerned",
                 "in my experience", "on the whole", "by the way", "what i mean is", "let me think", "for me",
                 "after that", "in the end", "at first")
POROWNANIA = ("whereas", "while", "both", "neither", "in the first", "in the second", "on the other hand",
              "compared with", "compared to", "similar", "different", "difference", "unlike", "in contrast",
              "the same", "more than", "less than")
SPEKULACJE = ("might", "may", "could", "probably", "perhaps", "maybe", "it looks as if", "it looks like",
              "they look", "seem", "seems", "i imagine", "i guess", "i suppose", "must be", "can't be", "i'd say")
WYPELNIACZE = ("um", "uh", "er", "erm", "you know", "sort of", "kind of", "basically")

# rodzaj wypowiedzi: (min. słów, czas od, czas do w sekundach, min. łączników)
CELE = {"monolog": (80, 50, 75, 3), "pytanie": (25, 15, 60, 1), "praca": (80, 60, 150, 3)}
TEMPO_OD, TEMPO_DO = 90, 170


@dataclass(frozen=True)
class Analiza:
    slowa: int
    sekundy: float | None
    tempo: int | None  # słowa na minutę; None, gdy tekst był wpisany, a nie nagrany
    laczniki: list[str]
    wypelniacze: dict[str, int]
    lista: list[Punkt] = field(default_factory=list)


@lru_cache(maxsize=None)
def _plik(sciezka: Path, zmiana: float) -> dict:
    return json.loads(sciezka.read_text(encoding="utf-8"))


def wczytaj(sciezka: Path = PLIK) -> dict:
    return copy.deepcopy(_plik(sciezka, sciezka.stat().st_mtime))


def _w_kolejnosci(tekst: str, frazy) -> list[str]:
    trafienia = []
    for f in frazy:
        m = re.search(_wzorzec(f), tekst, re.IGNORECASE)
        if m:
            trafienia.append((m.start(), f))
    return [f for _, f in sorted(trafienia)]


def laczniki_mowione(tekst: str) -> list[str]:
    """Łączniki z pisania i typowe dla mowy, w kolejności pierwszego użycia, bez powtórzeń."""
    pozycje = {f: re.search(_wzorzec(f), tekst, re.IGNORECASE).start() for f in laczniki(tekst)}
    for f in _w_kolejnosci(tekst, LACZNIKI_MOWY):
        pozycje.setdefault(f, re.search(_wzorzec(f), tekst, re.IGNORECASE).start())
    # „well” tylko na początku zdania (Well, I think...), nie w „as well”
    well = re.search(r"(?:^|[.!?]\s+)(well)\b", tekst, re.IGNORECASE)
    if well:
        pozycje["well"] = well.start(1)
    return sorted(pozycje, key=pozycje.get)


def porownania(tekst: str) -> list[str]:
    znalezione = _w_kolejnosci(tekst, POROWNANIA)
    stopien = re.search(r"\b(\w+er|more \w+|less \w+) than\b", tekst, re.IGNORECASE)  # bigger than, more relaxed than
    if stopien and stopien.group(0).lower() not in znalezione:
        znalezione.append(stopien.group(0).lower())
    return znalezione


def spekulacje(tekst: str) -> list[str]:
    return _w_kolejnosci(tekst, SPEKULACJE)


def wypelniacze(tekst: str) -> dict[str, int]:
    """Ile razy padły wypełniacze. „like” tylko po przecinku lub kropce (", like the job"), bo „I like” to czasownik."""
    wynik = {f: len(re.findall(_wzorzec(f), tekst, re.IGNORECASE)) for f in WYPELNIACZE}
    wynik["like"] = len(re.findall(r"[,.]\s*like\b", tekst, re.IGNORECASE))
    kolejnosc = {f: tekst.lower().find(f) for f in wynik}
    return {f: n for f, n in sorted(wynik.items(), key=lambda x: kolejnosc[x[0]]) if n}


def ocena_tempa(tempo: int) -> str:
    """Swobodna rozmowa po angielsku to ok. 110–150 słów na minutę."""
    if tempo < TEMPO_OD:
        return "Wolno: spróbuj mówić płynniej, łącz zdania (and, because, so) zamiast robić długie przerwy."
    if tempo < 110:
        return "Spokojnie: dobre tempo na egzamin, wyraźnie i bez pośpiechu."
    if tempo <= 150:
        return "Swobodnie: tempo jak w naturalnej rozmowie."
    if tempo <= TEMPO_DO:
        return "Żywo: szybko, ale jeszcze zrozumiale. Pilnuj wyraźnych końcówek (-ed, -s)."
    return "Szybko: zwolnij trochę, egzaminator musi wszystko zrozumieć."


def czas_slownie(sekundy: float) -> str:
    s = int(sekundy)
    return f"{s // 60}:{s % 60:02d}"


def analiza(tekst: str, sekundy: float | None, rodzaj: str) -> Analiza:
    """Lista kontrolna wypowiedzi. sekundy=None, gdy tekst był wpisany ręcznie: wtedy bez czasu i tempa."""
    min_slow, czas_od, czas_do, min_lacz = CELE[rodzaj]
    n = liczba_slow(tekst)
    tempo = round(n / sekundy * 60) if sekundy else None
    lacz, wyp = laczniki_mowione(tekst), wypelniacze(tekst)
    lista = [Punkt("Długość", n >= min_slow, f"{n} słów, cel: co najmniej {min_slow}." +
                   ("" if n >= min_slow else " Rozwiń: podaj powód i przykład z własnego życia."))]
    if sekundy:
        lista.append(Punkt("Czas", czas_od <= sekundy <= czas_do,
                           f"{czas_slownie(sekundy)}, cel: {czas_slownie(czas_od)}–{czas_slownie(czas_do)}."
                           + (" Za krótko: mów, aż egzaminator przerwie." if sekundy < czas_od else "")
                           + (" Za długo: skup się na pytaniu." if sekundy > czas_do else "")))
        lista.append(Punkt("Tempo", TEMPO_OD <= tempo <= TEMPO_DO, f"{tempo} słów na minutę. {ocena_tempa(tempo)}"))
    lista.append(Punkt("Łączniki", len(lacz) >= min_lacz,
                       (f"Użyte: {', '.join(lacz)}. " if lacz else "Brak łączników. ")
                       + f"Cel: co najmniej {min_lacz} (however, because of that, actually, on the other hand)."))
    ile_wyp = sum(wyp.values())
    limit_wyp = max(2, n // 40)
    lista.append(Punkt("Wypełniacze", ile_wyp <= limit_wyp,
                       "Bez nadmiaru um, you know, sort of." if not wyp else
                       f"{', '.join(f'{f} ×{k}' for f, k in wyp.items())}. Zamiast um zrób krótką pauzę "
                       "albo powiedz Let me think albo That's a good question."))
    if rodzaj == "monolog":
        por, spek = porownania(tekst), spekulacje(tekst)
        lista.append(Punkt("Porównanie", bool(por),
                           (f"Użyte: {', '.join(por)}. " if por else "")
                           + "W Part 2 porównujesz obie sytuacje (whereas, both, in the first one..., more ... than)."))
        lista.append(Punkt("Spekulacja", bool(spek),
                           (f"Użyte: {', '.join(spek)}. " if spek else "")
                           + "Zgaduj, co czują ludzie i dlaczego (they might be, it looks as if, probably)."))
    if rodzaj == "praca":
        wynik = bool(re.search(r"\b(as a result|result|in the end|managed to|i learnt|i learned|lesson)\b", tekst, re.I))
        lista.append(Punkt("Wynik i wniosek", wynik,
                           "Zakończ wynikiem i tym, czego się nauczyłeś (As a result..., I learnt that...)."))
    return Analiza(n, sekundy, tempo, lacz, wyp, lista)


def podswietl(tekst: str) -> str:
    """HTML wypowiedzi z zaznaczonymi łącznikami pisemnymi i typowymi dla mowy."""
    return podswietl_laczniki(tekst, LACZNIKI_MOWY)


XP_ZA_WYPOWIEDZ = 5
XP_MAKS_ZA_SLOWA = 15


def xp_za_wypowiedz(slowa: int) -> int:
    """5 XP za każdą wypowiedź i 1 XP za każde 10 słów, najwyżej 15."""
    return XP_ZA_WYPOWIEDZ + min(slowa // 10, XP_MAKS_ZA_SLOWA)


# Stoper w przeglądarce: przycisk startuje odliczanie od data-sekundy; po zerze napis „Czas minął”.
# Nagrywanie (streamlit-mic-recorder) to osobna ramka, więc stoper uruchamiasz sam, razem z nagraniem.
SKRYPT_STOPERA = """<script>
if (!window.stoperMowy) {
  window.stoperMowy = true;
  document.addEventListener("click", (e) => {
    const b = e.target.closest && e.target.closest("button.stoper");
    if (!b) return;
    clearInterval(window.stoperId);
    const koniec = Date.now() + Number(b.dataset.sekundy) * 1000;
    const pokaz = () => {
      const s = Math.max(0, Math.round((koniec - Date.now()) / 1000));
      b.textContent = s ? Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0") : "Czas minął";
      b.dataset.stan = s ? "trwa" : "koniec";
      if (!s) clearInterval(window.stoperId);
    };
    pokaz();
    window.stoperId = setInterval(pokaz, 250);
  });
}
</script>"""
