"""Zapis stanu fiszek do pliku JSON (w etapie 3 zastąpi go DuckDB)."""

import json
from dataclasses import asdict
from datetime import date
from pathlib import Path

from interview_english.fiszki import Karta

POSTEPY = Path(__file__).resolve().parents[2] / "dane" / "postepy.json"


def zapisz(karty: dict[str, Karta], sciezka: Path = POSTEPY) -> None:
    wiersze = [asdict(k) | {"termin": k.termin and k.termin.isoformat()} for k in karty.values()]
    sciezka.write_text(json.dumps(wiersze, ensure_ascii=False, indent=1), encoding="utf-8")


def wczytaj(sciezka: Path = POSTEPY) -> dict[str, Karta]:
    if not sciezka.exists():
        return {}
    wiersze = json.loads(sciezka.read_text(encoding="utf-8"))
    return {w["slowo"]: Karta(**w | {"termin": w["termin"] and date.fromisoformat(w["termin"])}) for w in wiersze}
