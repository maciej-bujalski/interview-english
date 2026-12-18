# Interview English

Aplikacja do nauki angielskiego pod rozmowy rekrutacyjne na stanowiska analityka danych, inżyniera danych i data scientista.
Słownictwo z SQL, Pythona, ETL, Power BI, pytań HR i small talku, powtarzane metodą SM-2 (spaced repetition).

![Fiszki](docs/fiszki.jpg)

<img src="docs/telefon_fiszki.jpg" width="220"> <img src="docs/telefon_quiz.jpg" width="220">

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

- `dane/slowka.csv`: słówka (słowo, tłumaczenie, przykład, kategoria)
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
4. Próbna rozmowa rekrutacyjna
5. Nagrania głosowe
