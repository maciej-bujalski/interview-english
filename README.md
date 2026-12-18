# Interview English

Aplikacja do nauki angielskiego pod rozmowy rekrutacyjne na stanowiska analityka danych, inżyniera danych i data scientista.
Trzy poziomy (A2, B1, B2), a w nich:
- **Słówka** (91): SQL, Python, ETL, BI, HR, praca, codzienne (phrasal verbs, łączniki), small talk,
- **Zdania** (40): całe zdania z rozmowy rekrutacyjnej i z życia codziennego, do powiedzenia na głos,
- **Gramatyka** (11 tematów, 73 ćwiczenia): czasy, tryby warunkowe, strona bierna, czasowniki modalne, przyimki, słowotwórstwo;
  przy każdym temacie krótka zasada po polsku,
- **Quiz**: PL → EN i luki w zdaniach,
- **Rozmowa**: próbna rozmowa rekrutacyjna (22 pytania w 6 etapach: powitanie, o sobie, doświadczenie, techniczne,
  behawioralne, zakończenie). Po odpowiedzi: liczba słów, użyte i brakujące zwroty, przykładowa odpowiedź,
  opcjonalnie korekta przez model Claude (błędy z wyjaśnieniem po polsku, wersja naturalniejsza, szacowany poziom),
- **Wymowa i nagrania**: przycisk „Posłuchaj” przy słówkach, zdaniach, pytaniach i wzorach (synteza mowy przeglądarki,
  bez kosztów) oraz nagrywanie własnej odpowiedzi do odsłuchania.

Słówka i zdania powtarzane są metodą SM-2 (spaced repetition).

![Fiszki](docs/fiszki.jpg)

<img src="docs/telefon_zdania.jpg" width="220"> <img src="docs/telefon_gramatyka.jpg" width="220"> <img src="docs/telefon_rozmowa.jpg" width="220">

## Uruchomienie

```bash
uv sync
uv run streamlit run app.py
uv run pytest
uv run python -m interview_english.eksport   # dane do Power BI
```

Aplikacja nasłuchuje w sieci lokalnej, więc na telefonie i tablecie w tym samym Wi-Fi
otwiera się pod adresem `http://<adres-komputera>:8501`.

## Jak działa

- `dane/`: `slowka.csv`, `zdania.csv`, `gramatyka.csv` (ćwiczenia z luką), `tematy.csv` (zasady), każdy z kolumną `poziom`
- `src/interview_english/rozmowa.py`: układanie rozmowy (po jednym pytaniu z każdego etapu) i ocena odpowiedzi
- `src/interview_english/korekta.py`: korekta odpowiedzi przez Anthropic API ze strukturą wyniku w Pydantic
  (włącza się, gdy ustawiony jest `ANTHROPIC_API_KEY`)
- `src/interview_english/wymowa.py`: przycisk odsłuchu (Web Speech API)
- `src/interview_english/materialy.py`: wczytanie materiałów, filtr poziomu (wybrany i niższe), losowanie ćwiczeń
- `src/interview_english/fiszki.py`: algorytm SM-2. Ocena 0-5 po każdej odpowiedzi zmienia współczynnik łatwości
  i odstęp do następnej powtórki (1 dzień, 6 dni, potem odstęp × łatwość). Ocena poniżej 3 zaczyna kartę od nowa.
- `src/interview_english/baza.py`: DuckDB z dwiema tabelami: `karty` (stan SM-2 każdego słowa) i `odpowiedzi`
  (każda odpowiedź z fiszek i quizu). Lokalnie plik `dane/nauka.duckdb`, w chmurze ta sama baza w MotherDuck
  (wystarczy zmienna `MOTHERDUCK_TOKEN`), więc telefon, tablet i komputer mają wspólne postępy.
- `src/interview_english/eksport.py`: zapytania SQL w DuckDB → `powerbi/dane/*.csv` (odpowiedzi, podsumowanie dzienne
  po kategoriach, status każdego słowa: nowe / w nauce / opanowane)
- `src/interview_english/quiz.py`: quiz PL → EN i luki w zdaniach; sprawdzanie wybacza wielkość liter, „to” na początku
  i jedną literówkę w słowach od 5 liter (odległość Levenshteina)
- `app.py`: zakładki Fiszki i Quiz, ciemny i jasny motyw, filtr kategorii, układ dopasowany do telefonu i tabletu

## Plan

1. Słówka i fiszki SM-2 (gotowe)
2. Quiz PL → EN i uzupełnianie luk (gotowe)
3. Historia odpowiedzi w DuckDB / MotherDuck i eksport do Power BI (gotowe, raport w przygotowaniu)
4. Poziomy A2–B2, zdania, gramatyka i słowotwórstwo (gotowe)
5. Próbna rozmowa rekrutacyjna (gotowe)
6. Wymowa, nagrania i korekta AI (gotowe)
