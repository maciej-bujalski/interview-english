"""Korekta odpowiedzi z próbnej rozmowy przez model Claude (Anthropic API).

Działa tylko, gdy jest klucz ANTHROPIC_API_KEY (lokalnie zmienna środowiskowa, na Streamlit Cloud: Secrets).
Model zwraca odpowiedź w ściśle określonym formacie (Pydantic), więc aplikacja nie musi parsować tekstu.
"""

from pydantic import BaseModel

MODEL = "claude-opus-5-5"

INSTRUKCJA = (
    "You are an English teacher helping a Polish data analyst (level A2/B1, goal B2) prepare for job interviews "
    "for data analyst, data engineer and data scientist roles. Correct the candidate's spoken answer. "
    "List only real mistakes (grammar, word choice, unnatural phrasing), at most 6, most important first. "
    "Write every 'wyjasnienie' and the 'wskazowka' in simple Polish. Keep the corrected and more natural versions "
    "close to the candidate's own content; do not invent facts about them. Estimate the CEFR level of the answer."
)


class Blad(BaseModel):
    oryginal: str  # fragment z błędem
    poprawka: str  # poprawiony fragment
    wyjasnienie: str  # krótko po polsku: dlaczego


class Korekta(BaseModel):
    poprawiona: str  # odpowiedź z poprawionymi błędami, ta sama treść
    bledy: list[Blad]
    naturalniej: str  # jak powiedziałby to swobodnie mówiący po angielsku
    poziom: str  # szacowany poziom CEFR odpowiedzi, np. B1
    wskazowka: str  # jedna rada po polsku, co poprawić w treści odpowiedzi


def wiadomosc(pytanie: str, odpowiedz: str) -> str:
    return f"Interview question: {pytanie}\n\nCandidate's answer:\n{odpowiedz}"


def popraw(pytanie: str, odpowiedz: str, klient) -> Korekta | None:
    """Zwraca korektę albo None (pusta odpowiedź lub odmowa modelu)."""
    if not odpowiedz.strip():
        return None
    wynik = klient.beta.messages.parse(
        model=MODEL,
        max_tokens=4000,
        system=INSTRUKCJA,
        messages=[{"role": "user", "content": wiadomosc(pytanie, odpowiedz)}],
        output_format=Korekta,
        output_config={"effort": "low"},  # prosta korekta: niski wysiłek = szybciej i taniej
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",  # gdy model odmówi, API spróbuje innego modelu w tym samym wywołaniu
    )
    if wynik.stop_reason == "refusal":
        return None
    return wynik.parsed_output
