"""Menu aplikacji: nazwy sekcji i ich krótkie adresy (?sekcja=kurs), żeby wybór przetrwał odświeżenie strony.

Renderowana jest tylko wybrana sekcja. Wcześniej st.tabs budował wszystkie 11 zakładek przy każdym kliknięciu.
"""

SEKCJE = {
    "Dziś": "dzis",
    "Podręcznik": "podrecznik",
    "Kurs": "kurs",
    "Słówka": "slowka",
    "Zdania": "zdania",
    "Gramatyka": "gramatyka",
    "Słowotwórstwo": "slowotworstwo",
    "Phrasal verbs": "phrasal",
    "Czytanie": "czytanie",
    "Pisanie": "pisanie",
    "Mówienie": "mowienie",
    "Pisownia": "pisownia",
    "Słuchanie i wymowa": "sluchanie",
    "Quiz": "quiz",
    "Rozmowa": "rozmowa",
    "Egzamin": "egzamin",
    "B2 First": "b2first",
    "Test poziomujący": "poziom",
    "Postępy": "postepy",
}
DOMYSLNA = "Dziś"

# Menu w dwóch rzędach: najpierw grupa (5 przycisków mieści się w jednym rzędzie na telefonie), potem jej sekcje.
# Wcześniej 18 przycisków naraz zajmowało pół ekranu telefonu.
GRUPY = {
    "Dziś": ["Dziś", "Postępy"],
    "Nauka": ["Podręcznik", "Kurs", "Słówka", "Zdania", "Gramatyka"],
    "Słowa": ["Słowotwórstwo", "Phrasal verbs", "Pisownia"],
    "Umiejętności": ["Czytanie", "Pisanie", "Mówienie", "Słuchanie i wymowa", "Rozmowa"],
    "Testy": ["B2 First", "Test poziomujący", "Egzamin", "Quiz"],
}
_GRUPA = {s: g for g, sekcje in GRUPY.items() for s in sekcje}
_NAZWY = {adres: nazwa for nazwa, adres in SEKCJE.items()}


def do_adresu(nazwa: str) -> str:
    return SEKCJE[nazwa]


def z_adresu(adres: str | None) -> str:
    """Nazwa sekcji z parametru w adresie; nieznany lub pusty parametr daje sekcję domyślną."""
    return _NAZWY.get(adres or "", DOMYSLNA)


def grupa_sekcji(nazwa: str) -> str:
    """Grupa menu, do której należy sekcja; nieznana nazwa daje grupę sekcji domyślnej."""
    return _GRUPA.get(nazwa, _GRUPA[DOMYSLNA])
