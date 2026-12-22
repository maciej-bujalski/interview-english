"""Menu aplikacji: nazwy sekcji i ich krótkie adresy (?sekcja=kurs), żeby wybór przetrwał odświeżenie strony.

Renderowana jest tylko wybrana sekcja. Wcześniej st.tabs budował wszystkie 11 zakładek przy każdym kliknięciu.
"""

SEKCJE = {
    "Menu": "menu",
    "Dziś": "dzis",
    "Moje błędy": "bledy",
    "Podręcznik": "podrecznik",
    "Kurs": "kurs",
    "Słówka": "slowka",
    "Moje słówka": "notatnik",
    "Zdania": "zdania",
    "Trening": "trening",
    "Gramatyka": "gramatyka",
    "Słowotwórstwo": "slowotworstwo",
    "Phrasal verbs": "phrasal",
    "Czytanie": "czytanie",
    "Pisanie": "pisanie",
    "Dialogi": "dialogi",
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
    "Start": ["Dziś", "Moje błędy", "Postępy"],
    "Nauka": ["Podręcznik", "Kurs", "Trening", "Gramatyka", "Słowotwórstwo", "Phrasal verbs"],
    "Słowa": ["Słówka", "Moje słówka", "Zdania", "Pisownia", "Quiz"],
    "Mówię i piszę": ["Rozmowa", "Dialogi", "Mówienie", "Pisanie", "Czytanie", "Słuchanie i wymowa"],
    "Testy": ["Test poziomujący", "B2 First", "Egzamin"],
}

# Stałe menu: dział → (krótki napis, ikona). None = ekran ze wszystkimi działami.
NAWIGACJA = {
    "Start": ("Dziś", "home"),
    "Nauka": ("Nauka", "menu_book"),
    "Słowa": ("Słowa", "style"),
    "Mówię i piszę": ("Mówię", "mic"),
    "Testy": ("Testy", "checklist"),
    None: ("Wszystko", "apps"),
}

# Jedno zdanie „do czego to służy”, widoczne pod menu i na Mapie
OPISY = {
    "Dziś": "Start: następny krok, plan na dziś, lekcja dnia (15–45 zadań) i Twoja ścieżka.",
    "Menu": "Wszystkie działy aplikacji z opisem, co w nich jest.",
    "Moje błędy": "Wszystko, w czym się pomyliłeś w ostatnich tygodniach, z poprawną odpowiedzią i tłumaczeniem.",
    "Postępy": "Wykresy: ile się uczysz, poziom z testów, najsłabsze słówka i tematy.",
    "Podręcznik": "Lekcje po kolei jak w książce: teoria po polsku, ćwiczenia i test na koniec.",
    "Kurs": "Słownictwo w 22 rozdziałach (ogólne i techniczne) z testem po każdym rozdziale.",
    "Trening": "Zestawy po 8 zadań: jaki czas, znajdź błąd, ułóż zdanie, make czy do, liczby i wykresy, maile, fałszywi przyjaciele.",
    "Gramatyka": "Czasy i konstrukcje: krótka zasada i zdania z luką z jednego tematu.",
    "Słowotwórstwo": "Rodziny słów (decide → decision → decisive) i zadania jak w B2 First.",
    "Phrasal verbs": "Czasowniki z partykułą (get up, call off) w zdaniach, z tłumaczeniem.",
    "Słówka": "Fiszki z powtórkami: polskie słowo → angielskie; wracają wtedy, gdy zaczynasz zapominać.",
    "Moje słówka": "Notatnik: dopisz własne słówka, a trafią do fiszek i lekcji; obok lista słówek z dzisiaj.",
    "Zdania": "Gotowe zwroty do pracy i rozmowy kwalifikacyjnej na fiszkach.",
    "Pisownia": "Pisanie słów i zdań bez błędów: litera po literze, z zasadami.",
    "Quiz": "Szybkie sprawdzenie: słówka w obie strony, luki, czasowniki nieregularne.",
    "Rozmowa": "Próbna rozmowa kwalifikacyjna: 50 pytań, wzorowe odpowiedzi, Twoje odpowiedzi zapisane.",
    "Dialogi": "Scenki z życia i pracy: wybierz najlepszą odpowiedź i dowiedz się, dlaczego inne brzmią gorzej.",
    "Mówienie": "Swoboda mówienia: monologi na czas, pytania, historie z pracy (STAR), shadowing.",
    "Pisanie": "Maile, eseje, raporty i podsumowania analiz z listą kontrolną i bankiem zwrotów.",
    "Czytanie": "51 tekstów A2–C1 z pytaniami; słówka z tekstu możesz dodać do nauki.",
    "Słuchanie i wymowa": "Dyktando, rozumienie całych tekstów ze słuchu i czytanie na głos z oceną wymowy.",
    "Test poziomujący": "40 pytań A2–C1: Twój poziom CEFR; od wyniku zależy poziom materiałów.",
    "B2 First": "Przygotowanie do certyfikatu: części Use of English i próbny test na czas.",
    "Egzamin": "Sprawdzian całego poziomu (A2, B1 lub B2): czy możesz iść wyżej.",
}

# Umiejętność dnia: codziennie inna, rozmowa kwalifikacyjna najczęściej
_UMIEJETNOSC_DNIA = ["Rozmowa", "Mówienie", "Pisanie", "Rozmowa", "Czytanie", "Trening", "B2 First"]
_UMIEJETNOSC_CO_DRUGI_TYDZIEN = ["Rozmowa", "Dialogi", "Pisanie", "Rozmowa", "Słuchanie i wymowa", "Trening", "Mówienie"]


def plan_dnia(dzien, test_na_czas: bool) -> list[tuple[str, str]]:
    """Kolejne kroki na dziś: (sekcja, co zrobić). Bez aktualnego testu poziomującego zaczynamy od niego."""
    kroki = []
    if not test_na_czas:
        kroki.append(("Test poziomujący", "Zrób test, żeby materiały były na Twoim poziomie (15 minut, raz w miesiącu)."))
    kroki += [("Dziś", "Lekcja dnia: powtórki słówek, gramatyka, zdania na głos, słowotwórstwo, phrasal verbs."),
              ("Podręcznik", "Jedna lekcja z Podręcznika: nowy temat krok po kroku.")]
    tydzien = (dzien.toordinal() - 1) // 7  # pełne tygodnie od poniedziałku, bez skoku na przełomie roku
    u = (_UMIEJETNOSC_CO_DRUGI_TYDZIEN if tydzien % 2 else _UMIEJETNOSC_DNIA)[dzien.weekday()]
    kroki.append((u, f"Umiejętność dnia: {OPISY[u][0].lower()}{OPISY[u][1:]}"))
    return kroki
OPISY_GRUP = {
    "Start": "Codzienna lekcja, powtórka Twoich błędów i postępy.",
    "Nauka": "Nowy materiał krok po kroku: lekcje, rozdziały, gramatyka, słowotwórstwo, phrasal verbs.",
    "Słowa": "Utrwalanie słówek i zwrotów: fiszki, pisownia, szybki quiz.",
    "Mówię i piszę": "Swoboda po angielsku: rozmowa kwalifikacyjna, mówienie, pisanie, czytanie, słuchanie.",
    "Testy": "Sprawdź, gdzie jesteś: test poziomujący, B2 First i egzaminy z poziomu.",
}
_GRUPA = {s: g for g, sekcje in GRUPY.items() for s in sekcje}
_NAZWY = {adres: nazwa for nazwa, adres in SEKCJE.items()} | {"mapa": "Menu"}  # stary adres Mapy


def do_adresu(nazwa: str) -> str:
    return SEKCJE[nazwa]


def z_adresu(adres: str | None) -> str:
    """Nazwa sekcji z parametru w adresie; nieznany lub pusty parametr daje sekcję domyślną."""
    return _NAZWY.get(adres or "", DOMYSLNA)


def grupa_sekcji(nazwa: str) -> str | None:
    """Dział (grupa menu), do którego należy sekcja; menu główne i nieznana nazwa nie mają działu."""
    return _GRUPA.get(nazwa)
