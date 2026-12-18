"""Mówienie: rozpoznawanie mowy (darmowe Google Web Speech przez bibliotekę SpeechRecognition) i ocena.

Nagranie robi przeglądarka (streamlit-mic-recorder, format WAV), tekst rozpoznaje serwer. Bez klucza i bez opłat.
"""

import re

from interview_english.dyktando import Wynik, porownaj

LICZBY = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
          "seventeen eighteen nineteen twenty").split()
DZIESIATKI = {30: "thirty", 40: "forty", 50: "fifty", 60: "sixty", 70: "seventy", 80: "eighty", 90: "ninety",
              100: "a hundred"}


def slownie(tekst: str) -> str:
    """Rozpoznawanie mowy pisze '5', a wzór 'five': zamieniamy proste liczby na słowa przed porównaniem."""
    def zamien(m: re.Match) -> str:
        n = int(m.group())
        if n < len(LICZBY):
            return LICZBY[n]
        return DZIESIATKI.get(n, m.group())
    return re.sub(r"\b\d+\b", zamien, tekst)


def ocen_wymowe(rozpoznane: str, wzor: str) -> Wynik:
    """Słowa wzoru, których rozpoznawanie nie usłyszało, to zwykle te źle wymówione (albo pominięte)."""
    return porownaj(slownie(rozpoznane), slownie(wzor))


def sekundy(audio: dict) -> float:
    return len(audio["bytes"]) / (audio["sample_rate"] * audio["sample_width"])


def slowa_na_minute(tekst: str, czas: float) -> int:
    """Tempo mówienia. Swobodna rozmowa po angielsku to ok. 110-150 słów na minutę."""
    if czas <= 0:
        return 0
    return round(len(re.findall(r"[\w']+", tekst)) / czas * 60)


def rozpoznaj(audio: dict, jezyk: str = "en-GB") -> str | None:
    """Tekst z nagrania albo None (cisza, brak sieci, niezrozumiałe)."""
    import speech_recognition as sr

    try:
        dane = sr.AudioData(audio["bytes"], audio["sample_rate"], audio["sample_width"])
        return sr.Recognizer().recognize_google(dane, language=jezyk)
    except (sr.UnknownValueError, sr.RequestError):
        return None
