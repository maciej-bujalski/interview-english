# Interview English

Aplikacja do nauki angielskiego pod rozmowy rekrutacyjne na stanowiska analityka danych, inżyniera danych i data scientista.
Słownictwo z SQL, Pythona, ETL, Power BI, pytań HR i small talku, powtarzane metodą SM-2 (spaced repetition).

![Fiszki](docs/fiszki.jpg)

## Uruchomienie

```bash
uv sync
uv run streamlit run app.py
uv run pytest
```

## Jak działa

- `dane/slowka.csv`: słówka (słowo, tłumaczenie, przykład, kategoria)
- `src/interview_english/fiszki.py`: algorytm SM-2. Ocena 0-5 po każdej odpowiedzi zmienia współczynnik łatwości
  i odstęp do następnej powtórki (1 dzień, 6 dni, potem odstęp × łatwość). Ocena poniżej 3 zaczyna kartę od nowa.
- `src/interview_english/postepy.py`: stan kart zapisany lokalnie w `dane/postepy.json`
- `app.py`: fiszki w Streamlit, ciemny i jasny motyw, filtr kategorii

## Plan

1. Słówka i fiszki SM-2 (gotowe)
2. Quiz PL → EN i uzupełnianie luk
3. Historia odpowiedzi w DuckDB i eksport do Power BI
4. Próbna rozmowa rekrutacyjna
5. Nagrania głosowe
