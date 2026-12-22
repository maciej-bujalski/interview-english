"""Plan przygotowań do umówionej rozmowy: na każdy dzień jeden temat, dzień przed próba, w dniu rozmowy rozgrzewka."""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Krok:
    tytul: str
    sekcja: str  # sekcja aplikacji, w której się to ćwiczy
    opis: str


# od najważniejszych: przy krótkim terminie zdążysz tylko z pierwszymi
TEMATY = [
    Krok("Opowiedz o sobie", "Rozmowa", "Przygotuj „Tell me about yourself”: kim jesteś, co robisz, czego szukasz. Zapisz swoją wersję i powiedz ją 3 razy na głos."),
    Krok("Projekt, z którego jesteś dumny", "Mówienie", "Zakładka „O pracy”: jedna historia metodą STAR, z liczbą w wyniku."),
    Krok("Pytania techniczne", "Rozmowa", "Odpowiedz na pytania o SQL, dane i raporty pełnymi zdaniami, potem porównaj ze wzorem."),
    Krok("Słownictwo techniczne", "Kurs", "Ścieżka techniczna: SQL, BI, statystyka, logistyka i e-commerce."),
    Krok("Trudna sytuacja w pracy", "Mówienie", "Zakładka „O pracy”: błąd, konflikt albo napięty termin. Skup się na tym, co zrobiłeś."),
    Krok("Podsumowanie analizy", "Pisanie", "Napisz krótkie podsumowanie wyników z rekomendacją. To samo powiesz potem na rozmowie."),
    Krok("Zrozumieć rekrutera", "Słuchanie i wymowa", "Dyktando i czytanie na głos: 10 zdań w normalnym tempie."),
]
PROBA = Krok("Próbna rozmowa od początku do końca", "Rozmowa", "Przejdź całą rozmowę bez podpowiedzi, na głos. Na koniec przygotuj 2 pytania do firmy.")
ROZGRZEWKA = Krok("Rozgrzewka przed rozmową", "Rozmowa", "10 minut: powiedz na głos swoje przygotowane odpowiedzi. Nic nowego dziś nie zaczynaj.")


def krok_do_rozmowy(dzis: date, poczatek: date, rozmowa: date) -> Krok | None:
    """Co zrobić dziś, gdy przygotowania zaczęły się w dniu `poczatek`. Po rozmowie None."""
    zostalo = (rozmowa - dzis).days
    if zostalo < 0:
        return None
    if zostalo == 0:
        return ROZGRZEWKA
    if zostalo == 1:
        return PROBA
    return TEMATY[max(0, (dzis - poczatek).days) % len(TEMATY)]
