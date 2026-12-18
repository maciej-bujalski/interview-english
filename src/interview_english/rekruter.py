"""Rozmowa z AI w roli rekrutera: model zadaje pytania po kolei, reaguje na odpowiedzi, na końcu ocenia po polsku."""

from interview_english.korekta import MODEL

START = "(The candidate has joined the call. Start the interview.)"
PROSBA_O_OCENE = (
    "(The candidate ended the interview.) Stop interviewing. Give feedback in Polish: 3 strengths, 3 things to improve "
    "(language and content), the 5 most important language mistakes with corrections, an estimated CEFR level, "
    "and a short verdict whether they would pass to the next round."
)


def instrukcja(rola: str, firma: str, poziom: str) -> str:
    return (
        f"You are a friendly but professional recruiter at {firma}, interviewing a Polish candidate for a {rola} role. "
        f"The candidate's English is about {poziom}; speak clearly and naturally, slightly simpler than native speed. "
        "Run a realistic 15-minute interview: short small talk, 'tell me about yourself', experience and STAR questions, "
        "2-3 technical questions for this role, and finally ask if they have questions. "
        "Ask exactly ONE question per message, max 3 sentences. React briefly to what they said and ask follow-up "
        "questions like a real recruiter. Do not correct their English during the interview."
    )


def odpowiedz(historia: list[dict], rola: str, firma: str, poziom: str, klient) -> str:
    """Następna wypowiedź rekrutera. historia: wiadomości {role, content} od początku rozmowy."""
    wiadomosci = [{"role": "user", "content": START}] + historia
    wynik = klient.beta.messages.create(
        model=MODEL,
        max_tokens=4000,
        system=instrukcja(rola, firma, poziom),
        messages=wiadomosci,
        output_config={"effort": "low"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    if wynik.stop_reason == "refusal":
        return "(Rekruter nie może odpowiedzieć na tę wiadomość. Spróbuj inaczej.)"
    return "\n".join(b.text for b in wynik.content if b.type == "text" and b.text)
