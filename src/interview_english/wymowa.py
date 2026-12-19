"""Odsłuch wymowy: przycisk, który czyta tekst po angielsku syntezatorem mowy przeglądarki.

Bez zewnętrznego API i kosztów: Web Speech API jest w Chrome, Safari i Edge, także na telefonie.
"""

import html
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


# Jeden skrypt na stronę: łapie kliknięcia w każdy przycisk .sluchaj (także dodane później) i czyta jego data-tekst.
# Streamlit usuwa atrybuty onclick, ale <script> w st.html(unsafe_allow_javascript=True) się wykonuje.
SKRYPT_ODSLUCHU = """<script>
if (!window.odsluchGotowy) {
  window.odsluchGotowy = true;
  document.addEventListener("click", (e) => {
    const b = e.target.closest("button.sluchaj");
    if (!b) return;
    const m = new SpeechSynthesisUtterance(b.dataset.tekst);
    m.lang = "en-GB"; m.rate = parseFloat(b.dataset.tempo) || 0.9;
    speechSynthesis.cancel(); speechSynthesis.speak(m);
  });
}
</script>"""


def przycisk_bez_ramki(tekst: str, tempo: float = 0.9, etykieta: str = "Posłuchaj") -> str:
    """Ten sam odsłuch, ale jako zwykły przycisk na stronie (st.html), bez osobnego iframe.

    Każdy iframe to osobna mini-strona do załadowania; na tablecie kilka naraz wyraźnie spowalniało aplikację.
    Tekst jest w atrybucie data-tekst (zakodowany jak atrybut HTML), a czyta go SKRYPT_ODSLUCHU."""
    return (f'<button class="sluchaj" type="button" data-tempo="{tempo}" '
            f'data-tekst="{html.escape(tekst, quote=True)}">{html.escape(etykieta)}</button>')
