"""Interview English: fiszki ze słownictwem na rozmowę rekrutacyjną (analityk / inżynier danych)."""

from datetime import date

import os
import random

import streamlit as st

from interview_english.fiszki import Karta, do_powtorki, ocen, wczytaj_slowka
from interview_english.baza import polacz, wczytaj_karty, zapisz_karte, zapisz_odpowiedz
from interview_english.quiz import losuj_pytania, sprawdz

st.set_page_config(page_title="Interview English", layout="centered")

MOTYWY = {
    "ciemny": {"tlo": "#0f1a24", "panel": "#162433", "linia": "#24384b",
               "tekst": "#e6edf2", "przygaszony": "#8ca0b3", "akcent": "#3987e5"},
    "jasny": {"tlo": "#f2f5f7", "panel": "#ffffff", "linia": "#d5dee5",
              "tekst": "#14212b", "przygaszony": "#5b6b78", "akcent": "#2a78d6"},
}
OCENY = [("Nie pamiętam", 1), ("Trudne", 3), ("Dobrze", 4), ("Łatwe", 5)]

# --- nagłówek i motyw (wybór trzymany w adresie: ?motyw=jasny) ---
if "ciemny" not in st.session_state:
    st.session_state.ciemny = st.query_params.get("motyw", "ciemny") != "jasny"
lewa, prawa = st.columns([3, 1], vertical_alignment="center")
lewa.markdown('<p class="marka">Interview English</p>', unsafe_allow_html=True)
ciemny = prawa.toggle("Tryb ciemny", key="ciemny")
st.query_params["motyw"] = "ciemny" if ciemny else "jasny"
m = MOTYWY["ciemny" if ciemny else "jasny"]

st.markdown(f"""<style>
  .stApp {{ background: {m["tlo"]}; }}
  .stApp p, .stApp label, .stApp span {{ color: {m["tekst"]}; }}
  [data-testid="stHeader"] {{ display: none; }}
  .block-container {{ padding-top: 2rem; max-width: 720px; }}
  .marka {{ font-weight: 600; font-size: 1.1rem; margin: 0; }}
  .kafle {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 1px; background: {m["linia"]};
            border: 1px solid {m["linia"]}; border-radius: 6px; overflow: hidden; margin: 1rem 0 1.6rem; }}
  .kafle div {{ background: {m["tlo"]}; padding: .7rem 1rem; font-size: .85rem; color: {m["przygaszony"]}; }}
  .kafle b {{ display: block; font-size: 1.6rem; color: {m["tekst"]}; font-variant-numeric: tabular-nums; }}
  .karta {{ background: {m["panel"]}; border: 1px solid {m["linia"]}; border-radius: 8px;
            padding: 1.6rem 1.8rem; margin-bottom: 1rem; }}
  .karta .kat {{ font-size: .78rem; letter-spacing: .06em; text-transform: uppercase; color: {m["przygaszony"]}; }}
  .karta .pl {{ font-size: 1.7rem; font-weight: 600; color: {m["tekst"]}; margin: .3rem 0 0; }}
  .karta .en {{ font-size: 1.5rem; font-weight: 600; color: {m["akcent"]}; margin: 1rem 0 .2rem; }}
  .karta .ex {{ color: {m["przygaszony"]}; font-style: italic; margin: 0; }}
  .stButton button, [data-testid="stFormSubmitButton"] button {{ background: {m["panel"]}; color: {m["tekst"]}; border-color: {m["linia"]}; width: 100%; }}
  .stButton button:hover {{ border-color: {m["akcent"]}; color: {m["akcent"]}; }}
  [data-testid="stButtonGroup"] button {{ background: {m["panel"]}; color: {m["tekst"]}; border-color: {m["linia"]}; }}
  [data-testid="stButtonGroup"] button[kind$="Active"] {{ border-color: {m["akcent"]}; color: {m["akcent"]}; }}
  .wynik-ok {{ color: #2e9e6a; font-weight: 600; }}
  .wynik-zle {{ color: #c98500; font-weight: 600; }}
  .stTextInput input {{ font-size: 1.1rem; background: {m["panel"]}; color: {m["tekst"]}; }}
  .stTabs [data-baseweb="tab"] p {{ font-size: 1rem; }}
  /* telefon: mniejsze kafle i karta, przyciski ocen 2 x 2 */
  @media (max-width: 640px) {{
    .block-container {{ padding: 1rem 1rem 3rem; }}
    .kafle div {{ padding: .5rem .6rem; font-size: .75rem; }}
    .kafle b {{ font-size: 1.25rem; }}
    .karta {{ padding: 1.1rem 1.2rem; }}
    .karta .pl {{ font-size: 1.4rem; }}
    .karta .en {{ font-size: 1.25rem; }}
    [data-testid="stHorizontalBlock"]:has(.stButton) {{ flex-wrap: wrap; gap: .5rem; }}
    [data-testid="stHorizontalBlock"]:has(.stButton) > div {{ flex: 1 1 calc(50% - .5rem) !important; min-width: calc(50% - .5rem) !important; }}
    .stButton button, [data-testid="stFormSubmitButton"] button {{ min-height: 3rem; }}
  }}
</style>""", unsafe_allow_html=True)

# --- dane ---
@st.cache_resource
def baza():
    # Na Streamlit Cloud token MotherDuck jest w Secrets; lokalnie bez tokenu używany jest plik dane/nauka.duckdb
    try:
        if "MOTHERDUCK_TOKEN" in st.secrets:
            os.environ["MOTHERDUCK_TOKEN"] = st.secrets["MOTHERDUCK_TOKEN"]
    except FileNotFoundError:
        pass
    return polacz()


con = baza()
slowka = wczytaj_slowka()
dzis = date.today()
if "karty" not in st.session_state:
    zapisane = wczytaj_karty(con)
    st.session_state.karty = {s: zapisane.get(s, Karta(s)) for s in slowka["slowo"]}
    st.session_state.odkryta = False
karty: dict[str, Karta] = st.session_state.karty

kategorie = st.pills("Kategoria", sorted(slowka["kategoria"].unique()), selection_mode="multi")
wybrane = slowka[slowka["kategoria"].isin(kategorie)] if kategorie else slowka
zakladka_fiszki, zakladka_quiz = st.tabs(["Fiszki", "Quiz"])


def fiszki() -> None:
    kolejka = do_powtorki([karty[s] for s in wybrane["slowo"]], dzis)

    nowe = sum(k.termin is None for k in kolejka)
    opanowane = sum(karty[s].interwal >= 21 for s in wybrane["slowo"])
    st.markdown(f'<div class="kafle"><div><b>{len(kolejka) - nowe}</b>do powtórki dziś</div>'
                f'<div><b>{nowe}</b>nowe</div><div><b>{opanowane} / {len(wybrane)}</b>opanowane (21+ dni)</div></div>',
                unsafe_allow_html=True)

    if not kolejka:
        st.markdown("Na dziś wszystko powtórzone. Wróć jutro albo wybierz inną kategorię.")
        return

    # najpierw zaległe powtórki, potem nowe słowa
    kolejka.sort(key=lambda k: (k.termin is None, k.termin or dzis))
    karta = kolejka[0]
    wiersz = slowka.set_index("slowo").loc[karta.slowo]

    odpowiedz = (f'<p class="en">{karta.slowo}</p><p class="ex">{wiersz["przyklad"]}</p>'
                 if st.session_state.odkryta else "")
    st.markdown(f'<div class="karta"><span class="kat">{wiersz["kategoria"]}</span>'
                f'<p class="pl">{wiersz["tlumaczenie"]}</p>{odpowiedz}</div>', unsafe_allow_html=True)

    if not st.session_state.odkryta:
        if st.button("Pokaż odpowiedź"):
            st.session_state.odkryta = True
            st.rerun()
    else:
        for kolumna, (opis, ocena) in zip(st.columns(len(OCENY)), OCENY):
            if kolumna.button(opis, width="stretch"):
                karty[karta.slowo] = ocen(karta, ocena, dzis)
                zapisz_karte(con, karty[karta.slowo])
                zapisz_odpowiedz(con, karta.slowo, "fiszki", ocena >= 3, ocena)
                st.session_state.odkryta = False
                st.rerun()


TRYBY = {"Po angielsku (PL → EN)": "pl_en", "Uzupełnij lukę": "luki"}


def quiz() -> None:
    q = st.session_state
    if "pytania" not in q:
        tryb = st.radio("Rodzaj", list(TRYBY), horizontal=True)
        ile = st.select_slider("Liczba pytań", [5, 10, 20], value=10)
        if st.button("Zacznij quiz"):
            q.tryb = TRYBY[tryb]
            q.pytania = losuj_pytania(wybrane, q.tryb, ile, random.Random())
            q.nr, q.dobre, q.ostatnia = 0, 0, None
            st.rerun()
        return

    if q.ostatnia:
        dobra, poprawna = q.ostatnia
        if dobra:
            st.markdown(f'<p class="wynik-ok">Dobrze: {poprawna}</p>', unsafe_allow_html=True)
        else:
            st.markdown(f'<p class="wynik-zle">Źle. Poprawnie: {poprawna}</p>', unsafe_allow_html=True)

    if q.nr >= len(q.pytania):
        st.markdown(f'<div class="karta"><span class="kat">Wynik</span>'
                    f'<p class="pl">{q.dobre} / {len(q.pytania)}</p></div>', unsafe_allow_html=True)
        if st.button("Nowy quiz"):
            del q.pytania
            st.rerun()
        return

    p = q.pytania[q.nr]
    podpowiedz = f'<p class="ex">{p.podpowiedz}</p>' if p.podpowiedz else ""
    st.markdown(f'<div class="karta"><span class="kat">Pytanie {q.nr + 1} z {len(q.pytania)}</span>'
                f'<p class="pl">{p.tresc}</p>{podpowiedz}</div>', unsafe_allow_html=True)
    with st.form(f"pytanie{q.nr}", clear_on_submit=True, border=False):
        odp = st.text_input("Twoja odpowiedź po angielsku", autocomplete="off")
        if st.form_submit_button("Sprawdź", width="stretch"):
            dobra = sprawdz(odp, p.odpowiedz)
            q.dobre += dobra
            zapisz_odpowiedz(con, p.odpowiedz, q.tryb, dobra)
            q.ostatnia = (dobra, f"{p.podpowiedz or p.tresc} → {p.odpowiedz}")
            q.nr += 1
            st.rerun()


with zakladka_fiszki:
    fiszki()
with zakladka_quiz:
    quiz()
