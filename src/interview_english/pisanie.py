"""Pisanie: zadania jak w B2 First (esej, email, artykuł, recenzja, raport) i w pracy (mail, podsumowanie analizy).

Dane: dane/pisanie.json (zadania z poleceniem, limitem słów i wzorcową odpowiedzią) i dane/zwroty.csv (bank zwrotów).
Lista kontrolna sprawdza to, co da się policzyć bez AI: długość, akapity, różne łączniki, rejestr (skróty
i potoczne słowa w tekście formalnym) i elementy typowe dla rodzaju tekstu (powitanie, zakończenie, rekomendacja...).
Gramatykę i pisownię sprawdza osobno darmowy LanguageTool (korektor.py).
"""

import copy
import html
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import pandas as pd

from interview_english.materialy import wczytaj

PLIK = Path(__file__).resolve().parents[2] / "dane" / "pisanie.json"

TYPY = {
    "esej": "Esej",
    "email": "Email / list",
    "artykul": "Artykuł",
    "recenzja": "Recenzja",
    "raport": "Raport",
    "mail_praca": "Mail w pracy",
    "podsumowanie": "Podsumowanie analizy",
}
GRUPY = ("B2 First", "W pracy")
REJESTRY = ("formalny", "neutralny", "nieformalny")

# ile akapitów (bloków oddzielonych pustą linią) to minimum; w mailu powitanie i pożegnanie to osobne bloki
MIN_AKAPITOW = {"esej": 4, "email": 4, "artykul": 4, "recenzja": 4, "raport": 4, "mail_praca": 4, "podsumowanie": 3}
MIN_LACZNIKOW = {"mail_praca": 3, "podsumowanie": 3}  # pozostałe typy: 4, jak oczekuje egzaminator na B2

LACZNIKI = (
    "however", "although", "even though", "whereas", "while", "on the other hand", "nevertheless", "despite",
    "in spite of", "on the contrary", "in contrast", "by contrast", "having said that", "instead", "moreover", "furthermore", "in addition", "what is more",
    "as well as", "besides", "firstly", "secondly", "thirdly", "first of all", "to begin with", "finally", "lastly",
    "therefore", "as a result", "consequently", "because of", "due to", "this is why", "so that", "in order to",
    "for example", "for instance", "such as", "in particular", "in fact", "unless", "as long as", "otherwise",
    "in conclusion", "to sum up", "all things considered", "overall", "to conclude", "in other words", "apart from",
    "as soon as", "meanwhile", "once",
)
POTOCZNE = ("gonna", "wanna", "gotta", "kinda", "hey", "stuff", "guys", "cool", "awesome", "ok", "okay", "yeah",
            "lots of", "a lot of", "thanks a lot", "kids", "really really")
ZAIMKI_S = ("it", "that", "there", "he", "she", "what", "let", "here", "who", "where")

POWITANIA = ("dear", "hi", "hello", "good morning", "good afternoon")
POZEGNANIA = ("yours faithfully", "yours sincerely", "kind regards", "best regards", "regards", "best wishes",
              "all the best", "love", "take care", "see you", "speak soon", "cheers", "best", "many thanks", "thanks")
FORMALNE_POZEGNANIA = ("yours faithfully", "yours sincerely", "kind regards", "best regards", "regards")
ZAKONCZENIA = ("in conclusion", "to sum up", "all things considered", "overall", "to conclude", "on balance")
OPINIA = ("i believe", "in my opinion", "i think", "in my view", "personally", "it seems to me", "i am convinced",
          "i strongly feel", "i would argue")
REKOMENDACJA = ("recommend", "recommended", "recommendation", "worth", "must-see", "don't miss", "do not miss", "give it a try")
CEL_RAPORTU = ("aim of this report", "purpose of this report", "this report")
KOLEJNY_KROK = ("recommend", "recommendation", "recommendations", "suggest", "suggestion", "propose", "next step", "we should", "i would like to")
PROSBA = ("could you", "would you", "please", "let me know", "i would appreciate", "i would be grateful", "can we",
          "could we", "do you think")


@dataclass(frozen=True)
class Punkt:
    nazwa: str
    ok: bool
    porada: str  # po polsku: co jest nie tak albo co jest dobrze


@lru_cache(maxsize=None)
def _zadania(sciezka: Path, zmiana: float) -> list[dict]:
    return json.loads(sciezka.read_text(encoding="utf-8"))


def wczytaj_zadania(sciezka: Path = PLIK) -> list[dict]:
    return copy.deepcopy(_zadania(sciezka, sciezka.stat().st_mtime))


def wczytaj_zwroty() -> pd.DataFrame:
    return wczytaj("zwroty")


def zwroty_dla(zwroty: pd.DataFrame, typ: str) -> pd.DataFrame:
    """Zwroty przydatne w danym rodzaju tekstu (kolumna typy: lista po |, albo 'wszystkie')."""
    pasuje = zwroty["typy"].map(lambda t: t == "wszystkie" or typ in t.split("|"))
    return zwroty[pasuje]


# --- liczenie ---

def liczba_slow(tekst: str) -> int:
    """Słowo = ciąg z literą albo cyfrą; skrót (I'm) i słowo z łącznikiem (thank-you) liczą się jako jedno."""
    return sum(1 for s in tekst.split() if re.search(r"\w", s))


def stan_limitu(n: int, minimum: int, maksimum: int) -> str:
    return "malo" if n < minimum else "duzo" if n > maksimum else "ok"


def akapity(tekst: str) -> int:
    """Liczba bloków tekstu oddzielonych pustą linią."""
    return sum(1 for blok in re.split(r"\n\s*\n", tekst) if blok.strip())


def _wzorzec(fraza: str) -> str:
    return r"(?<![\w'-])" + re.escape(fraza).replace(r"\ ", r"\s+") + r"(?![\w-])"


def _zawiera(tekst: str, frazy) -> list[str]:
    return [f for f in frazy if re.search(_wzorzec(f), tekst, re.IGNORECASE)]


def laczniki(tekst: str) -> list[str]:
    """Różne łączniki z tekstu, w kolejności pierwszego użycia."""
    trafienia = []
    for f in LACZNIKI:
        m = re.search(_wzorzec(f), tekst, re.IGNORECASE)
        if m:
            trafienia.append((m.start(), f))
    return [f for _, f in sorted(trafienia)]


def skroty(tekst: str) -> list[str]:
    """Skróty typu don't, I'm, we'll. Dopełniacz (company's) się nie liczy: 's tylko po zaimkach."""
    wynik = []
    for m in re.finditer(r"\b([A-Za-z]+)['’](t|m|re|ve|ll|d|s)\b", tekst):
        if m.group(2).lower() == "s" and m.group(1).lower() not in ZAIMKI_S:
            continue
        wynik.append(m.group(0))
    return wynik


def _linie(tekst: str) -> list[str]:
    return [l.strip() for l in tekst.splitlines() if l.strip()]


def _zaczyna(linia: str, frazy) -> bool:
    linia = linia.lower()
    return any(re.match(_wzorzec(f), linia) for f in frazy)


# --- lista kontrolna ---

def lista_kontrolna(tekst: str, zadanie: dict) -> list[Punkt]:
    typ, rejestr = zadanie["typ"], zadanie["rejestr"]
    n, mn, mx = liczba_slow(tekst), zadanie["min_slow"], zadanie["max_slow"]
    stan = stan_limitu(n, mn, mx)
    lista = [Punkt("Długość", stan == "ok",
                   f"{n} słów, limit {mn}–{mx}." + {"malo": " Rozwiń któryś punkt polecenia.",
                                                    "duzo": " Skróć: egzaminator może przestać czytać po limicie.",
                                                    "ok": ""}[stan])]

    a, min_a = akapity(tekst), MIN_AKAPITOW[typ]
    lista.append(Punkt("Akapity", a >= min_a,
                       f"{a} z co najmniej {min_a}. Każda myśl w osobnym akapicie, oddzielonym pustą linią."))

    uzyte, min_l = laczniki(tekst), MIN_LACZNIKOW.get(typ, 4)
    lista.append(Punkt("Łączniki", len(uzyte) >= min_l,
                       (f"Użyte ({len(uzyte)}): {', '.join(uzyte)}. " if uzyte else "Brak łączników. ")
                       + f"Potrzeba co najmniej {min_l} różnych (however, in addition, therefore, for example...)."))

    potoczne = _zawiera(tekst, POTOCZNE)
    if rejestr == "formalny":
        bledy = skroty(tekst) + potoczne
        lista.append(Punkt("Rejestr", not bledy,
                           "Tekst formalny: bez skrótów i słów potocznych." if not bledy else
                           f"Tekst formalny, a są skróty lub słowa potoczne: {', '.join(bledy)}. "
                           "Pisz pełne formy (I am, do not) i neutralne słowa (many zamiast lots of)."))
    elif rejestr == "neutralny":
        lista.append(Punkt("Rejestr", not potoczne,
                           "Ton uprzejmy i rzeczowy." if not potoczne else
                           f"Za potocznie: {', '.join(potoczne)}. Skróty (I'm) są w porządku, slang nie."))
    else:
        lista.append(Punkt("Rejestr", True, "Tekst nieformalny: skróty (I'm, don't) i luźny ton są tu naturalne."))

    linie = _linie(tekst)
    if typ in ("email", "mail_praca"):
        pozegnania = FORMALNE_POZEGNANIA if rejestr == "formalny" else POZEGNANIA
        powitanie = bool(linie) and _zaczyna(linie[0], ("dear",) if rejestr == "formalny" else POWITANIA)
        pozegnanie = any(_zaczyna(l, pozegnania) for l in linie[-3:])  # pożegnanie, imię, czasem stanowisko
        wzor = "Dear ... / Yours sincerely, Kind regards" if rejestr == "formalny" else "Hi ... / Best wishes, Best"
        lista.append(Punkt("Powitanie i pożegnanie", powitanie and pozegnanie,
                           f"Na początku powitanie, na końcu pożegnanie i podpis ({wzor})."))
    if typ == "mail_praca":
        lista.append(Punkt("Prośba lub kolejny krok", bool(_zawiera(tekst, PROSBA + KOLEJNY_KROK)),
                           "Napisz wprost, czego oczekujesz (Could you..., Please let me know..., The next step is...)."))
    if typ == "esej":
        lista.append(Punkt("Zakończenie", bool(_zawiera(tekst, ZAKONCZENIA)),
                           "Ostatni akapit zacznij od In conclusion / To sum up / All things considered."))
        lista.append(Punkt("Własna opinia", bool(_zawiera(tekst, OPINIA)),
                           "W eseju trzeba jasno podać swoje zdanie (In my opinion, I believe...)."))
    if typ == "artykul":
        tytul = bool(linie) and liczba_slow(linie[0]) <= 8 and not linie[0].endswith(".")
        lista.append(Punkt("Tytuł", tytul, "Artykuł zaczyna się krótkim, ciekawym tytułem w osobnej linii."))
        lista.append(Punkt("Pytanie do czytelnika", "?" in tekst,
                           "Zwróć się do czytelnika pytaniem (Have you ever...?), żeby go zaciekawić."))
    if typ == "recenzja":
        lista.append(Punkt("Rekomendacja", bool(_zawiera(tekst, REKOMENDACJA)),
                           "Na końcu poleć albo odradź (I would definitely recommend it to..., It is worth seeing)."))
    if typ == "raport":
        naglowki = [l for l in linie if liczba_slow(l) <= 6 and not re.search(r"[.!?,:;]$", l)]
        lista.append(Punkt("Nagłówki", len(naglowki) >= 2,
                           "Raport dziel na części z nagłówkami (Introduction, Findings, Recommendations)."))
        lista.append(Punkt("Cel raportu", bool(_zawiera(tekst, CEL_RAPORTU)),
                           "Pierwsze zdanie: The aim of this report is to..."))
    if typ == "podsumowanie":
        lista.append(Punkt("Liczby", bool(re.search(r"\d", tekst)),
                           "Podaj konkretne liczby (wzrost o 12 %, 3 400 zamówień): podsumowanie analizy bez liczb nie przekonuje."))
        lista.append(Punkt("Rekomendacja lub kolejny krok", bool(_zawiera(tekst, KOLEJNY_KROK)),
                           "Zakończ tym, co proponujesz zrobić (I recommend..., The next step is...)."))
    return lista


XP_ZA_PRACE = 10
XP_ZA_PUNKT = 3


def xp_za_prace(lista: list[Punkt]) -> int:
    return XP_ZA_PRACE + XP_ZA_PUNKT * sum(k.ok for k in lista)


def podswietl_laczniki(tekst: str, dodatkowe: tuple[str, ...] = ()) -> str:
    """HTML: akapity jako <p>, łączniki (i dodatkowe frazy) zaznaczone markerem (<mark>), reszta tekstu escapowana."""
    frazy = sorted(set(LACZNIKI) | set(dodatkowe), key=len, reverse=True)
    wzorzec = re.compile("|".join(_wzorzec(f) for f in frazy), re.IGNORECASE)

    def akapit(blok: str) -> str:
        wynik, poz = [], 0
        for m in wzorzec.finditer(blok):
            wynik += [html.escape(blok[poz:m.start()]), f"<mark>{html.escape(m.group(0))}</mark>"]
            poz = m.end()
        wynik.append(html.escape(blok[poz:]))
        return "<p>" + "".join(wynik).replace("\n", "<br>") + "</p>"

    return "".join(akapit(b.strip()) for b in re.split(r"\n\s*\n", tekst) if b.strip())


# Licznik słów na żywo w przeglądarce: Streamlit wysyła tekst z pola dopiero po wyjściu z pola,
# więc liczymy w JS (to samo liczenie co liczba_slow) i aktualizujemy element .licznik z data-min / data-max.
SKRYPT_LICZNIKA = """<script>
if (!window.licznikSlow) {
  window.licznikSlow = true;
  const policz = (pole) => {
    const el = document.querySelector(".licznik");
    if (!el) return;
    const n = pole.value.split(/\\s+/).filter((s) => /[\\p{L}\\p{N}_]/u.test(s)).length;
    const min = Number(el.dataset.min), max = Number(el.dataset.max);
    el.querySelector("b").textContent = n;
    el.dataset.stan = n < min ? "malo" : n > max ? "duzo" : "ok";
  };
  document.addEventListener("input", (e) => {
    if (e.target.matches && e.target.matches('textarea[aria-label="Twój tekst"]')) policz(e.target);
  });
}
</script>"""
