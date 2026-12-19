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
    "Słuchanie i mówienie": "sluchanie",
    "Quiz": "quiz",
    "Rozmowa": "rozmowa",
    "Egzamin": "egzamin",
    "B2 First": "b2first",
    "Postępy": "postepy",
}
DOMYSLNA = "Dziś"
_NAZWY = {adres: nazwa for nazwa, adres in SEKCJE.items()}


def do_adresu(nazwa: str) -> str:
    return SEKCJE[nazwa]


def z_adresu(adres: str | None) -> str:
    """Nazwa sekcji z parametru w adresie; nieznany lub pusty parametr daje sekcję domyślną."""
    return _NAZWY.get(adres or "", DOMYSLNA)
