"""Odsłuch wymowy: przycisk, który czyta tekst po angielsku syntezatorem mowy przeglądarki.

Bez zewnętrznego API i kosztów: Web Speech API jest w Chrome, Safari i Edge, także na telefonie.
"""

import json


def przycisk_html(tekst: str, kolor_tekstu: str, kolor_ramki: str, tempo: float = 0.9) -> str:
    # json.dumps robi z tekstu poprawny napis JS; zamiana "</" chroni przed zamknięciem <script> z treści
    napis = json.dumps(tekst).replace("</", "<\\/")
    return f"""
<button id="b" style="background:none;border:1px solid {kolor_ramki};color:{kolor_tekstu};border-radius:6px;
  padding:.35rem .9rem;font:500 14px sans-serif;cursor:pointer">Posłuchaj</button>
<script>
document.getElementById("b").onclick = () => {{
  const m = new SpeechSynthesisUtterance({napis});
  m.lang = "en-GB"; m.rate = {tempo};
  speechSynthesis.cancel(); speechSynthesis.speak(m);
}};
</script>"""
