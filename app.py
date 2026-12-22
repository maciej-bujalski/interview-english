"""Interview English: słówka, gramatyka i zdania do nauki angielskiego (rozmowy rekrutacyjne w danych i na co dzień)."""

from dataclasses import asdict, replace
from datetime import date, datetime, timedelta

import html
import json
import os
import threading
import random

import altair as alt

import streamlit as st
from streamlit_mic_recorder import mic_recorder

import sys

from interview_english.odswiez import przeladuj_zmienione

# po wdrożeniu nowej wersji serwer w chmurze trzyma stare moduły w pamięci: przeładuj te, których plik się zmienił
przeladuj_zmienione(dict(sys.modules), "interview_english.")

from interview_english.czas import ustaw_polski_czas

ustaw_polski_czas()  # przed pierwszym date.today()

from interview_english.fiszki import Karta, do_powtorki, ocen
from interview_english.materialy import POZIOMY, TEMATY, cwiczenia, do_poziomu, postep_rozdzialow, wczytaj
from interview_english import notatnik as nt
from interview_english.przygotowanie import krok_do_rozmowy
from interview_english.baza import umowiona_rozmowa, zapisz_rozmowe
from interview_english.baza import liczba_lekcji, suma_xp, xp_dnia, zapisz_xp
from interview_english import slowotworstwo as sl
from interview_english import trening as tr
from interview_english import dialogi as dl
from interview_english import phrasal as pv
from interview_english import podrecznik as pd_
from interview_english import b2first as b2
from interview_english import pisanie as pis
from interview_english import mowienie as mw
from interview_english import poziomujacy as tp
from interview_english.b2first import SKRYPT_ZEGARA
from interview_english.pamiec import Pamiec, Polaczenie
from interview_english.literowki import ocen_tekst, zaznacz
from interview_english.dzis import Zadanie, do_poznania, kolejka_poprawek, odznaki, poziom_gracza, uloz_lekcje, xp_za_lekcje, przyklad_z_tlumaczeniem, odmien
from interview_english.baza import prace, zapisz_prace, wypowiedzi, zapisz_wypowiedz
from interview_english.baza import testy_poziomujace, zapisz_test_poziomujacy
from interview_english.baza import kursor, moje_odpowiedzi, najlepsze, polacz, wyniki, zapisz_wynik, wczytaj_karty, zapisz_karte, zapisz_moja, zapisz_odpowiedz
from interview_english.korekta import popraw
from interview_english.wymowa import SKRYPT_ODSLUCHU, przycisk_bez_ramki
from interview_english.nawigacja import GRUPY, NAWIGACJA, OPISY, OPISY_GRUP, do_adresu, grupa_sekcji, plan_dnia, z_adresu
from interview_english import rekruter
from interview_english.rozmowa import ocen_odpowiedz, ulozona_rozmowa
from interview_english.statystyki import do_sprawdzenia, ostatni_sprawdzian, slowka_dnia
from interview_english.statystyki import oznacz as oznacz_stan, przebiegi, zapisz_przebieg, tydzien, zrobione_dzis
from interview_english.statystyki import dzienne, moje_bledy, nowe_dzisiaj, nowe_dzisiaj_z, stan_kluczy, podsumowanie, slabe, wyniki_gramatyki
from interview_english.czytanie import oceniaj, podswietl, teksty_dla_poziomu, wczytaj_teksty
from interview_english.dyktando import porownaj
from interview_english.korektor import oznacz, sprawdz_tekst
from interview_english.mowa import ocen_wymowe, rozpoznaj, sekundy, slowa_na_minute
from interview_english.pisownia import litery, poprawnie
from interview_english.egzamin import ZALICZENIE, uloz_egzamin
from interview_english.quiz import losuj_pytania, pytania_nieregularne, sprawdz

st.set_page_config(page_title="Interview English", layout="centered")

# Wieczorny granat (ciemny) i jasny zeszyt (jasny). Akcent tylko na głównym przycisku i tym, co właśnie wybrane;
# niebieski = główna seria na wykresach.
MOTYWY = {
    "ciemny": {"tlo": "#171a3b", "panel": "#242957", "linia": "#434a85", "tekst": "#f2f1fb",
               "przygaszony": "#b6bbe0", "akcent": "#ff9f7d", "na_akcencie": "#35140a",
               "seria": "#8fb4ff", "ok": "#86dfc0", "zle": "#ff8fb3"},
    "jasny": {"tlo": "#eaf0fa", "panel": "#ffffff", "linia": "#c5d1e8", "tekst": "#17233f",
              "przygaszony": "#53617f", "akcent": "#2549c7", "na_akcencie": "#ffffff",
              "seria": "#2549c7", "ok": "#146c45", "zle": "#b0342d"},
}
OCENY = [("Nie pamiętam", 1), ("Trudne", 3), ("Dobrze", 4), ("Łatwe", 5)]

# --- nagłówek i motyw (wybór trzymany w adresie: ?motyw=jasny) ---
if "ciemny" not in st.session_state:
    st.session_state.ciemny = st.query_params.get("motyw", "ciemny") != "jasny"
if "_poziom_nowy" in st.session_state:  # ustawiony po teście poziomującym (przed narysowaniem przełącznika)
    st.session_state.poziom = st.session_state.pop("_poziom_nowy")
if "poziom" not in st.session_state:
    st.session_state.poziom = st.query_params.get("poziom", "B1")
with st.container(key="naglowek", horizontal=True, vertical_alignment="center"):
    st.markdown('<p class="marka">Interview English</p>', unsafe_allow_html=True, width="stretch")
    # ustawienia używane raz na jakiś czas nie zajmują miejsca nad zadaniem
    with st.popover(f"Poziom {st.session_state.poziom or 'B1'}", icon=":material/tune:", key="ustawienia"):
        poziom = st.segmented_control("Poziom materiałów", POZIOMY, key="poziom") or "B1"
        ciemny = st.toggle("Tryb ciemny", key="ciemny")
st.query_params["motyw"] = "ciemny" if ciemny else "jasny"
st.query_params["poziom"] = poziom
for klucz, domyslna in (("limit_nowych", 10), ("cel_dzienny", 50)):
    if klucz not in st.session_state:
        st.session_state[klucz] = int(st.query_params.get(klucz, domyslna))
m = MOTYWY["ciemny" if ciemny else "jasny"]

st.markdown(f"""<style>
  .stApp {{ background: {m["tlo"]}; }}
  .stApp, .stApp p, .stApp label, .stApp span, .stApp li, .stApp td, .stApp th, .stApp input, .stApp textarea, .stApp button {{
    font-family: Figtree, system-ui, sans-serif; }}
  .stApp [data-testid="stIconMaterial"], .stApp .material-symbols-rounded {{ font-family: 'Material Symbols Rounded' !important; }}
  .stApp p, .stApp label, .stApp span, .stApp li {{ color: {m["tekst"]}; }}
  .stApp .karta p.pl, .stApp .karta .en, .stApp .karta .ex, .stApp .karta .zdanie, .stApp article.tekst p {{ font-family: Literata, Georgia, serif; }}
  .stApp h3, .stApp h4, .stApp h3 *, .stApp h4 *, article.tekst h3 {{ font-family: Literata, Georgia, serif !important; font-weight: 600; color: {m["tekst"]}; }}
  [data-testid="stHeader"] {{ display: none; }}
  .block-container {{ padding-top: 1.6rem; max-width: 720px; }}
  .stApp .marka {{ font-family: Literata, Georgia, serif; font-weight: 600; font-size: 1.35rem; margin: 0; letter-spacing: -.01em; }}
  .stApp .pasek {{ color: {m["przygaszony"]}; font-size: .9rem; margin: .1rem 0 .2rem; }}
  .stApp .pasek b {{ color: {m["tekst"]}; font-weight: 600; }}

  /* liczby postępu: bez ramek-kafelków, po prostu trzy wartości w rzędzie */
  .kafle {{ display: flex; gap: 2.2rem; margin: .8rem 0 1.4rem; flex-wrap: wrap; }}
  .kafle div {{ font-size: .85rem; color: {m["przygaszony"]}; }}
  .kafle b {{ display: block; font-family: Literata, Georgia, serif; font-size: 1.7rem; font-weight: 600;
              color: {m["tekst"]}; font-variant-numeric: tabular-nums; line-height: 1.15; }}

  .karta {{ background: {m["panel"]}; border-radius: 16px; padding: 1.5rem 1.6rem; margin: .4rem 0 1rem; }}
  .karta .kat {{ font-size: .85rem; color: {m["przygaszony"]}; }}
  .karta .pl {{ font-family: Literata, Georgia, serif; font-size: 1.75rem; font-weight: 600; color: {m["tekst"]};
                margin: .35rem 0 0; line-height: 1.25; }}
  .karta .en {{ display: inline; font-family: Literata, Georgia, serif; font-size: 1.5rem; font-weight: 600;
                color: {m["tekst"]}; border-bottom: 3px solid {m["akcent"]}; }}
  .karta p.en {{ display: table; margin: 1rem 0 .5rem; }}
  .karta .zasada {{ color: {m["tekst"]}; margin: .4rem 0 .6rem; line-height: 1.6; }}
  .karta .ex {{ color: {m["przygaszony"]}; font-style: italic; margin: .3rem 0 0; font-family: Literata, Georgia, serif; }}
  .karta .zdanie {{ font-family: Literata, Georgia, serif; font-size: 1.35rem; line-height: 1.5; color: {m["tekst"]}; margin: .6rem 0 .3rem; }}
  .karta .zdanie .zbedna {{ color: {m["zle"]}; text-decoration: line-through; }}
  .karta .zdanie .brak {{ color: {m["na_akcencie"]}; background: {m["akcent"]}; border-radius: 2px; padding: 0 1px; }}
  .karta .zdanie .zle {{ color: {m["zle"]}; text-decoration: underline wavy; }}
  .karta ul.bledy {{ padding-left: 1.1rem; margin: .5rem 0; color: {m["tekst"]}; }}
  .karta ul.bledy li {{ margin-bottom: .45rem; }}

  /* tekst do czytania: serif, wygodna długość wiersza, słowniczek zakreślony */
  article.tekst {{ font-family: Literata, Georgia, serif; font-size: 1.12rem; line-height: 1.75; max-width: 62ch; margin: .6rem 0 .6rem; }}
  article.tekst p {{ font-family: Literata, Georgia, serif; margin: 0 0 1em; }}
  article.tekst h3 {{ font-size: 1.6rem; margin: 0 0 .6rem; }}
  article.tekst mark {{ color: {m["na_akcencie"]}; background: {m["akcent"]}; padding: 0 .12em; border-radius: 2px; cursor: help; }}

  .zwrot {{ display: inline-block; border-bottom: 2px solid {m["linia"]}; padding: 0 .2rem; margin: .15rem .35rem .15rem 0;
            font-size: .95rem; color: {m["tekst"]}; }}
  .zwrot.ok {{ border-color: {m["ok"]}; color: {m["ok"]}; }}
  table.lista {{ border-collapse: collapse; width: 100%; font-size: .95rem; }}
  table.lista td, table.lista th {{ border: none; border-bottom: 1px solid {m["linia"]}; padding: .5rem .3rem; text-align: left;
                                   color: {m["tekst"]}; vertical-align: top; }}
  table.lista th {{ color: {m["przygaszony"]}; font-weight: 500; }}
  table.lista small {{ color: {m["przygaszony"]}; }}
  table.lista .prawo {{ text-align: right; font-variant-numeric: tabular-nums; }}
  .stApp .wynik-ok {{ color: {m["ok"]} !important; font-weight: 600; }}
  .stApp .wynik-zle {{ color: {m["zle"]} !important; font-weight: 600; }}
  .stApp .ty-zle {{ color: {m["zle"]}; text-decoration: line-through; font-weight: 600; }}
  .stApp .ty-dobrze {{ color: {m["ok"]}; font-weight: 700; }}
  .stApp tr.blad td {{ background: color-mix(in srgb, {m["zle"]} 12%, transparent); }}
  .stApp tr.blad td:first-child {{ border-left: 4px solid {m["zle"]}; }}
  /* wszystkie działy: panel na dział, w nim sekcje z opisem */
  [class*="st-key-dzial_"] {{ background: {m["panel"]}; border-radius: 16px; padding: 1.1rem 1.2rem .6rem; margin-bottom: .9rem; gap: .2rem; }}
  .stApp .dzial-tytul {{ font-family: Literata, Georgia, serif; font-size: 1.3rem; font-weight: 600; margin: 0; }}
  .stApp .dzial-opis {{ color: {m["przygaszony"]}; font-size: .9rem; margin: 0 0 1rem; }}
  .stApp .sekcja-opis {{ color: {m["przygaszony"]}; font-size: .82rem; margin: .1rem .2rem .8rem; line-height: 1.35; }}
  [class*="st-key-menu_do_"] button {{ justify-content: space-between; min-height: 2.8rem; }}
  [class*="st-key-menu_do_"] button p {{ font-weight: 600; font-size: 1rem; }}
  .stApp .opis-sekcji {{ font-size: .9rem; opacity: .75; margin: -.3rem 0 .6rem; }}
  .stApp p.krok {{ margin: .2rem 0; line-height: 1.3; }}
  .stApp .tlumaczenie {{ opacity: .8; font-style: italic; margin-top: -.4rem; }}
  .przeglad {{ border-left: 4px solid {m["ok"]}; padding: .45rem .7rem; margin: .35rem 0; border-radius: 4px;
              display: flex; flex-direction: column; gap: .1rem; background: color-mix(in srgb, {m["ok"]} 8%, transparent); }}
  .przeglad.zle {{ border-left-color: {m["zle"]}; background: color-mix(in srgb, {m["zle"]} 14%, transparent); }}
  .przeglad .rodz {{ font-size: .78rem; opacity: .7; }}
  .przeglad .pop {{ font-weight: 600; }}
  .przeglad.zle .twoja {{ color: {m["zle"]}; text-decoration: line-through; }}
  .przeglad .tl {{ font-style: italic; opacity: .8; font-size: .9rem; }}

  /* kontrolki */
  .stButton button, [data-testid="stFormSubmitButton"] button {{ background: transparent; color: {m["tekst"]};
      border: 1px solid {m["linia"]}; border-radius: 10px; width: 100%; font-weight: 500; }}
  .stButton button:hover, [data-testid="stFormSubmitButton"] button:hover {{ border-color: {m["tekst"]}; color: {m["tekst"]}; }}
  [data-testid="stFormSubmitButton"] button {{ background: {m["akcent"]}; color: {m["na_akcencie"]}; border-color: {m["akcent"]}; }}
  [data-testid="stFormSubmitButton"] button p {{ color: {m["na_akcencie"]} !important; }}
  [data-testid="stFormSubmitButton"] button:hover {{ filter: brightness(1.05); color: {m["na_akcencie"]}; border-color: {m["akcent"]}; }}
  [data-testid="stButtonGroup"] button {{ background: transparent; color: {m["tekst"]}; border-color: {m["linia"]}; border-radius: 10px; }}
  .stTextInput input, .stTextArea textarea {{ font-size: 1.1rem; background: {m["panel"]}; color: {m["tekst"]}; border-radius: 10px; }}
  .stTabs [data-baseweb="tab"] p {{ font-size: 1rem; }}
  .stTabs [aria-selected="true"] p {{ font-weight: 600; }}
  .stTabs [data-baseweb="tab-highlight"] {{ background: {m["akcent"]}; height: 3px; }}
  /* puste kontenery ze stylami i skryptem nie zostawiają odstępu */
  [data-testid="stElementContainer"]:has(> [data-testid="stHtml"] > script:only-child),
  [data-testid="stElementContainer"]:has(> [data-testid="stMarkdown"] style) {{ display: none; }}
  /* słowotwórstwo: luka podkreślona zakreślaczem, słowo-klucz jak naklejka nad zdaniem */
  .luka {{ border-bottom: 2px solid {m["akcent"]}; padding: 0 .2rem; }}
  .stApp .luka b.nr {{ font: 600 .78rem Figtree, system-ui, sans-serif; color: {m["przygaszony"]}; }}
  article.tekst.b2 .luka {{ white-space: nowrap; }}
  .stApp .klucz {{ display: inline-block; margin: .1rem 0 .3rem; padding: .15rem .55rem; border: 1px dashed {m["linia"]}; border-radius: 10px;
      font: 600 .9rem Figtree, system-ui, sans-serif; letter-spacing: .05em; color: {m["tekst"]}; }}
  /* ekran Dziś: odznaki jak naklejki w zeszycie, zdobyte zakreślone */
  .odznaki {{ display: flex; flex-wrap: wrap; gap: .45rem; margin: .4rem 0 1rem; }}
  .odznaka {{ border: 1px dashed {m["linia"]}; border-radius: 10px; padding: .3rem .65rem; font-size: .88rem; color: {m["przygaszony"]}; }}
  .stApp .odznaka.ma {{ background: {m["akcent"]}; border: 1px solid {m["akcent"]}; color: {m["na_akcencie"]}; font-weight: 600; }}
  .stApp .lekcja-plan {{ color: {m["przygaszony"]}; margin: .2rem 0 .8rem; line-height: 1.6; }}
  .st-key-l_start button {{ background: {m["akcent"]}; border-color: {m["akcent"]}; min-height: 3.2rem; }}
  .st-key-l_start button p {{ color: {m["na_akcencie"]} !important; font-weight: 600; font-size: 1.05rem; }}
  /* podręcznik: spis treści jak w książce, zamknięte lekcje przygaszone, wynik zaliczonych zakreślony */
  .stApp .kat-spis {{ font-family: Literata, Georgia, serif; font-weight: 600; margin: .8rem 0 .2rem; }}
  table.spis tr.zamknieta td {{ color: {m["przygaszony"]}; opacity: .55; }}
  table.spis .zal {{ background: {m["akcent"]}; color: {m["na_akcencie"]}; padding: 0 .3rem; border-radius: 2px; font-weight: 600; }}
  .karta.pulapka {{ border: 1px solid {m["zle"]}; }}
  .st-key-pd_dalej button, .st-key-pd_start button, .st-key-b2_dalej button, .st-key-b2_start button, .st-key-tp_start button {{ background: {m["akcent"]}; border-color: {m["akcent"]}; min-height: 3rem; }}
  .st-key-pd_dalej button p, .st-key-pd_start button p, .st-key-b2_dalej button p, .st-key-b2_start button p, .st-key-tp_start button p {{ color: {m["na_akcencie"]} !important; font-weight: 600; }}
  /* pisanie: polecenie jak kartka z egzaminu, licznik słów pod polem, wzór z łącznikami zakreślonymi markerem */
  .stApp .polecenie {{ white-space: pre-line; font-family: Literata, Georgia, serif; line-height: 1.6; color: {m["tekst"]}; margin: .5rem 0; }}
  .stApp .licznik {{ font-size: .9rem; color: {m["przygaszony"]}; margin: -.4rem 0 .6rem; }}
  .stApp .licznik b {{ font-variant-numeric: tabular-nums; color: {m["tekst"]}; }}
  .stApp .licznik[data-stan="ok"] b {{ color: {m["ok"]}; }}
  .stApp .licznik[data-stan="duzo"] b {{ color: {m["zle"]}; }}
  .stApp .wzor mark {{ color: {m["na_akcencie"]}; background: {m["akcent"]}; padding: 0 .12em; border-radius: 2px; }}
  .stApp .zwrot {{ font-family: Literata, Georgia, serif; font-weight: 600; }}
  .st-key-pis_sprawdz button {{ background: {m["akcent"]}; border-color: {m["akcent"]}; min-height: 3rem; }}
  .st-key-pis_sprawdz button p {{ color: {m["na_akcencie"]} !important; font-weight: 600; }}
  /* mówienie: stoper jak przycisk odsłuchu, w trakcie zakreślony, po czasie czerwony */
  button.stoper {{ background: none; border: 1px dashed {m["linia"]}; color: {m["tekst"]}; border-radius: 10px; min-width: 7.5rem;
      padding: .45rem 1rem; font: 600 1rem Figtree, system-ui, sans-serif; font-variant-numeric: tabular-nums; cursor: pointer; min-height: 2.6rem; }}
  button.stoper[data-stan="trwa"] {{ background: {m["akcent"]}; color: {m["na_akcencie"]}; border: 1px solid {m["akcent"]}; }}
  button.stoper[data-stan="koniec"] {{ border-color: {m["zle"]}; color: {m["zle"]}; }}
  .stApp .sytuacja {{ font-family: Literata, Georgia, serif; line-height: 1.55; color: {m["tekst"]}; margin: .35rem 0; }}
  .stApp .sytuacja b {{ font-family: Figtree, system-ui, sans-serif; color: {m["przygaszony"]}; font-weight: 600; margin-right: .3rem; }}
  /* ścieżka lekcji na ekranie Dziś: kółka jak naklejki, zaliczone zakreślone, następna w obwódce markera */
  .sciezka {{ position: relative; margin: .4rem 0 1rem; padding: .2rem 0; }}
  .sciezka .punkt {{ display: flex; align-items: center; gap: .75rem; margin: .55rem 0; padding-left: calc((var(--x) + 2) * 1.7rem); }}
  .sciezka .kolko {{ flex: 0 0 auto; width: 2.9rem; height: 2.9rem; border-radius: 50%; display: grid; place-items: center;
      font: 600 1rem Figtree, system-ui, sans-serif; border: 2px dashed {m["linia"]}; color: {m["przygaszony"]}; background: {m["panel"]}; }}
  .sciezka .podpis {{ flex: 1 1 auto; min-width: 0; font-size: .92rem; color: {m["przygaszony"]}; max-width: 16rem; line-height: 1.3; }}
  .sciezka .zaliczona .kolko {{ background: {m["akcent"]}; border: 2px solid {m["akcent"]}; color: {m["na_akcencie"]}; }}
  .sciezka .zaliczona .podpis {{ color: {m["tekst"]}; }}
  .sciezka .nastepna .kolko {{ width: 3.4rem; height: 3.4rem; border: 3px solid {m["akcent"]}; color: {m["tekst"]};
      box-shadow: 0 0 0 5px {m["panel"]}, 0 0 0 6px {m["linia"]}; }}
  .sciezka .nastepna .podpis {{ color: {m["tekst"]}; font-weight: 600; font-family: Literata, Georgia, serif; font-size: 1rem; }}
  .sciezka .otwarta .kolko {{ border-style: solid; color: {m["tekst"]}; }}
  .sciezka .zamknieta {{ opacity: .6; }}
  .sciezka .etap-poziomu {{ font: 600 .8rem Figtree, system-ui, sans-serif; color: {m["przygaszony"]}; letter-spacing: .04em;
      border-bottom: 1px dashed {m["linia"]}; padding-bottom: .2rem; margin: .8rem 0 .3rem; }}
  [class*="st-key-pkt_"] {{ gap: .75rem; margin: .2rem 0; }}
  [class*="st-key-stan_"] button {{ width: 2.9rem; height: 2.9rem; min-height: 0; padding: 0; border-radius: 50% !important;
      font: 600 1rem Figtree, system-ui, sans-serif; border: 2px dashed {m["przygaszony"]} !important; color: {m["przygaszony"]}; background: {m["panel"]}; }}
  [class*="st-key-stan_zaliczona_"] button {{ background: {m["akcent"]}; border: 2px solid {m["akcent"]} !important; color: {m["na_akcencie"]}; }}
  [class*="st-key-stan_nastepna_"] button {{ width: 3.4rem; height: 3.4rem; border: 3px solid {m["akcent"]} !important; color: {m["tekst"]};
      box-shadow: 0 0 0 5px {m["panel"]}, 0 0 0 6px {m["linia"]}; }}
  [class*="st-key-stan_otwarta_"] button {{ border-style: solid !important; color: {m["tekst"]}; }}
  [class*="st-key-stan_zamknieta_"] {{ opacity: .6; }}
  .stApp .podpis-zamknieta, .stApp .podpis-otwarta {{ color: {m["przygaszony"]}; font-size: .92rem; }}
  .stApp .podpis-zaliczona {{ font-size: .92rem; }}
  .stApp .podpis-nastepna {{ font-weight: 600; font-family: Literata, Georgia, serif; }}
  .st-key-l_mapa button {{ border-color: {m["akcent"]}; }}
  /* jasny motyw: listy wyboru, rozwijane panele i ramki komponentów dostają kolory motywu zamiast ciemnych domyślnych */
  [data-testid="stSelectbox"] [role="group"] {{ background: {m["panel"]}; border: 1px solid {m["linia"]}; border-radius: 10px; }}
  [data-testid="stSelectbox"] input[role="combobox"] {{ color: {m["tekst"]}; -webkit-text-fill-color: {m["tekst"]}; }}
  [data-testid="stSelectbox"] svg {{ color: {m["przygaszony"]}; fill: {m["przygaszony"]}; }}
  [role="listbox"] {{ background: {m["panel"]} !important; border: 1px solid {m["linia"]}; }}
  [role="listbox"] [role="option"] {{ color: {m["tekst"]}; }}
  [role="listbox"] [role="option"][data-focused], [role="listbox"] [role="option"][aria-selected="true"] {{ background: {m["linia"]}; }}
  [data-testid="stExpander"] details {{ border-color: {m["linia"]}; background: transparent; }}
  [data-testid="stExpander"] summary {{ color: {m["tekst"]}; }}
  .stTextArea textarea::placeholder, .stTextInput input::placeholder {{ color: {m["przygaszony"]}; opacity: .8; }}
  [data-testid="stProgressBarTrack"] {{ background: {m["linia"]}; }}
  [data-testid="stProgressBarTrack"] > div {{ background: {m["akcent"]}; }}
  {"" if ciemny else ".stCustomComponentV1 { filter: invert(.94) hue-rotate(180deg); border-radius: 10px; }"}
  button.sluchaj {{ background: none; border: 1px solid {m["linia"]}; color: {m["tekst"]}; border-radius: 10px;
      padding: .4rem 1rem; font: 500 .95rem Figtree, system-ui, sans-serif; cursor: pointer; min-height: 2.5rem; margin: .2rem 0; }}
  button.sluchaj:hover {{ border-color: {m["tekst"]}; }}
  /* menu sekcji: przyciski zawijają się w kilka rzędów, wygodne pod kciuk */
  [class*="st-key-menu_"] [data-testid="stButtonGroup"] button {{ min-height: 2.75rem; padding: 0 .9rem; }}
  /* grupa menu jak zakładka zeszytu: wybrana zakreślona; sekcje pod nią mniejsze, wybrana podkreślona markerem */
  [class*="st-key-menu_"]:not(.st-key-menu_grupa) [data-testid="stButtonGroup"] button {{ border-color: transparent; }}
  :focus-visible {{ outline: 2px solid {m["akcent"]} !important; outline-offset: 2px; }}
  @media (prefers-reduced-motion: reduce) {{ * {{ transition: none !important; animation: none !important; }} }}

  /* główne przyciski: jeden wyraźny na ekran */
  .stApp button[kind="primary"] {{ background: {m["akcent"]}; border-color: {m["akcent"]}; min-height: 3.1rem; }}
  .stApp button[kind="primary"] * {{ color: {m["na_akcencie"]} !important; font-weight: 600; }}
  .stApp button[kind="primary"]:hover {{ background: {m["akcent"]}; border-color: {m["tekst"]}; }}
  [data-testid="stFormSubmitButton"] button[kind="tertiaryFormSubmit"] {{ background: transparent; border-color: transparent; }}
  [data-testid="stFormSubmitButton"] button[kind="tertiaryFormSubmit"] p {{ color: {m["przygaszony"]} !important; }}
  .stApp button kbd, .stApp button [data-testid*="hortcut"] {{ opacity: .65; }}
  [data-testid="stPopoverBody"] {{ background: {m["panel"]}; border: 1px solid {m["linia"]}; border-radius: 14px; }}
  [data-testid="stPopoverBody"] p, [data-testid="stPopoverBody"] label {{ color: {m["tekst"]}; }}
  [data-testid="stPopover"] button {{ background: transparent; border: 1px solid {m["linia"]}; border-radius: 10px; color: {m["tekst"]}; }}

  /* menu: na laptopie kolumna z lewej, na tablecie i telefonie pasek na górze (dół zasłania przycisk Streamlit Cloud) */
  .st-key-nawigacja {{ position: fixed; z-index: 90; background: {m["panel"]}; }}
  .st-key-nawigacja button {{ border: 0; border-radius: 10px; background: transparent; }}
  .st-key-nawigacja button * {{ color: {m["przygaszony"]}; }}
  .st-key-nawigacja button:hover * {{ color: {m["tekst"]}; }}
  .stApp .st-key-nawigacja button[kind="primary"] {{ background: {m["tlo"]}; min-height: 0; }}
  .stApp .st-key-nawigacja button[kind="primary"] * {{ color: {m["akcent"]} !important; }}
  @media (min-width: 1100px) {{
    .st-key-nawigacja {{ left: 0; top: 0; bottom: 0; width: 176px; padding: 1.6rem .7rem; gap: .35rem; }}
    .st-key-nawigacja button, .stApp .st-key-nawigacja button[kind="primary"] {{ justify-content: flex-start; min-height: 2.9rem; padding: 0 .8rem; }}
    .stApp:has(.st-key-nawigacja) .block-container {{ margin-left: max(200px, calc(50vw - 360px)); margin-right: auto; }}
  }}
  @media (max-width: 1099px) {{
    .st-key-nawigacja {{ left: 0; right: 0; top: 0; width: 100%; border-bottom: 1px solid {m["linia"]};
        flex-direction: row !important; flex-wrap: nowrap; justify-content: center; gap: .2rem;
        padding: calc(.35rem + env(safe-area-inset-top)) .4rem .35rem; }}
    .st-key-nawigacja > div {{ flex: 1 1 0; min-width: 0; max-width: 8.5rem; width: auto !important; }}
    .st-key-nawigacja button, .stApp .st-key-nawigacja button[kind="primary"] {{ min-height: 3.4rem; padding: .2rem 0; }}
    .st-key-nawigacja button > div, .st-key-nawigacja button > div > span {{ flex-direction: column; gap: .1rem; }}
    .st-key-nawigacja button p {{ font-size: .78rem; }}
    .stApp:has(.st-key-nawigacja) .block-container {{ padding-top: 5.4rem; }}
    .stApp .block-container {{ padding-bottom: 4rem; }}
  }}
  .st-key-nawigacja button > div, [class*="st-key-krok_"] button > div {{ width: 100%; }}
  @media (min-width: 1100px) {{ .st-key-nawigacja button > div {{ justify-content: flex-start; }} }}
  [class*="st-key-krok_"] button > div, [class*="st-key-krok_"] button > div > span {{ justify-content: flex-start; text-align: left; }}
  .st-key-l_start {{ margin-top: .8rem; }}
  [data-testid="InputInstructions"] {{ display: none; }}
  /* wybrana opcja w kolorze akcentu; w zakładkach sekcji spokojniej: panel i napis w akcencie */
  .stApp [data-testid="stButtonGroup"] button[data-selected="true"] {{ background: {m["akcent"]} !important; border-color: {m["akcent"]} !important; }}
  .stApp [data-testid="stButtonGroup"] button[data-selected="true"] p {{ color: {m["na_akcencie"]} !important; font-weight: 600; }}
  .stApp [class*="st-key-menu_"] [data-testid="stButtonGroup"] button[data-selected="true"] {{ background: {m["panel"]} !important; border-color: transparent !important; }}
  .stApp [class*="st-key-menu_"] [data-testid="stButtonGroup"] button[data-selected="true"] p {{ color: {m["akcent"]} !important; }}
  @media (pointer: coarse) {{ .stApp button kbd {{ display: none; }} }}
  [data-testid="stCheckbox"] label:not([data-selected="true"]) > span + *, [data-testid="stCheckbox"] label:not([data-selected="true"]) > div:first-of-type {{ background-color: {m["linia"]}; border-color: {m["przygaszony"]}; }}
  [data-testid="stCheckbox"] label[data-selected="true"] > span + *, [data-testid="stCheckbox"] label[data-selected="true"] > div:first-of-type {{ background-color: {m["akcent"]}; }}
  /* start: następny krok i plan z ptaszkami */
  .st-key-nastepny {{ background: {m["panel"]}; border-radius: 16px; padding: 1.4rem 1.5rem 1.5rem; }}
  .stApp .nast-maly {{ color: {m["przygaszony"]}; margin: 0; }}
  .stApp .nast-tytul {{ font-family: Literata, Georgia, serif; font-size: 1.7rem; font-weight: 600; line-height: 1.25; margin: .1rem 0 .3rem; }}
  [class*="st-key-krok_"] button {{ border: 0; justify-content: flex-start; min-height: 2.8rem; padding: 0 .3rem; }}
  [class*="st-key-krok_"] button [data-testid="stIconMaterial"] {{ color: {m["przygaszony"]}; }}
  [class*="st-key-krok_zrobiony_"] button [data-testid="stIconMaterial"] {{ color: {m["ok"]}; }}
  [class*="st-key-krok_zrobiony_"] button p {{ color: {m["przygaszony"]}; }}
  /* odpowiedź: dobra krótko nad następnym zadaniem, zła jako karta z obiema wersjami */
  .odp-ok {{ border-left: 4px solid {m["ok"]}; padding: .1rem 0 .1rem .8rem; margin: .2rem 0 .6rem; }}
  .odp-ok p {{ margin: 0; }}
  .odp-zle {{ border: 1px solid {m["zle"]}; border-radius: 16px; padding: 1.1rem 1.3rem; margin: .4rem 0 1rem; background: {m["panel"]}; }}
  .odp-zle p, .odp-prawie p {{ margin: 0 0 .45rem; }}
  .odp-prawie {{ border: 1px solid {m["akcent"]}; border-radius: 16px; padding: 1rem 1.3rem; margin: .4rem 0 1rem; background: {m["panel"]}; }}
  .odp-prawie .tytul {{ color: {m["akcent"]} !important; font-weight: 600; }}
  .odp-prawie .dobra {{ font-family: Literata, Georgia, serif; font-size: 1.2rem; }}
  .odp-prawie .tu {{ color: {m["akcent"]}; border-bottom: 3px solid {m["akcent"]}; padding: 0 .1rem; }}
  .odp-prawie .czemu {{ color: {m["przygaszony"]}; }}
  /* wiersz „tekst + przycisk”: przycisk zostaje z prawej, a zawija się tekst */
  [class*="st-key-nowe_"], [class*="st-key-tr_karta_"], [class*="st-key-dl_karta_"], .st-key-tr_gora, .st-key-dl_gora {{ flex-wrap: nowrap !important; }}
  .st-key-l_poznane {{ margin-top: .8rem; }}
  .stApp .st-key-tr_cofnij button {{ padding: 0 .9rem; }}
  .przeglad.nowe {{ border-left-color: {m["akcent"]}; }}
  .dymek {{ background: {m["panel"]}; border-radius: 16px 16px 16px 4px; padding: .7rem 1rem; margin: 0 15% .1rem 0; }}
  .dymek.moj {{ background: color-mix(in srgb, {m["akcent"]} 16%, {m["tlo"]}); border-radius: 16px 16px 4px 16px; margin: 0 0 .1rem 15%; }}
  .dymek .kat {{ font-size: .8rem; color: {m["przygaszony"]}; }}
  .dymek .kwestia {{ margin: .1rem 0 0; line-height: 1.5; }}
  .ukladanka {{ min-height: 2.2rem; font-family: Literata, Georgia, serif; font-size: 1.25rem; border-bottom: 2px solid {m["linia"]}; padding-bottom: .4rem; }}
  .odp-zle .tytul {{ color: {m["zle"]} !important; font-weight: 600; }}
  .odp-zle .moja {{ color: {m["zle"]} !important; text-decoration: line-through; }}
  .odp-zle .dobra {{ color: {m["ok"]} !important; font-weight: 600; font-family: Literata, Georgia, serif; font-size: 1.2rem; }}
  .odp-zle .czemu {{ color: {m["przygaszony"]}; margin: .7rem 0 0; line-height: 1.55; }}

  /* telefon */
  @media (max-width: 640px) {{
    .block-container {{ padding: 1rem 1rem 3rem; }}
    .kafle {{ gap: 1.4rem; }}
    .kafle b {{ font-size: 1.35rem; }}
    .karta {{ padding: 1.1rem 1.2rem; }}
    .karta .pl {{ font-size: 1.45rem; }}
    .karta .en {{ font-size: 1.25rem; }}
    article.tekst {{ font-size: 1.05rem; }}
    [data-testid="stHorizontalBlock"]:has(.stButton) {{ flex-wrap: wrap; gap: .5rem; }}
    [data-testid="stHorizontalBlock"]:has(.stButton) > [data-testid="stColumn"] {{ flex: 1 1 calc(50% - .5rem) !important; min-width: calc(50% - .5rem) !important; }}
    .stButton button, [data-testid="stFormSubmitButton"] button {{ min-height: 3rem; }}
          .sciezka .punkt {{ padding-left: calc((var(--x) + 2) * 1.25rem); }}
  }}
</style>""", unsafe_allow_html=True)

# jeden skrypt odsłuchu na całą stronę (przyciski "Posłuchaj" to zwykły HTML, bez iframe)
st.html(SKRYPT_ODSLUCHU, unsafe_allow_javascript=True)
# listy wyboru tylko do wybierania: bez pisania w polu i bez klawiatury na tablecie (Streamlit domyślnie pozwala szukać)
st.html("""<script>
if (!window.wyborBezPisania) {
  window.wyborBezPisania = true;
  const zablokuj = () => document.querySelectorAll('[data-testid="stSelectbox"] input').forEach((i) => {
    if (!i.readOnly) { i.readOnly = true; i.setAttribute("inputmode", "none"); i.style.caretColor = "transparent"; }
  });
  new MutationObserver(zablokuj).observe(document.body, {childList: true, subtree: true});
  zablokuj();
}
</script>""", unsafe_allow_javascript=True)

# laptop: kursor od razu w polu odpowiedzi; na tablecie nie, żeby klawiatura nie wyskakiwała sama
st.html("""<script>
if (!window.kursorWPolu) {
  window.kursorWPolu = true;
  let ostatnie = null;
  const ustaw = () => {
    const pole = document.querySelector('.st-key-zadanie input[type="text"]');
    if (pole && pole !== ostatnie && matchMedia("(pointer: fine)").matches) pole.focus({preventScroll: true});
    ostatnie = pole;
  };
  new MutationObserver(ustaw).observe(document.body, {childList: true, subtree: true});
  ustaw();
}
</script>""", unsafe_allow_javascript=True)

# --- dane ---
@st.cache_resource
def baza():
    # Na Streamlit Cloud token MotherDuck jest w Secrets; lokalnie bez tokenu używany jest plik dane/nauka.duckdb
    try:
        for klucz in ("MOTHERDUCK_TOKEN", "ANTHROPIC_API_KEY"):
            if klucz in st.secrets:
                os.environ[klucz] = st.secrets[klucz]
    except FileNotFoundError:
        pass
    glowne = polacz()
    return glowne, glowne.execute("SELECT current_database()").fetchone()[0], threading.Lock(), Pamiec()


# Jedno połączenie z bazą na cały serwer, ale każde uruchomienie skryptu dostaje własny, świeży kursor:
# DuckDB nie pozwala dwóm wątkom naraz używać tego samego kursora (ResourceInUseException), a szybkie
# kliknięcia potrafią uruchomić nowy przebieg, zanim stary skończy zapytanie.
# Kursor otwiera się dopiero, gdy odpowiedzi nie ma w pamięci (każde pytanie do chmury to czekanie).
_glowne, _nazwa_bazy, _blokada, _pamiec = baza()


def nowy_kursor(schemat: bool = False):
    with _blokada:
        return kursor(_glowne, _nazwa_bazy, schemat=schemat)


if "schemat_28" not in st.session_state:
    nowy_kursor(schemat=True)
    _pamiec.uniewaznij({"karty"})  # start sesji mógł przeliczyć karty
    st.session_state.schemat_28 = True
con = Polaczenie(nowy_kursor, _pamiec)

# bez poziomu w adresie (pierwsze wejście) poziom materiałów bierzemy z ostatniego testu poziomującego
if "poziom_z_testu" not in st.session_state:
    st.session_state.poziom_z_testu = True
    _testy = testy_poziomujace(con)
    if "poziom" not in st.query_params and len(_testy):
        _nowy = tp.poziom_nauki(_testy["poziom"].iloc[-1])
        if _nowy != poziom:
            st.session_state._poziom_nowy = _nowy
            st.rerun()


@st.cache_resource
def klient_ai():
    """Klient Anthropic albo None, gdy nie ustawiono klucza (wtedy korekta AI jest ukryta)."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    import anthropic

    return anthropic.Anthropic()


def posluchaj(tekst: str, tempo: float = 0.9, etykieta: str = "Posłuchaj") -> None:
    # zwykły przycisk na stronie zamiast components.html: bez iframe, więc nic dodatkowego się nie ładuje
    st.html(przycisk_bez_ramki(tekst, tempo, etykieta), width="content")


dzis = date.today()
# pełne pliki (wszystkie poziomy) do opisu błędów; do nauki filtrujemy według poziomu
wszystkie_slowka, wszystkie_rodziny, wszystkie_phrasal = wczytaj("slowka"), wczytaj("rodziny"), wczytaj("phrasal")
bank_slowek = do_poziomu(wszystkie_slowka, poziom)
# słówka z mojego notatnika uczę się razem z resztą: fiszki, quiz, lekcja dnia, moje błędy
_moje_slowka = nt.moje_slowka(con)
slowka = nt.dolacz(bank_slowek, wszystkie_slowka, _moje_slowka, poziom)
wszystkie_slowka = nt.dolacz(wszystkie_slowka, wszystkie_slowka, _moje_slowka, poziom)
zdania = do_poziomu(wczytaj("zdania"), poziom)
gramatyka = do_poziomu(wczytaj("gramatyka"), poziom)
rodziny = do_poziomu(wczytaj("rodziny"), poziom)
phrasale = do_poziomu(wczytaj("phrasal"), poziom)
afiksy = wczytaj("afiksy")
tematy = wczytaj("tematy").set_index("temat")
pytania = do_poziomu(wczytaj("pytania"), poziom)

# karty w sesji; wczytujemy je od nowa, gdy zmieniło je inne urządzenie (np. tablet) albo ptaszek „Pamiętam”
_wersja_kart = _pamiec.wersja({"karty"})
if "karty" not in st.session_state or st.session_state.get("karty_wersja") != _wersja_kart:
    st.session_state.karty = wczytaj_karty(con)
    st.session_state.karty_wersja = _wersja_kart
karty: dict[str, Karta] = st.session_state.karty


def filtr_kategorii(df, klucz: str):
    kategorie = st.pills("Kategoria", sorted(df["kategoria"].unique()), selection_mode="multi", key=klucz)
    return df[df["kategoria"].isin(kategorie)] if kategorie else df


def limit_dzialu(w: str, opis: str = "w tym dziale") -> int:
    """Własny dzienny limit nowych kart każdego działu (i każdego rozdziału Kursu), z przyciskiem „ucz się dziś więcej”."""
    q = st.session_state
    klucz = f"limit_{w}"
    if klucz not in q:
        q[klucz] = int(st.query_params.get(klucz, q.get("limit_nowych", 10)))
    with st.expander(f"Nowe na dziś {opis}: {q[klucz] + q.get(f'extra_{w}', 0)} (zmień)"):
        st.slider("Ile nowych dziennie", 0, 50, key=klucz)
        if st.button("Ucz się dziś więcej: +10 nowych", key=f"plus_{w}", width="stretch"):
            q[f"extra_{w}"] = q.get(f"extra_{w}", 0) + 10
            st.rerun()
    st.query_params[klucz] = q[klucz]
    return q[klucz] + q.get(f"extra_{w}", 0)


def wiecej_na_dzis(w: str) -> None:
    """Gdy na dziś wszystko: zamiast ślepej uliczki przycisk do kolejnych nowych kart."""
    if st.button("Ucz się dalej: +10 nowych", key=f"dalej_{w}", type="primary", width="stretch"):
        st.session_state[f"extra_{w}"] = st.session_state.get(f"extra_{w}", 0) + 10
        st.rerun()


def przerobione(opisy: dict[str, tuple[str, str]], w: str) -> None:
    """Wszystko, co już przerobione w tym dziale: do poprawy (ostatnio źle) na czerwono, nauczone na zielono.

    opisy: klucz w bazie → (co było pytaniem, poprawna odpowiedź)."""
    s = stan_kluczy(con, list(opisy))
    zle, dobrze = s[~s["ostatnia_dobra"].astype(bool)], s[s["ostatnia_dobra"].astype(bool)]
    st.markdown(f'<div class="kafle"><div><b>{len(s)} / {len(opisy)}</b>przerobione</div>'
                f'<div><b>{len(dobrze)}</b>nauczone</div><div><b>{len(zle)}</b>do poprawy</div></div>',
                unsafe_allow_html=True)
    if not len(s):
        st.markdown("Jeszcze nic tu nie przerobiłeś. Zacznij od nauki, a wszystko, co zrobisz, pojawi się tutaj.")
        return
    widok = st.segmented_control("Pokaż", [f"Do poprawy ({len(zle)})", f"Nauczone ({len(dobrze)})"],
                                 default=f"Do poprawy ({len(zle)})" if len(zle) else f"Nauczone ({len(dobrze)})",
                                 key=f"przer_{w}", label_visibility="collapsed") or ""
    dane = zle if widok.startswith("Do poprawy") else dobrze
    st.caption("Zaznacz ptaszek „Pamiętam”, a karta przejdzie do nauczonych. Odznacz go, a wróci do poprawy.")
    for x in dane.itertuples():
        przod, tyl = opisy[x.slowo]
        klasa = "ok" if x.ostatnia_dobra else "zle"
        wiersz_z_ptaszkiem(x.slowo, bool(x.ostatnia_dobra), w,
                           f'<div class="przeglad {klasa}"><span class="rodz">dobrze {x.dobre} × · źle {x.bledy} ×</span>'
                           f'<span class="pop">{html.escape(str(tyl))}</span><span>{html.escape(str(przod))}</span></div>')
    if not len(dane):
        st.markdown("Pusto.")


def wiersz_z_ptaszkiem(klucz: str, pamietam: bool, w: str, karta_html: str) -> None:
    """Karta z ptaszkiem „Pamiętam”: zaznaczenie przenosi do nauczonych, odznaczenie z powrotem do poprawy."""
    def zmien() -> None:
        oznacz_stan(con, [klucz], pamietam=st.session_state[f"pt_{w}_{klucz}"])
        st.session_state["odswiez_calosc"] = True
        st.session_state.pop("karty", None)  # stan kart wczytamy od nowa, żeby liczniki się zgadzały

    with st.container(key=f"wiersz_{w}_{abs(hash(klucz))}", horizontal=True, vertical_alignment="center"):
        st.markdown(karta_html, unsafe_allow_html=True, width="stretch")
        st.checkbox("Pamiętam", value=pamietam, key=f"pt_{w}_{klucz}", on_change=zmien, width="content")
    # ptaszek bywa we fragmencie: przeładowujemy całą stronę, żeby liczniki i listy od razu się zgadzały
    if st.session_state.pop("odswiez_calosc", False):
        st.rerun(scope="app")


@st.fragment
def talia(nazwa: str, df, klucz: str, przod: str, tyl: str, opis: str | None, prefiks: str = "") -> None:
    """Fiszki z powtórkami SM-2 dla dowolnej talii (słówka albo całe zdania)."""
    # prefiks rozróżnia widżety, gdy ta sama talia jest w dwóch miejscach (zakładka Słówka i Kurs)
    w = prefiks + nazwa
    # najpierw karta, a filtr i limit pod nią: na telefonie zadanie ma być widać bez przewijania
    gora, dol = st.container(), st.container()
    with dol:
        df = (df if prefiks else filtr_kategorii(df, f"kat_{w}")).set_index(klucz)
    # w bazie zdania mają przedrostek "zdania:", słówka zostają bez niego (zgodność z etapem 3)
    id_karty = (lambda k: k) if nazwa == "slowka" else (lambda k: f"{nazwa}:{k}")
    if gora.segmented_control("Widok", ["Nauka", "Przerobione"], default="Nauka", key=f"widok_{w}",
                              label_visibility="collapsed") == "Przerobione":
        przerobione({id_karty(k): (df.loc[k, przod], df.loc[k, tyl] if tyl != klucz else k) for k in df.index}, w)
        return
    stan = {k: replace(karty.get(id_karty(k), Karta(k)), slowo=k) for k in df.index}
    do_nauki = do_powtorki(list(stan.values()), dzis)
    zalegle = [k for k in do_nauki if k.termin is not None]
    # SM-2 działa najlepiej z kilkoma nowymi kartami dziennie: reszta nowych czeka na kolejne dni.
    # Limit liczymy osobno dla tej talii (np. jednego rozdziału), żeby inny rozdział nie zjadał limitu.
    with dol:
        limit = limit_dzialu(w, "w tym rozdziale" if prefiks else "w tej talii")
    wolne = max(0, limit - nowe_dzisiaj_z(con, [id_karty(k) for k in df.index], dzis, tryb=w))
    nowe = [k for k in do_nauki if k.termin is None][:wolne]
    kolejka = zalegle + nowe

    opanowane = sum(k.interwal >= 21 for k in stan.values())
    with gora:
        st.markdown(f'<p class="pasek">Do powtórki <b>{len(zalegle)}</b>, nowe <b>{len(nowe)}</b>, '
                    f'nauczone <b>{opanowane}</b> z {len(df)}</p>', unsafe_allow_html=True)
        if not kolejka:
            st.markdown("Na dziś wszystko zrobione. Możesz uczyć się dalej albo wrócić jutro na powtórki.")
            wiecej_na_dzis(w)
            return
        # najpierw zaległe powtórki, potem nowe
        kolejka.sort(key=lambda k: (k.termin is None, k.termin or dzis))
        fiszka(kolejka[0], df.loc[kolejka[0].slowo], nazwa, w, id_karty(kolejka[0].slowo),
               przod, None if tyl == klucz else tyl, opis)


def fiszka(karta: Karta, wiersz, nazwa: str, w: str, klucz_bazy: str, przod: str, tyl: str | None, opis: str | None) -> None:
    """Jedna karta z talii. Przyciski działają w callbackach, więc jedno kliknięcie to jedno odświeżenie."""
    q = st.session_state
    tekst = karta.slowo if tyl is None else wiersz[tyl]
    odkryta = q.get(f"odkryta_{w}") == karta.slowo
    odpowiedz = ""
    if odkryta:
        odpowiedz = f'<p class="en">{tekst}</p>'
        if opis and wiersz[opis]:
            odpowiedz += f'<p class="ex">{wiersz[opis]}</p>'
            if isinstance(wiersz.get(f"{opis}_pl"), str):
                odpowiedz += f'<p class="tlumaczenie">{html.escape(wiersz[f"{opis}_pl"])}</p>'
    st.markdown(f'<div class="karta"><span class="kat">{wiersz["kategoria"]}, poziom {wiersz["poziom"]}</span>'
                f'<p class="pl">{wiersz[przod]}</p>{odpowiedz}</div>', unsafe_allow_html=True)

    def odkryj() -> None:
        q[f"odkryta_{w}"] = karta.slowo

    def ocen_karte(ocena: int) -> None:
        karty[klucz_bazy] = replace(ocen(karta, ocena, dzis), slowo=klucz_bazy)
        zapisz_karte(con, karty[klucz_bazy])
        # tryb = zakładka (slowka, kurs_slowka, zdania), żeby każda liczyła swój limit nowych
        zapisz_odpowiedz(con, klucz_bazy, w, ocena >= 3, ocena)
        q[f"odkryta_{w}"] = None

    if not odkryta:
        if nazwa == "zdania":
            st.caption("Powiedz zdanie na głos albo zapisz je w myślach, potem sprawdź.")
        st.button("Pokaż odpowiedź", key=f"pokaz_{w}", type="primary", width="stretch", shortcut="Space", on_click=odkryj)
        return
    posluchaj(tekst)
    for nr, (kolumna, (etykieta, ocena)) in enumerate(zip(st.columns(len(OCENY)), OCENY), 1):
        kolumna.button(etykieta, width="stretch", key=f"{w}_{ocena}", shortcut=str(nr), on_click=ocen_karte, args=(ocena,))


def zapisz_do_notatnika() -> None:
    """Dodaje linie z pola. Bez tłumaczenia przechodzi tylko słowo, które aplikacja już zna; reszta zostaje w polu."""
    q = st.session_state
    znane = {s.lower(): s for s in wczytaj("slowka")["slowo"]}
    dodane, brak = [], []
    for slowo, tlumaczenie, przyklad in nt.rozbij(q.nt_tekst):
        slowo = znane.get(slowo.lower(), slowo)
        if tlumaczenie or slowo.lower() in znane:
            nt.dodaj(con, slowo, tlumaczenie, przyklad)
            dodane.append(slowo)
        else:
            brak.append(slowo)
    q.nt_wynik = (dodane, brak)
    q.nt_tekst = "\n".join(f"{s} - " for s in brak)


def moj_notatnik() -> None:
    """Własne słówka oraz lista z dzisiaj do przepisania do zeszytu."""
    q = st.session_state
    widok = st.segmented_control("Widok", ["Moje słówka", "Słówka z dzisiaj"], default="Moje słówka", key="nt_widok",
                                 label_visibility="collapsed")
    if widok == "Słówka z dzisiaj":
        lista = slowka_dnia(con, dzis, list(wszystkie_slowka["slowo"]))
        if not lista:
            st.markdown("Dziś jeszcze nie było słówek. Po lekcji albo fiszkach znajdziesz tu listę do przepisania.")
            return
        st.markdown(f"Dziś przerobione: **{len(lista)}**, z błędem: **{sum(not b for _, b in lista)}** (są na górze). "
                    "Możesz je przepisać na tablecie.")
        w = wszystkie_slowka.set_index("slowo")
        wiersze = "".join(f'<tr><td><b>{html.escape(s)}</b><br><small>{html.escape(w.loc[s, "przyklad"])}</small></td>'
                          f'<td>{html.escape(w.loc[s, "tlumaczenie"])}</td><td class="prawo">{"" if ok else "z błędem"}</td></tr>'
                          for s, ok in lista)
        st.markdown(f'<table class="lista">{wiersze}</table>', unsafe_allow_html=True)
        st.download_button("Pobierz listę (plik tekstowy)", "\n".join(f'{s} - {w.loc[s, "tlumaczenie"]}' for s, _ in lista),
                           file_name=f"slowka_{dzis}.txt", key="nt_plik", width="stretch")
        return

    st.text_area("Nowe słówka, każde w osobnej linii: słowo - tłumaczenie", key="nt_tekst", height=130,
                 placeholder="bottleneck - wąskie gardło\nto churn - odchodzić ; Customers churn every month.")
    st.caption("Po średniku możesz dopisać przykład. Jeśli aplikacja zna słowo, wystarczy samo słowo po angielsku.")
    st.button("Dodaj do nauki", key="nt_dodaj", type="primary", width="stretch", on_click=zapisz_do_notatnika)
    if wynik := q.pop("nt_wynik", None):
        dodane, brak = wynik
        if dodane:
            st.markdown(f'<p class="wynik-ok">Dodane: {html.escape(", ".join(dodane))}. Będą pierwsze wśród nowych słówek w fiszkach i w lekcji dnia.</p>',
                        unsafe_allow_html=True)
        if brak:
            st.markdown(f'<p class="wynik-zle">Dopisz tłumaczenie: {html.escape(", ".join(brak))}.</p>', unsafe_allow_html=True)
    moje = slowka[slowka["rozdzial"] == nt.MOJE]
    if not len(moje):
        return
    st.markdown(f"#### W notatniku: {len(moje)}")
    for x in moje.itertuples():
        with st.container(key=f"nt_w_{x.Index}", horizontal=True, vertical_alignment="center"):
            st.markdown(f'<b>{html.escape(x.slowo)}</b>: {html.escape(x.tlumaczenie)}', unsafe_allow_html=True, width="stretch")
            st.button("Usuń", key=f"nt_u_{x.slowo}", on_click=nt.usun, args=(con, x.slowo), width="content")


def czy_literowka(odp: str, wzor: str, rodzaj: str = "slowko") -> bool:
    """Literówka nie kończy zadania: zapamiętujemy, gdzie jest, a to samo pytanie zostaje do poprawienia."""
    if ocen_tekst(odp, wzor, rodzaj) != "literowka":
        return False
    st.session_state.literowka = zaznacz(odp, wzor)
    return True


def pokaz_literowke() -> None:
    if kawalki := st.session_state.pop("literowka", None):
        tekst = "".join(html.escape(t) if ok else f'<b class="tu">{html.escape(t)}</b>' for t, ok in kawalki)
        st.markdown(f'<div class="odp-prawie"><p class="tytul">Prawie: to tylko literówka</p><p class="dobra">{tekst}</p>'
                    '<p class="czemu">Popraw zaznaczone miejsce i sprawdź jeszcze raz. To nie jest błąd.</p></div>', unsafe_allow_html=True)


def zadania_z_bledow() -> list[dict]:
    """Do 10 zadań z błędów z ostatnich 30 dni, które wciąż są do poprawy."""
    b = moje_bledy(con, dzis, 30)
    m = {"slowka": wszystkie_slowka, "phrasal": wszystkie_phrasal, "rodziny": wszystkie_rodziny,
         "gramatyka": gramatyka, "zdania": wczytaj("zdania")}
    return tr.z_bledow(list(b.loc[~b["poprawione"], "slowo"]), m, random.Random())


def popraw_bledy() -> None:
    nowy_trening(tr.MOJE_BLEDY)
    idz_do("Trening")


def nowy_trening(tryb: str) -> None:
    losowe = random.Random()
    zadania = zadania_z_bledow() if tryb == tr.MOJE_BLEDY else tr.zestaw(con, tryb, poziom, zdania, losowe)
    st.session_state.tr = {"tryb": tryb, "zadania": zadania, "nr": 0, "dobre": 0,
                           "ostatnia": None, "ulozone": [], "xp": None, "ziarno": random.randrange(10**6)}


def zapisz_zadanie(klucz: str, dobra: bool) -> None:
    """Odpowiedź z treningu. Słówka, słowotwórstwo i phrasal verbs to te same karty SM-2 co w swoich działach."""
    rodzaj = klucz.split(":")[0] if ":" in klucz else ""
    if rodzaj in ("", "phrasal", "slowotw"):
        ocen_karte_modulu(klucz, {"": "fiszki", "slowotw": "slowotworstwo"}.get(rodzaj, rodzaj), dobra)
    else:
        zapisz_odpowiedz(con, klucz, {"zdania": "lekcja_zdania"}.get(rodzaj, rodzaj), dobra)


@st.fragment
def trening() -> None:
    """Zestaw 8 zadań jednego rodzaju. Po każdej odpowiedzi krótkie „dlaczego”, także gdy było dobrze."""
    q = st.session_state
    if "tr" not in q:
        for i, (nazwa, (_, opis)) in enumerate(tr.KOLEJNOSC.items()):
            with st.container(key=f"tr_karta_{i}", horizontal=True, vertical_alignment="center"):
                st.markdown(f"**{nazwa}**  \n{opis}", width="stretch")
                st.button("Zacznij", key=f"tr_start_{i}", on_click=nowy_trening, args=(nazwa,), width="content")
        return
    s = q.tr
    ile = len(s["zadania"])
    if not ile:
        st.markdown("Nie ma już błędów do poprawy. Tak trzymaj!")
        st.button("Wybierz inne zadania", key="tr_inny", type="primary", width="stretch", on_click=q.pop, args=("tr", None))
        return
    with st.container(key="tr_gora", horizontal=True, vertical_alignment="center"):
        st.progress(s["nr"] / ile, text=f'{s["tryb"]}: {min(s["nr"] + (s["ostatnia"] is None), ile)} z {ile}', width="stretch")
        st.button("Zakończ", key="tr_koniec", on_click=q.pop, args=("tr", None), width="content")

    if o := s["ostatnia"]:
        pokaz_odpowiedz(o)
        if o["dobra"] and o["dlaczego"]:
            st.caption(o["dlaczego"])
        posluchaj(o["tekst"])
        st.button("Dalej", key="tr_dalej", type="primary", width="stretch", shortcut="Enter", on_click=s.update, kwargs={"ostatnia": None})
        return
    if s["nr"] >= ile:
        if s["xp"] is None:  # raz, także gdy ekran się odświeży
            s["xp"] = s["dobre"] * tr.XP_ZA_DOBRE + tr.XP_ZA_ZESTAW
            zapisz_xp(con, "poprawa" if s["tryb"] == tr.MOJE_BLEDY else "trening", s["xp"])
        koniec = ("Dobre odpowiedzi zniknęły z listy do poprawy." if s["tryb"] == tr.MOJE_BLEDY
                  else "Błędne zadania będą pierwsze w następnym zestawie.")
        st.markdown(f'<div class="karta"><span class="kat">Zestaw skończony</span><p class="pl">{s["dobre"]} / {ile}</p>'
                    f'<p class="ex">+{s["xp"]} XP. {koniec}</p></div>', unsafe_allow_html=True)
        st.button("Następny zestaw", key="tr_nowy", type="primary", width="stretch", on_click=nowy_trening, args=(s["tryb"],))
        st.button("Inny rodzaj zadań", key="tr_inny", width="stretch", on_click=q.pop, args=("tr", None))
        return

    z = s["zadania"][s["nr"]]
    los = random.Random(s["ziarno"] + s["nr"])  # ta sama kolejność opcji po każdym odświeżeniu

    def odpowiedz(dobra: bool, wpisane: str) -> None:
        zapisz_zadanie(z.get("zapis", tr.PREFIKS + z["klucz"]), dobra)
        s["ostatnia"] = {"dobra": dobra, "tekst": z["klucz"], "wpisane": wpisane, "tl": z["pl"],
                         "dlaczego": z.get("czemu_zle", {}).get(wpisane, z["czemu"])}
        s["dobre"] += dobra
        s["nr"] += 1
        s["ulozone"] = []

    if z["rodzaj"] == "uklad":
        slowa = tr.kafelki(z["dobrze"], los)

        def dodaj(i: int) -> None:
            s["ulozone"].append(i)
            if len(s["ulozone"]) == len(slowa):
                ulozone = [slowa[j] for j in s["ulozone"]]
                odpowiedz(tr.czy_ulozone(ulozone, z["dobrze"]), " ".join(ulozone))

        st.markdown(f'<div class="karta"><span class="kat">Ułóż po angielsku</span><p class="pl">{html.escape(z["tresc"])}</p>'
                    f'<p class="ukladanka">{html.escape(" ".join(slowa[j] for j in s["ulozone"]))}</p></div>', unsafe_allow_html=True)
        with st.container(key="tr_slowa", horizontal=True):
            for i, slowo in enumerate(slowa):
                st.button(slowo, key=f'tr_s_{s["nr"]}_{i}', disabled=i in s["ulozone"], on_click=dodaj, args=(i,), width="content")
        st.button("Cofnij słowo", key="tr_cofnij", type="tertiary", disabled=not s["ulozone"], on_click=s["ulozone"].pop if s["ulozone"] else None)
        return

    if z["rodzaj"] in ("bledy", "wpis"):
        poprawianie = z["rodzaj"] == "bledy"
        jak = z.get("jak", "forma")
        klucz = f'tr_odp_{s["ziarno"]}_{s["nr"]}'

        def wpisano() -> None:
            odp = q.get(klucz, "").strip()
            if odp and not czy_literowka(odp, z["dobrze"], jak):
                odpowiedz(ocen_tekst(odp, z["dobrze"], jak) == "dobrze", odp)

        pl = f'<p class="ex">{html.escape(z["pl"])}</p>' if z["pl"] != z["tresc"] else ""
        st.markdown(f'<div class="karta"><span class="kat">{html.escape(z.get("napis", "Znajdź i popraw błąd"))}</span>'
                    f'<p class="zdanie">{html.escape(z["tresc"])}</p>{pl}</div>', unsafe_allow_html=True)
        pokaz_literowke()
        with st.form(f"f_{klucz}", border=False):
            st.text_input("Popraw zdanie" if poprawianie else "Twoja odpowiedź", value=z["tresc"] if poprawianie else "", key=klucz, autocomplete="off")
            st.form_submit_button("Sprawdź", width="stretch", on_click=wpisano)
        return

    # w dialogu tłumaczenie zdradzałoby odpowiedź, więc pokazuję je dopiero po wyborze
    pl = f'<p class="ex">{html.escape(z["pl"])}</p>' if z["rodzaj"] != "dialog" else ""
    st.markdown(f'<div class="karta"><span class="kat">{html.escape(z.get("napis", s["tryb"]))}</span>'
                f'<p class="zdanie">{html.escape(z["tresc"])}</p>{pl}</div>', unsafe_allow_html=True)
    for i, o in enumerate(tr.opcje(z, los), 1):
        st.button(o, key=f'tr_o_{s["nr"]}_{i}', width="stretch", shortcut=str(i), on_click=odpowiedz,
                  args=(o == z["dobrze"], o if z["rodzaj"] == "dialog" else tr.pelne(z["tresc"], o)))


def lekcja_gramatyki() -> None:
    q = st.session_state
    dostepne = [t for t in TEMATY if t in set(gramatyka["temat"])]
    wyniki = wyniki_gramatyki(con)

    def etykieta(t: str) -> str:
        if t not in wyniki:
            return t
        dobre, wszystkie = wyniki[t]
        return f"{t}  ·  łącznie zrobione zdania: {wszystkie}, dobrze: {dobre}"

    temat = st.selectbox("Temat (po kolei od podstaw)", dostepne, key="temat", format_func=etykieta)
    st.caption("Przy temacie: ile zdań z tego tematu zrobiłeś łącznie, we wszystkich podejściach. "
               "Liczba 1/8 niżej to postęp w bieżącym zestawie.")
    info = tematy.loc[temat]
    st.markdown(f'<div class="karta"><span class="kat">{temat} · {info["poziom"]}</span>'
                f'<p class="zasada">{info["zasada"]}</p><p class="ex">{info["przyklad"]}</p></div>',
                unsafe_allow_html=True)

    if q.get("g_temat") != temat:
        q.g_temat, q.g_nr, q.g_dobre, q.g_ostatnia = temat, 0, 0, None
        q.g_zadania = cwiczenia(gramatyka, temat, 8, random.Random()).to_dict("records")

    if q.g_ostatnia:
        dobra, tekst, *reszta = q.g_ostatnia
        tl = reszta[0] if reszta else ""
        klasa = "wynik-ok" if dobra else "wynik-zle"
        st.markdown(f'<p class="{klasa}">{"Dobrze" if dobra else "Źle. Poprawnie"}: {html.escape(tekst)}</p>'
                    + (f'<p class="tlumaczenie">{html.escape(tl)}</p>' if tl else ""), unsafe_allow_html=True)

    if q.g_nr >= len(q.g_zadania):
        st.markdown(f"**Wynik: {q.g_dobre} / {len(q.g_zadania)}**")
        if st.button("Jeszcze raz", key="g_znowu"):
            del q.g_temat
            st.rerun()
        return

    z = q.g_zadania[q.g_nr]
    podpowiedz = f" ({z['podpowiedz']})" if z["podpowiedz"] else ""
    st.markdown(f'**{q.g_nr + 1}/{len(q.g_zadania)}.** {z["zdanie"]}{podpowiedz}')
    pokaz_literowke()
    with st.form(f"g{temat}{q.g_nr}", clear_on_submit=True, border=False):
        odp = st.text_input("Wpisz brakujące słowo (lub słowa)", autocomplete="off")
        if st.form_submit_button("Sprawdź", width="stretch"):
            if czy_literowka(odp, z["odpowiedz"], "forma"):
                st.rerun()
            dobra = sprawdz(odp, z["odpowiedz"], literowki=False)
            q.g_dobre += dobra
            q.g_ostatnia = (dobra, z["zdanie"].replace("____", z["odpowiedz"].split("/")[0].strip()),
                            z.get("zdanie_pl") if isinstance(z.get("zdanie_pl"), str) else "")
            zapisz_odpowiedz(con, f"gramatyka:{temat}", "gramatyka", dobra)
            q.g_nr += 1
            st.rerun()


TRYBY = {"Po angielsku (PL → EN)": "pl_en", "Uzupełnij lukę": "luki", "Moje słabe słowa (PL → EN)": "slabe",
         "Czy jeszcze pamiętam? (nauczone)": "sprawdzian", "Czasowniki nieregularne": "nieregularne"}


def zacznij_sprawdzian() -> None:
    """Kilka dawno nauczonych słówek; zapomniane wracają do powtórek."""
    q = st.session_state
    slowa = do_sprawdzenia(con, list(slowka["slowo"]), dzis)
    q.tryb, q.nr, q.dobre, q.ostatnia = "sprawdzian", 0, 0, None
    q.pytania = losuj_pytania(slowka[slowka["slowo"].isin(slowa)], "pl_en", len(slowa), random.Random())
    idz_do("Quiz")


def quiz() -> None:
    q = st.session_state
    wybrane = filtr_kategorii(slowka, "kat_quiz")
    if "pytania" not in q:
        tryb = st.radio("Rodzaj", list(TRYBY), horizontal=True)
        ile = st.select_slider("Liczba pytań", [5, 10, 20], value=10)
        if st.button("Zacznij quiz"):
            q.tryb = TRYBY[tryb]
            if q.tryb == "sprawdzian":
                wybrane = slowka[slowka["slowo"].isin(do_sprawdzenia(con, list(wybrane["slowo"]), dzis, ile))]
            if q.tryb == "nieregularne":
                czasowniki = do_poziomu(wczytaj("nieregularne"), poziom)
                q.pytania = pytania_nieregularne(czasowniki, ile, random.Random())
                q.nr, q.dobre, q.ostatnia = 0, 0, None
                st.rerun()
            if q.tryb == "slabe":
                # słowa, w których było najwięcej błędów (z fiszek i quizu)
                q.tryb = "pl_en"
                wybrane = slowka[slowka["slowo"].isin(slabe(con, ile)["slowo"])]
            q.pytania = losuj_pytania(wybrane, "pl_en" if q.tryb == "sprawdzian" else q.tryb, ile, random.Random())
            if not q.pytania:
                del q.pytania
                st.markdown("Nie ma jeszcze słówek nauczonych co najmniej 5 dni temu. Wróć tu za kilka dni." if q.tryb == "sprawdzian"
                            else "Nie ma jeszcze słów z błędami. Poćwicz fiszki albo quiz.")
                return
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
        if q.tryb == "sprawdzian":
            st.markdown("Wszystko zostało w głowie." if q.dobre == len(q.pytania)
                        else "Zapomniane słówka wracają jutro do powtórek i są w Moich błędach.")
        if st.button("Nowy quiz"):
            del q.pytania
            st.rerun()
        return

    p = q.pytania[q.nr]
    podpowiedz = f'<p class="ex">{p.podpowiedz}</p>' if p.podpowiedz else ""
    st.markdown(f'<div class="karta"><span class="kat">Pytanie {q.nr + 1} z {len(q.pytania)}</span>'
                f'<p class="pl">{p.tresc}</p>{podpowiedz}</div>', unsafe_allow_html=True)
    pokaz_literowke()
    with st.form(f"pytanie{q.nr}", clear_on_submit=True, border=False):
        etykieta = "Wpisz II i III formę, np. built built" if q.tryb == "nieregularne" else "Twoja odpowiedź po angielsku"
        odp = st.text_input(etykieta, autocomplete="off")
        if st.form_submit_button("Sprawdź", width="stretch"):
            if czy_literowka(odp, p.odpowiedz, "forma" if q.tryb == "nieregularne" else "slowko"):
                st.rerun()
            dobra = ocen_tekst(odp, p.odpowiedz) == "dobrze"
            q.dobre += dobra
            if q.tryb == "sprawdzian":  # zapomniane słówko wraca do powtórek, zapamiętane odchodzi na dłużej
                ocen_karte_modulu(p.odpowiedz, "sprawdzian", dobra)
            else:
                zapisz_odpowiedz(con, p.odpowiedz, q.tryb, dobra)
            q.ostatnia = (dobra, f"{p.podpowiedz if q.tryb == 'luki' else p.tresc} → {p.odpowiedz}")
            q.nr += 1
            st.rerun()

ETYKIETY_ETAPOW = {"powitanie": "Powitanie", "o sobie": "O sobie", "doswiadczenie": "Doświadczenie",
                   "techniczne": "Pytanie techniczne", "behawioralne": "Pytanie o zachowanie", "zakonczenie": "Zakończenie"}


@st.cache_data(ttl=3600, show_spinner=False)
def uwagi_jezykowe(tekst: str):
    import httpx

    return sprawdz_tekst(tekst, httpx)


def sprawdz_gramatyke(tekst: str, klucz: str) -> None:
    """Darmowa korekta gramatyki i pisowni (LanguageTool). Tekst idzie na ich serwer, więc tylko na żądanie."""
    if not tekst.strip():
        return
    if not st.session_state.get(f"lt_{klucz}"):
        if st.button("Sprawdź gramatykę i pisownię (za darmo)", key=f"ltb_{klucz}", width="stretch"):
            st.session_state[f"lt_{klucz}"] = True
            st.rerun()
        return
    try:
        with st.spinner("Sprawdzam..."):
            uwagi = uwagi_jezykowe(tekst)
    except Exception:
        st.markdown('<p class="wynik-zle">Sprawdzanie jest chwilowo niedostępne (brak sieci albo limit zapytań). Spróbuj za minutę.</p>',
                    unsafe_allow_html=True)
        return
    if not uwagi:
        st.markdown('<p class="wynik-ok">Nie znalazłem błędów gramatyki ani pisowni.</p>', unsafe_allow_html=True)
        return
    lista = "".join(f"<li><s>{html.escape(u.fragment)}</s> → <b>{html.escape(', '.join(u.propozycje) or '?')}</b>"
                    f"<br><small>{html.escape(u.komunikat)}</small></li>" for u in uwagi)
    st.markdown(f'<div class="karta"><span class="kat">Znalezione błędy: {len(uwagi)}</span>'
                f'<p class="zasada">{oznacz(tekst, uwagi)}</p><ul class="bledy">{lista}</ul></div>', unsafe_allow_html=True)
    st.caption("Sprawdza LanguageTool. Nie wyłapie wszystkiego i czasem się myli, ale błędy typu he go / he have znajdzie.")


def korekta_ai(pytanie: str) -> None:
    q = st.session_state
    klient = klient_ai()
    if klient is None or not q.r_tekst.strip():
        return
    if q.r_korekta is None:
        if st.button("Popraw moją odpowiedź (AI)", key=f"ai{q.r_nr}", width="stretch"):
            with st.spinner("Sprawdzam odpowiedź..."):
                try:
                    q.r_korekta = popraw(pytanie, q.r_tekst, klient) or "brak"
                except Exception:  # brak sieci, limit, zły klucz: aplikacja działa dalej bez korekty
                    q.r_korekta = "błąd"
            st.rerun()
        return
    k = q.r_korekta
    if isinstance(k, str):
        st.markdown("Nie udało się teraz sprawdzić odpowiedzi. Spróbuj później.")
        return
    bledy = "".join(f'<li><s>{b.oryginal}</s> → <b>{b.poprawka}</b><br><small>{b.wyjasnienie}</small></li>'
                    for b in k.bledy) or "<li>Bez błędów, świetnie!</li>"
    st.markdown(f'<div class="karta"><span class="kat">Korekta AI · poziom odpowiedzi {k.poziom}</span>'
                f'<ul class="bledy">{bledy}</ul><p class="zasada"><b>Poprawnie:</b> {k.poprawiona}</p>'
                f'<p class="zasada"><b>Naturalniej:</b> {k.naturalniej}</p><p class="ex">{k.wskazowka}</p></div>',
                unsafe_allow_html=True)
    posluchaj(k.naturalniej)


def termin_rozmowy() -> None:
    """Umówiona rozmowa: po zapisaniu terminu plan dnia prowadzi przez przygotowania."""
    u = umowiona_rozmowa(con)
    aktywna = u is not None and u[1] >= dzis
    napis = f"Rozmowa {u[1]:%d.%m.%Y}{f', {u[2]}' if u[2] else ''} (dni do rozmowy: {(u[1] - dzis).days})" if aktywna else "Mam umówioną rozmowę"
    with st.expander(napis):
        st.caption("Podaj termin, a na ekranie Dziś codziennie zobaczysz jeden temat do przygotowania. Dzień przed rozmową będzie próba.")
        a, b = st.columns(2)
        kiedy = a.date_input("Kiedy", value=u[1] if aktywna else dzis + timedelta(days=7), min_value=dzis, format="DD.MM.YYYY", key="tr_kiedy")
        firma = b.text_input("Firma", value=u[2] if aktywna else "", key="tr_firma", autocomplete="off")
        if st.button("Zapisz termin", key="tr_zapisz", type="primary", width="stretch"):
            zapisz_rozmowe(con, kiedy, firma.strip())
            st.rerun()
        if aktywna and st.button("Odwołaj plan przygotowań", key="tr_usun", width="stretch"):
            zapisz_rozmowe(con, None, "")
            st.rerun()


def probna_rozmowa() -> None:
    q = st.session_state
    if "r_pytania" not in q:
        termin_rozmowy()
    if "r_pytania" not in q:
        st.markdown("Kilka pytań w kolejności jak na prawdziwej rozmowie. Odpowiadaj pełnymi zdaniami, "
                    "najlepiej najpierw na głos, potem wpisz lub podyktuj (mikrofon na klawiaturze telefonu). "
                    "Po każdej odpowiedzi zobaczysz wzór i zwroty, których warto użyć.")
        moje = moje_odpowiedzi(con)
        if moje:
            with st.expander(f"Moje przygotowane odpowiedzi ({len(moje)}): ucz się ich na głos"):
                for i, (pyt, tekst) in enumerate(moje.items()):
                    st.markdown(f"**{pyt}**  \n{tekst}")
                    posluchaj(tekst)
        if st.button("Zacznij rozmowę", key="r_start"):
            q.r_pytania = ulozona_rozmowa(pytania, random.Random())
            q.r_nr, q.r_ocena = 0, None
            st.rerun()
        return

    if q.r_nr >= len(q.r_pytania):
        st.markdown('<p class="wynik-ok">Koniec rozmowy. Thank you for your time!</p>', unsafe_allow_html=True)
        if st.button("Nowa rozmowa", key="r_nowa"):
            del q.r_pytania
            st.rerun()
        return

    p = q.r_pytania[q.r_nr]
    st.markdown(f'<div class="karta"><span class="kat">Pytanie {q.r_nr + 1} z {len(q.r_pytania)} · '
                f'{ETYKIETY_ETAPOW[p["etap"]]}</span><p class="pl">{p["pytanie"]}</p></div>', unsafe_allow_html=True)
    posluchaj(p["pytanie"])
    moja = moje_odpowiedzi(con).get(p["pytanie"])
    if moja and q.r_ocena is None:
        with st.expander("Moja przygotowana odpowiedź (spróbuj najpierw bez niej)"):
            st.markdown(moja)
    with st.expander("Nie rozumiem pytania / podpowiedź"):
        st.markdown(f'*{p["tlumaczenie"]}*  \n{p["wskazowka"]}')

    if q.r_ocena is None:
        st.markdown("Odpowiedz głosem: kliknij, mów, kliknij jeszcze raz. Tekst pojawi się niżej i możesz go poprawić.")
        nagranie = mic_recorder("Mów (nagrywanie)", "Zakończ", just_once=True, format="wav", key=f"mic_r{q.r_nr}")
        if nagranie:
            with st.spinner("Rozpoznaję mowę..."):
                tekst = rozpoznaj(nagranie)
            if tekst:
                q[f"r_glos{q.r_nr}"] = (tekst, sekundy(nagranie))
            else:
                st.markdown('<p class="wynik-zle">Nie udało się rozpoznać. Mów wyraźniej, bliżej mikrofonu, i spróbuj jeszcze raz.</p>',
                            unsafe_allow_html=True)
        glos = q.get(f"r_glos{q.r_nr}")
        with st.form(f"r{q.r_nr}", border=False):
            odp = st.text_area("Twoja odpowiedź po angielsku", value=glos[0] if glos else "", height=160)
            if st.form_submit_button("Wyślij odpowiedź", width="stretch"):
                q.r_ocena = ocen_odpowiedz(odp, p["zwroty"])
                q.r_tekst, q.r_korekta = odp, None
                wszystkie = len(q.r_ocena.uzyte) + len(q.r_ocena.brakujace)
                zapisz_odpowiedz(con, f"rozmowa:{p['pytanie']}", "rozmowa", 2 * len(q.r_ocena.uzyte) >= wszystkie)
                st.rerun()
        return

    o = q.r_ocena
    if o.slowa < (5 if p["etap"] == "powitanie" else 15):
        dlugosc = "za krótko, spróbuj rozwinąć odpowiedź o przykład"
    elif o.slowa > 150 and p["etap"] != "o sobie":
        dlugosc = "dość długo, na rozmowie lepiej krócej i konkretnie"
    else:
        dlugosc = "dobra długość"
    st.markdown(f"**{o.slowa} słów**: {dlugosc}")
    glos = q.get(f"r_glos{q.r_nr}")
    if glos:
        tempo = slowa_na_minute(glos[0], glos[1])
        uwaga = "spokojnie, ale możesz mówić trochę płynniej" if tempo < 90 else "dobre tempo rozmowy" if tempo <= 160 else "szybko, zwolnij trochę"
        st.markdown(f"Mówiłeś **{glos[1]:.0f} s**, tempo **{tempo} słów na minutę**: {uwaga}.")
    uzyte = "".join(f'<span class="zwrot ok">{z}</span>' for z in o.uzyte)
    brak = "".join(f'<span class="zwrot">{z}</span>' for z in o.brakujace)
    if uzyte:
        st.markdown(f'Użyte zwroty: {uzyte}', unsafe_allow_html=True)
    if brak:
        st.markdown(f'Spróbuj użyć: {brak}', unsafe_allow_html=True)
    sprawdz_gramatyke(q.r_tekst, f"r{q.r_nr}")
    korekta_ai(p["pytanie"])
    st.markdown(f'<div class="karta"><span class="kat">Przykładowa odpowiedź</span>'
                f'<p class="zasada">{p["wzor"]}</p></div>', unsafe_allow_html=True)
    posluchaj(p["wzor"])
    wersje = {"moją odpowiedź": q.r_tekst}
    if q.get("r_korekta") and not isinstance(q.r_korekta, str):
        wersje = {"poprawioną wersję": q.r_korekta.poprawiona, "naturalną wersję": q.r_korekta.naturalniej}
    for nazwa, tekst in wersje.items():
        if tekst.strip() and st.button(f"Zapisz {nazwa} do nauki", key=f"zap{q.r_nr}{nazwa}", width="stretch"):
            zapisz_moja(con, p["pytanie"], tekst)
            st.toast("Zapisano. Znajdziesz ją na początku zakładki Rozmowa.")
    if st.button("Następne pytanie", key="r_dalej", width="stretch"):
        q.r_nr += 1
        q.r_ocena = None
        st.rerun()


def rozmowa_z_ai() -> None:
    """Swobodna rozmowa: AI w roli rekrutera zadaje pytania i reaguje na odpowiedzi, na końcu ocena po polsku."""
    q = st.session_state
    klient = klient_ai()
    if "ai_historia" not in q:
        rola = st.selectbox("Stanowisko", ["Data analyst", "Data engineer", "Data scientist"], key="ai_rola")
        firma = st.selectbox("Firma", ["InPost", "Allegro", "a Polish e-commerce company"], key="ai_firma")
        st.caption("Odpowiadaj pełnymi zdaniami. Możesz dyktować (mikrofon na klawiaturze). Kliknij „Zakończ i oceń”, gdy skończysz.")
        if st.button("Zacznij rozmowę z rekruterem", key="ai_start", width="stretch"):
            q.ai_historia, q.ai_koniec = [], False
            with st.spinner("Rekruter dołącza..."):
                try:
                    powitanie = rekruter.odpowiedz([], rola, firma, poziom, klient)
                except Exception:
                    powitanie = "(Brak połączenia z AI. Sprawdź klucz API i spróbuj jeszcze raz.)"
                q.ai_historia.append({"role": "assistant", "content": powitanie})
            st.rerun()
        return

    for w in q.ai_historia:
        with st.chat_message("user" if w["role"] == "user" else "assistant"):
            st.markdown(w["content"] if w["content"] != rekruter.PROSBA_O_OCENE else "*Zakończ i oceń*")
    if q.ai_historia and q.ai_historia[-1]["role"] == "assistant" and not q.ai_historia[-1]["content"].startswith("("):
        posluchaj(q.ai_historia[-1]["content"])

    def dalej(tekst: str) -> None:
        q.ai_historia.append({"role": "user", "content": tekst})
        with st.spinner("Rekruter myśli..."):
            try:
                tekst_ai = rekruter.odpowiedz(q.ai_historia, q.ai_rola, q.ai_firma, poziom, klient)
            except Exception:
                tekst_ai = "(Brak połączenia z AI. Spróbuj jeszcze raz za chwilę.)"
        q.ai_historia.append({"role": "assistant", "content": tekst_ai})

    if not q.ai_koniec:
        tekst = st.chat_input("Twoja odpowiedź po angielsku")
        if tekst:
            zapisz_odpowiedz(con, "rozmowa_ai", "rozmowa_ai", True)
            dalej(tekst)
            st.rerun()
        if len(q.ai_historia) > 2 and st.button("Zakończ i oceń", key="ai_ocena", width="stretch"):
            q.ai_koniec = True
            dalej(rekruter.PROSBA_O_OCENE)
            st.rerun()
    if st.button("Nowa rozmowa z AI", key="ai_nowa", width="stretch"):
        del q.ai_historia
        st.rerun()


SCIEZKI = {"Angielski ogólny": "ogolny", "Angielski techniczny (dane, IT, praca)": "techniczny"}


def kurs() -> None:
    """Kurs w rozdziałach: każdy rozdział to temat ze słówkami, nauka fiszkami SM-2 i test na koniec."""
    q = st.session_state
    sciezka = SCIEZKI[st.radio("Ścieżka", list(SCIEZKI), key="sciezka", horizontal=True)]
    rozdzialy = wczytaj("rozdzialy")
    rozdzialy = rozdzialy[rozdzialy["sciezka"] == sciezka]
    wszystkie = wczytaj("slowka")  # w kursie wszystkie poziomy: rozdział ma słówka od łatwych do trudniejszych
    postep = postep_rozdzialow(wszystkie, karty).set_index("rozdzial")

    zaliczone = najlepsze(con, "rozdzial")

    def etykieta(r: str) -> str:
        w = rozdzialy.set_index("rozdzial").loc[r]
        p = postep.loc[r]
        procent = (p["opanowane"] + 0.5 * p["w_nauce"]) / p["slowka"]
        zal = "   (test zaliczony)" if zaliczone.get(r, 0) >= ZALICZENIE else ""
        return f"{w['tytul']}: {procent:.0%}{zal}"

    r = st.selectbox("Rozdział (możesz wrócić do każdego, także już zaliczonego)", rozdzialy["rozdzial"], key="rozdzial",
                     format_func=etykieta)
    info = rozdzialy.set_index("rozdzial").loc[r]
    p = postep.loc[r]
    st.markdown(f'<div class="kafle"><div><b>{p["opanowane"]}</b>opanowane</div><div><b>{p["w_nauce"]}</b>w nauce</div>'
                f'<div><b>{p["nowe"]}</b>nowe</div></div>', unsafe_allow_html=True)
    st.progress((p["opanowane"] + 0.5 * p["w_nauce"]) / p["slowka"], text=f'{info["opis"]} · poziom od {info["poziom"]}')

    slowka_r = wszystkie[wszystkie["rozdzial"] == r].sort_values("poziom", kind="stable")
    with st.expander(f"Lista słówek ({len(slowka_r)})"):
        wiersze = "".join(f"<tr><td><b>{w.slowo}</b><br><small>{w.przyklad}</small></td><td>{w.tlumaczenie}</td>"
                          f"<td>{w.poziom}</td></tr>" for w in slowka_r.itertuples())
        st.markdown(f'<table class="lista"><tr><th>słowo</th><th>znaczenie</th><th></th></tr>{wiersze}</table>',
                    unsafe_allow_html=True)

    with st.expander("Moje błędy w tym rozdziale"):
        bl_r = moje_bledy(con, dzis, 3650)
        bl_r = bl_r[bl_r["slowo"].isin(set(slowka_r["slowo"]))]
        lista_bledow(bl_r, w=f"bl_{r}")

    tryb = st.segmented_control("Co robisz", ["Ucz się", "Test rozdziału"], default="Ucz się", key="kurs_tryb",
                                label_visibility="collapsed")
    if tryb == "Test rozdziału":
        test_rozdzialu(r, slowka_r)
    else:
        talia("slowka", slowka_r, "slowo", "tlumaczenie", "slowo", "przyklad", prefiks="kurs_")


def test_rozdzialu(r: str, slowka_r) -> None:
    """10 losowych słówek z rozdziału PL → EN. Zaliczenie od 80%."""
    q = st.session_state
    if q.get("t_rozdzial") != r:
        q.t_rozdzial, q.t_nr, q.t_dobre, q.t_ostatnia, q.t_zapisany, q.t_hist = r, 0, 0, None, False, []
        q.t_pytania = losuj_pytania(slowka_r, "pl_en", 10, random.Random())
    if q.t_ostatnia:
        dobra, tekst = q.t_ostatnia
        st.markdown(f'<p class="{"wynik-ok" if dobra else "wynik-zle"}">{"Dobrze" if dobra else "Źle. Poprawnie"}: {tekst}</p>',
                    unsafe_allow_html=True)
    if q.t_nr >= len(q.t_pytania):
        wynik = q.t_dobre / len(q.t_pytania)
        if not q.t_zapisany:  # wynik testu trafia do historii raz
            zapisz_wynik(con, "rozdzial", r, q.t_dobre, len(q.t_pytania))
            zapisz_przebieg(con, "Test rozdziału", r, q.get("t_hist", []))
            q.t_zapisany = True
        st.markdown(f'<div class="karta"><span class="kat">Wynik testu</span><p class="pl">{q.t_dobre} / {len(q.t_pytania)}</p>'
                    f'<p class="ex">{"Rozdział zaliczony!" if wynik >= 0.8 else "Do zaliczenia potrzeba 80%. Poucz się jeszcze i spróbuj ponownie."}</p></div>',
                    unsafe_allow_html=True)
        if st.button("Jeszcze raz", key="t_znowu", width="stretch"):
            del q.t_rozdzial
            st.rerun()
        return
    p = q.t_pytania[q.t_nr]
    st.markdown(f'<div class="karta"><span class="kat">Test · {q.t_nr + 1} z {len(q.t_pytania)}</span>'
                f'<p class="pl">{p.tresc}</p></div>', unsafe_allow_html=True)
    with st.form(f"t{r}{q.t_nr}", clear_on_submit=True, border=False):
        odp = st.text_input("Po angielsku", autocomplete="off")
        if st.form_submit_button("Sprawdź", width="stretch"):
            dobra = sprawdz(odp, p.odpowiedz)
            q.t_dobre += dobra
            q.t_ostatnia = (dobra, f"{p.tresc} → {p.odpowiedz}")
            q.setdefault("t_hist", []).append({"rodzaj": "Słówko", "zadanie": p.tresc, "wpisane": odp, "dobra": dobra,
                                               "poprawnie": f"{p.tresc} → {p.odpowiedz}", "tlumaczenie": ""})
            zapisz_odpowiedz(con, p.odpowiedz, "test_rozdzialu", dobra)
            q.t_nr += 1
            st.rerun()


def litery_html(wpisane: str, wzor: str) -> str:
    klasy = {"ok": "", "zbedna": "zbedna", "brak": "brak"}
    return "".join(f'<span class="{klasy[s]}">{html.escape(z)}</span>' if s != "ok" else html.escape(z)
                   for z, s in litery(wpisane, wzor))


def pisownia() -> None:
    """Pisanie bez błędów: słowa ze słuchu (z powtórkami SM-2), reguły pisowni i pisanie całych zdań."""
    tryb = st.segmented_control("Ćwiczenie", ["Słowa ze słuchu", "Reguły", "Pisanie zdań"], default="Słowa ze słuchu",
                                key="pis_tryb", label_visibility="collapsed") or "Słowa ze słuchu"
    dane_pis = do_poziomu(wczytaj("pisownia"), poziom)
    st.caption("Tu każda litera się liczy: bez tolerancji literówek, wielkie litery też mają znaczenie.")
    if tryb == "Słowa ze słuchu":
        pisownia_slowa(dane_pis[dane_pis["typ"] == "slowo"])
    elif tryb == "Reguły":
        pisownia_reguly(dane_pis[dane_pis["typ"] == "reg"])
    else:
        pisanie_zdan()


def pisownia_slowa(df) -> None:
    q = st.session_state
    df = df.set_index("odpowiedz")
    stan = {s: replace(karty.get(f"pisownia:{s}", Karta(s)), slowo=s) for s in df.index}
    do_nauki = do_powtorki(list(stan.values()), dzis)
    zalegle = [k for k in do_nauki if k.termin is not None]
    if st.segmented_control("Widok", ["Nauka", "Przerobione"], default="Nauka", key="widok_pisownia",
                            label_visibility="collapsed") == "Przerobione":
        przerobione({f"pisownia:{s_}": (df.loc[s_, "tlumaczenie"], s_) for s_ in df.index}, "pisownia")
        return
    wolne = max(0, limit_dzialu("pisownia") - nowe_dzisiaj(con, "pisownia", dzis))
    kolejka = zalegle + [k for k in do_nauki if k.termin is None][:wolne]
    opanowane = sum(k.interwal >= 21 for k in stan.values())
    st.markdown(f'<div class="kafle"><div><b>{len(zalegle)}</b>do powtórki</div><div><b>{len(kolejka) - len(zalegle)}</b>nowe na dziś</div>'
                f'<div><b>{opanowane} / {len(df)}</b>opanowane</div></div>', unsafe_allow_html=True)
    if not kolejka and "ps_wynik" not in q:
        st.markdown("Na dziś wszystko. Możesz pisać dalej albo poćwiczyć reguły i pisanie zdań.")
        wiecej_na_dzis("pisownia")
        return

    if "ps_wynik" in q:  # po odpowiedzi: pokaż litery i regułę, dopiero potem następne słowo
        slowo, wpisane, dobra = q.ps_wynik
        w = df.loc[slowo]
        st.markdown(f'<div class="karta"><span class="kat">{"Dobrze" if dobra else "Twoja pisownia"}</span>'
                    f'<p class="zdanie">{litery_html(wpisane, slowo)}</p>'
                    f'<p class="en">{slowo}</p><p class="ex">{w["wskazowka"]}</p></div>', unsafe_allow_html=True)
        if st.button("Następne słowo", key="ps_dalej", width="stretch"):
            del q.ps_wynik
            st.rerun()
        return

    karta = sorted(kolejka, key=lambda k: (k.termin is None, k.termin or dzis))[0]
    w = df.loc[karta.slowo]
    st.markdown(f'<div class="karta"><span class="kat">Posłuchaj i napisz</span><p class="pl">{w["tlumaczenie"]}</p></div>',
                unsafe_allow_html=True)
    posluchaj(karta.slowo, 0.8)
    with st.form(f"ps_{karta.slowo}", clear_on_submit=True, border=False):
        wpisane = st.text_input("Napisz to słowo po angielsku", autocomplete="off")
        if st.form_submit_button("Sprawdź", width="stretch"):
            dobra = poprawnie(wpisane, karta.slowo)
            nowa = ocen(karta, 4 if dobra else 1, dzis)
            klucz = f"pisownia:{karta.slowo}"
            karty[klucz] = replace(nowa, slowo=klucz)
            zapisz_karte(con, karty[klucz])
            zapisz_odpowiedz(con, klucz, "pisownia", dobra)
            q.ps_wynik = (karta.slowo, wpisane, dobra)
            st.rerun()


def pisownia_reguly(df) -> None:
    q = st.session_state
    if "pr_wiersz" not in q:
        q.pr_wiersz, q.pr_wynik = df.sample(1).iloc[0].to_dict(), None
    w = q.pr_wiersz
    st.markdown(f'<div class="karta"><span class="kat">Połącz i napisz poprawnie</span><p class="pl">{w["zadanie"]}</p>'
                f'<p class="ex">{w["tlumaczenie"]}</p></div>', unsafe_allow_html=True)
    if q.pr_wynik is None:
        with st.form(f"pr_{w['zadanie']}", clear_on_submit=True, border=False):
            wpisane = st.text_input("Gotowe słowo", autocomplete="off")
            if st.form_submit_button("Sprawdź", width="stretch"):
                dobra = poprawnie(wpisane, w["odpowiedz"])
                zapisz_odpowiedz(con, f"pisownia_reg:{w['odpowiedz']}", "pisownia_reg", dobra)
                q.pr_wynik = (wpisane, dobra)
                st.rerun()
        return
    wpisane, dobra = q.pr_wynik
    st.markdown(f'<p class="{"wynik-ok" if dobra else "wynik-zle"}">{"Dobrze" if dobra else "Jeszcze nie"}</p>'
                f'<div class="karta"><p class="zdanie">{litery_html(wpisane, w["odpowiedz"])}</p>'
                f'<p class="en">{w["odpowiedz"]}</p><p class="ex">{w["wskazowka"]}</p></div>', unsafe_allow_html=True)
    if st.button("Następne", key="pr_dalej", width="stretch"):
        del q.pr_wiersz
        st.rerun()


def pisanie_zdan() -> None:
    """Tłumaczenie całego zdania na piśmie: tu ćwiczysz szyk, przedimki i końcówki, nie tylko pojedyncze słowa."""
    q = st.session_state
    if "pz_zdanie" not in q:
        q.pz_zdanie, q.pz_wynik = zdania.sample(1).iloc[0].to_dict(), None
    z = q.pz_zdanie
    st.markdown(f'<div class="karta"><span class="kat">Napisz po angielsku</span><p class="pl">{z["pl"]}</p></div>',
                unsafe_allow_html=True)
    if q.pz_wynik is None:
        with st.form(f"pz_{z['en']}", clear_on_submit=True, border=False):
            wpisane = st.text_area("Twoje zdanie", height=90)
            if st.form_submit_button("Sprawdź", width="stretch"):
                w = porownaj(wpisane, z["en"])
                zapisz_odpowiedz(con, f"pisanie:{z['en']}", "pisanie", w.trafnosc == 1.0)
                q.pz_wynik = (wpisane, w)
                st.rerun()
        return
    wpisane, w = q.pz_wynik
    slowa = " ".join(s if ok else f'<span class="zle">{s}</span>' for s, ok in w.slowa)
    st.markdown(f'<div class="karta"><span class="kat">Trafność {w.trafnosc:.0%}. Podkreślone słowa są źle albo ich brakuje</span>'
                f'<p class="zdanie">{slowa}</p><p class="ex">Ty: {html.escape(wpisane)}</p></div>', unsafe_allow_html=True)
    st.caption("Twoje zdanie może być dobre, nawet jeśli różni się od wzoru. Sprawdź je poniżej pod kątem gramatyki.")
    sprawdz_gramatyke(wpisane, f"pz_{z['en']}")
    if st.button("Następne zdanie", key="pz_dalej", width="stretch"):
        del q.pz_zdanie
        st.rerun()


def czytaj_na_glos() -> None:
    """Wymowa: czytasz zdanie na głos, rozpoznawanie mowy zapisuje, co usłyszało. Słowa, których nie zrozumiało, ćwicz."""
    q = st.session_state
    if "w_zdanie" not in q:
        pula = [(w.en, w.pl) for w in zdania.itertuples()] + [(w.przyklad, w.tlumaczenie) for w in slowka.itertuples() if w.przyklad]
        q.w_zdanie, q.w_wynik = random.choice(pula), None
        q.w_nr = q.get("w_nr", 0) + 1
    tekst, pl = q.w_zdanie
    st.markdown(f'<div class="karta"><span class="kat">Przeczytaj na głos</span><p class="zdanie">{tekst}</p>'
                f'<p class="ex">{pl}</p></div>', unsafe_allow_html=True)
    posluchaj(tekst)
    nagranie = mic_recorder("Czytaj (nagrywanie)", "Zakończ", just_once=True, format="wav", key=f"mic_w{q.w_nr}")
    if nagranie:
        with st.spinner("Słucham..."):
            rozpoznane = rozpoznaj(nagranie)
        if rozpoznane is None:
            st.markdown('<p class="wynik-zle">Nic nie usłyszałem. Mów wyraźnie, bliżej mikrofonu.</p>', unsafe_allow_html=True)
        else:
            w = ocen_wymowe(rozpoznane, tekst)
            q.w_wynik = (rozpoznane, w, slowa_na_minute(rozpoznane, sekundy(nagranie)))
            zapisz_odpowiedz(con, f"wymowa:{tekst}", "wymowa", w.trafnosc >= 0.9)
    if q.w_wynik:
        rozpoznane, w, tempo = q.w_wynik
        slowa = " ".join(s if ok else f'<span class="zle">{s}</span>' for s, ok in w.slowa)
        st.markdown(f'<div class="karta"><span class="kat">Zrozumiałem {w.trafnosc:.0%} słów, tempo {tempo} słów na minutę</span>'
                    f'<p class="zdanie">{slowa}</p><p class="ex">Usłyszałem: {html.escape(rozpoznane)}</p></div>',
                    unsafe_allow_html=True)
        if w.trafnosc < 1:
            st.caption("Podkreślone słowa posłuchaj jeszcze raz i powtórz kilka razy, potem przeczytaj całe zdanie ponownie.")
    if st.button("Następne zdanie", key="w_dalej", width="stretch"):
        del q.w_zdanie
        st.rerun()


def dyktando() -> None:
    """Słuchanie: zdanie czytane przez syntezator, zapisujesz co słyszysz, porównanie słowo po słowie."""
    q = st.session_state
    pula = [(w.en, w.pl) for w in zdania.itertuples()] + [(w.przyklad, f"Słówko: {w.slowo} = {w.tlumaczenie}") for w in slowka.itertuples() if w.przyklad]
    if "d_zdanie" not in q or q.get("d_poziom") != poziom:
        q.d_zdanie, q.d_wynik, q.d_poziom = random.choice(pula), None, poziom
        q.d_nr = q.get("d_nr", 0) + 1
    tekst, pl = q.d_zdanie

    st.markdown("Posłuchaj zdania (możesz kilka razy) i zapisz je po angielsku.")
    a, b = st.columns(2)
    with a:
        posluchaj(tekst, 0.9)
    with b:
        posluchaj(tekst, 0.65, "Wolniej")

    if q.d_wynik is None:
        with st.form(f"d{q.d_nr}", clear_on_submit=True, border=False):
            wpisane = st.text_input("Co słyszysz?", autocomplete="off")
            if st.form_submit_button("Sprawdź", width="stretch"):
                q.d_wynik = porownaj(wpisane, tekst)
                zapisz_odpowiedz(con, f"dyktando:{tekst}", "dyktando", q.d_wynik.trafnosc >= 0.9)
                st.rerun()
        return

    w = q.d_wynik
    slowa = " ".join(s if ok else f'<span class="zle">{s}</span>' for s, ok in w.slowa)
    st.markdown(f'<div class="karta"><span class="kat">Trafność {w.trafnosc:.0%}</span>'
                f'<p class="zdanie">{slowa}</p><p class="ex">{pl}</p></div>', unsafe_allow_html=True)
    if st.button("Następne zdanie", key="d_dalej", width="stretch"):
        del q.d_zdanie
        st.rerun()


def czytanie() -> None:
    """Teksty z życia i z pracy: czytasz (albo słuchasz), odpowiadasz na pytania, wynik trafia do historii."""
    q = st.session_state
    teksty = teksty_dla_poziomu(wczytaj_teksty(), poziom)
    najlepsze_cz = najlepsze(con, "czytanie")

    def etykieta(i: int) -> str:
        t = teksty[i]
        wynik = najlepsze_cz.get(t["id"])
        dopisek = "C1, dla chętnych" if t["poziom"] == "C1" else t["poziom"]
        return f'{t["tytul"]} ({dopisek})' + ("" if wynik is None else f"   najlepiej {wynik:.0%}")

    i = st.selectbox("Tekst", range(len(teksty)), format_func=etykieta, key="tekst")
    t = teksty[i]
    st.markdown(f'<article class="tekst"><h3>{t["tytul"]}</h3>{podswietl(t["tekst"], t["slowniczek"])}</article>',
                unsafe_allow_html=True)
    posluchaj(t["tekst"].replace("\n\n", " "))
    if t.get("tekst_pl"):
        with st.expander("Tłumaczenie tekstu (zajrzyj po przeczytaniu)"):
            st.markdown("".join(f'<p class="tlumaczenie">{html.escape(a)}</p>' for a in t["tekst_pl"].split("\n\n")),
                        unsafe_allow_html=True)
    st.caption("Zaznaczone słowa są w słowniczku. Na komputerze najedź na nie, żeby zobaczyć tłumaczenie.")
    with st.expander("Słowniczek"):
        st.markdown("".join(f"**{en}**: {pl}  \n" for en, pl in t["slowniczek"]))

    st.markdown("#### Czy wszystko zrozumiałeś?")
    klucz = f"cz_{t['id']}"
    wybrane = [st.radio(p["pytanie"], range(len(p["odpowiedzi"])), index=None, key=f"{klucz}_{n}",
                        format_func=lambda k, p=p: p["odpowiedzi"][k]) for n, p in enumerate(t["pytania"])]
    if st.button("Sprawdź odpowiedzi", key=f"{klucz}_sprawdz", width="stretch"):
        dobre = oceniaj(wybrane, t["pytania"])
        zapisz_wynik(con, "czytanie", t["id"], dobre, len(t["pytania"]))
        q[f"{klucz}_wynik"] = dobre
    if f"{klucz}_wynik" in q:
        dobre = q[f"{klucz}_wynik"]
        klasa = "wynik-ok" if dobre == len(t["pytania"]) else "wynik-zle"
        st.markdown(f'<p class="{klasa}">{dobre} z {len(t["pytania"])} dobrze</p>', unsafe_allow_html=True)
        for p, w in zip(t["pytania"], wybrane):
            if w != p["poprawna"]:
                st.markdown(f'{p["pytanie"]}  \nPoprawnie: **{p["odpowiedzi"][p["poprawna"]]}**')


def zrozum_ze_sluchu() -> None:
    """Ten sam tekst co w Czytaniu, ale zakryty: słuchasz, odpowiadasz, a tekst widać dopiero po sprawdzeniu."""
    q = st.session_state
    teksty = teksty_dla_poziomu(wczytaj_teksty(), poziom)
    wyniki_sl = najlepsze(con, "sluchanie")
    i = st.selectbox("Nagranie", range(len(teksty)), key="zs_tekst", filter_mode=None,
                     format_func=lambda i: f'{teksty[i]["tytul"]} ({teksty[i]["poziom"]})'
                     + (f'   najlepiej {wyniki_sl[teksty[i]["id"]]:.0%}' if teksty[i]["id"] in wyniki_sl else ""))
    t = teksty[i]
    klucz = f"zs_{t['id']}"
    st.caption("Najpierw przeczytaj pytania, potem posłuchaj całości. Trudny fragment możesz puścić osobno i wolniej.")
    with st.container(key="zs_odsluch", horizontal=True):
        posluchaj(t["tekst"].replace("\n\n", " "), etykieta="Całość")
        for n, akapit in enumerate(t["tekst"].split("\n\n"), 1):
            posluchaj(akapit, 0.75, f"Część {n}, wolniej")
    wybrane = [st.radio(p["pytanie"], range(len(p["odpowiedzi"])), index=None, key=f"{klucz}_{n}",
                        format_func=lambda k, p=p: p["odpowiedzi"][k]) for n, p in enumerate(t["pytania"])]
    if st.button("Sprawdź i pokaż tekst", key=f"{klucz}_sprawdz", type="primary", width="stretch", disabled=None in wybrane):
        q[f"{klucz}_wynik"] = oceniaj(wybrane, t["pytania"])
        zapisz_wynik(con, "sluchanie", t["id"], q[f"{klucz}_wynik"], len(t["pytania"]))
    if f"{klucz}_wynik" not in q:
        return
    dobre = q[f"{klucz}_wynik"]
    st.markdown(f'<p class="{"wynik-ok" if dobre == len(t["pytania"]) else "wynik-zle"}">{dobre} z {len(t["pytania"])} dobrze</p>',
                unsafe_allow_html=True)
    for p, w in zip(t["pytania"], wybrane):
        if w != p["poprawna"]:
            st.markdown(f'{p["pytanie"]}  \nPoprawnie: **{p["odpowiedzi"][p["poprawna"]]}**')
    st.markdown(f'<article class="tekst"><h3>{t["tytul"]}</h3>{podswietl(t["tekst"], t["slowniczek"])}</article>', unsafe_allow_html=True)
    st.caption("Posłuchaj jeszcze raz, patrząc na tekst: wyłapiesz słowa, które wcześniej się zlały.")


def nowy_dialog(d: dict, tryb: str) -> None:
    st.session_state.dl = {"d": d, "tryb": tryb, "nr": 0, "dobre": 0, "wybrana": None, "xp": None, "ziarno": random.randrange(10**6)}


@st.fragment
def dialogi() -> None:
    q = st.session_state
    if "dl" not in q:
        nazwa = st.segmented_control("Tryb", list(dl.TRYBY), default=list(dl.TRYBY)[0], key="dl_tryb", label_visibility="collapsed")
        tryb = dl.TRYBY.get(nazwa, "dialog")
        st.caption("Widzisz po polsku, co chcesz powiedzieć, i piszesz to po angielsku. Najlepiej po dialogu z wyborem odpowiedzi."
                   if tryb == "dialog_pisanie" else "Trzy odpowiedzi do wyboru, po każdej wyjaśnienie.")
        wyniki_dl = najlepsze(con, tryb)
        for d in dl.dla_poziomu(poziom):
            wynik = f', najlepiej {wyniki_dl[d["id"]]:.0%}' if d["id"] in wyniki_dl else ""
            with st.container(key=f'dl_karta_{d["id"]}', horizontal=True, vertical_alignment="center"):
                st.markdown(f'**{d["tytul"]}**  \n{d["poziom"]}, rozmówca: {d["rozmowca"].lower()}{wynik}', width="stretch")
                st.button("Zacznij", key=f'dl_start_{d["id"]}', on_click=nowy_dialog, args=(d, tryb), width="content")
        return
    s = q.dl
    d, ile = s["d"], len(s["d"]["kwestie"])
    with st.container(key="dl_gora", horizontal=True, vertical_alignment="center"):
        st.progress(s["nr"] / ile, text=d["tytul"], width="stretch")
        st.button("Zakończ", key="dl_koniec", on_click=q.pop, args=("dl", None), width="content")

    def dymek(kto: str, en: str, pl: str = "", moj: bool = False) -> None:
        tl = f'<p class="tlumaczenie">{html.escape(pl)}</p>' if pl else ""
        st.markdown(f'<div class="dymek{" moj" if moj else ""}"><span class="kat">{html.escape(kto)}</span>'
                    f'<p class="kwestia">{html.escape(en)}</p>{tl}</div>', unsafe_allow_html=True)

    for k in d["kwestie"][: s["nr"]]:  # dotychczasowa rozmowa, z najlepszymi odpowiedziami
        dymek(d["rozmowca"], k["en"])
        dymek("Ty", k["dobra"], moj=True)
    if s["nr"] >= ile:
        if s["xp"] is None:  # raz, także gdy ekran się odświeży
            s["xp"] = s["dobre"] * dl.XP_ZA_DOBRA + dl.XP_ZA_DIALOG
            zapisz_xp(con, "dialog", s["xp"])
            zapisz_wynik(con, s["tryb"], d["id"], s["dobre"], ile)
        st.markdown(f'<div class="karta"><span class="kat">Koniec rozmowy</span><p class="pl">{s["dobre"]} / {ile}</p>'
                    f'<p class="ex">+{s["xp"]} XP. Teraz przeczytaj cały dialog na głos, najlepiej dwa razy.</p></div>', unsafe_allow_html=True)
        st.button("Wróć do listy", key="dl_lista", type="primary", width="stretch", on_click=q.pop, args=("dl", None))
        return

    k = d["kwestie"][s["nr"]]
    dymek(d["rozmowca"], k["en"], k["pl"] if s["wybrana"] else "")
    posluchaj(k["en"])
    if s["tryb"] == "dialog_pisanie":
        dialog_z_pamieci(s, k)
        return
    if s["wybrana"]:
        dobra = s["wybrana"] == k["dobra"]
        czemu = next((z["czemu"] for z in k["zle"] if z["en"] == s["wybrana"]), "")
        pokaz_odpowiedz({"dobra": dobra, "tekst": k["dobra"], "wpisane": s["wybrana"], "tl": k["dobra_pl"], "dlaczego": czemu})
        posluchaj(k["dobra"])
        with st.expander("Dlaczego nie pozostałe?"):
            for z in k["zle"]:
                st.markdown(f'*{z["en"]}*  \n{z["czemu"]}')
        st.button("Dalej", key="dl_dalej", type="primary", width="stretch", shortcut="Enter",
                  on_click=lambda: s.update(nr=s["nr"] + 1, wybrana=None))
        return

    def wybierz(o: str) -> None:
        s["wybrana"] = o
        s["dobre"] += o == k["dobra"]
        zapisz_odpowiedz(con, f'dialog:{k["en"]} → {k["dobra"]}', "dialog", o == k["dobra"])

    st.caption("Co odpowiesz? Wybierz zdanie, które brzmi najlepiej.")
    for i, o in enumerate(dl.odpowiedzi(k, random.Random(s["ziarno"] + s["nr"])), 1):
        st.button(o, key=f'dl_o_{s["nr"]}_{i}', width="stretch", shortcut=str(i), on_click=wybierz, args=(o,))


def dialog_z_pamieci(s: dict, k: dict) -> None:
    """Piszę swoją kwestię sam. Inna, ale poprawna wersja też się liczy, więc o tym decyduję ja, a nie porównanie ze wzorem."""
    q = st.session_state

    def dalej(dobra: bool) -> None:
        zapisz_odpowiedz(con, f'dialog:{k["en"]} → {k["dobra"]}', "dialog", dobra)
        s.update(nr=s["nr"] + 1, wybrana=None, dobre=s["dobre"] + dobra)

    if s["wybrana"]:
        nie_wiem = s["wybrana"] == dl.NIE_WIEM
        stan, slowa = dl.ocen_wlasna(s["wybrana"], k["dobra"])
        if stan == "dobrze" or nie_wiem:
            pokaz_odpowiedz({"dobra": not nie_wiem, "tekst": k["dobra"], "wpisane": "", "tl": k["dobra_pl"], "dlaczego": ""})
        else:
            wzor, reszta = "", k["dobra"]
            for w, ok in slowa:  # z oryginalną interpunkcją
                przed, _, reszta = reszta.partition(w)
                wzor += html.escape(przed) + (html.escape(w) if ok else f'<b class="tu">{html.escape(w)}</b>')
            wzor += html.escape(reszta)
            tytul = "Blisko, sprawdź podkreślone" if stan == "blisko" else "Porównaj ze wzorem"
            st.markdown(f'<div class="odp-prawie"><p class="tytul">{tytul}</p><p>Ty: {html.escape(s["wybrana"])}</p>'
                        f'<p class="dobra">{wzor}</p><p class="tlumaczenie">{html.escape(k["dobra_pl"])}</p></div>', unsafe_allow_html=True)
        posluchaj(k["dobra"])
        if stan == "dobrze" or nie_wiem:
            st.button("Dalej", key="dl_dalej", type="primary", width="stretch", shortcut="Enter", on_click=dalej, args=(not nie_wiem,))
        else:
            st.button("Do powtórki", key="dl_dalej", type="primary", width="stretch", shortcut="Enter", on_click=dalej, args=(False,))
            st.button("Moja wersja też jest poprawna", key="dl_tez", width="stretch", on_click=dalej, args=(True,))
        return

    klucz = f'dl_p_{s["ziarno"]}_{s["nr"]}'

    def wpisano(nie_wiem: bool = False) -> None:
        s["wybrana"] = dl.NIE_WIEM if nie_wiem else q.get(klucz, "").strip() or None

    st.markdown(f'<div class="karta"><span class="kat">Powiedz po angielsku</span><p class="zdanie">{html.escape(k["dobra_pl"])}</p></div>',
                unsafe_allow_html=True)
    with st.form(f"f_{klucz}", border=False):
        st.text_input("Twoja kwestia", key=klucz, autocomplete="off")
        st.form_submit_button("Sprawdź", width="stretch", on_click=wpisano)
        st.form_submit_button("Nie wiem", type="tertiary", width="stretch", on_click=wpisano, args=(True,))


def egzamin() -> None:
    """Egzamin poziomu: 20 zadań z całego poziomu, zaliczenie od 80%, historia wyników."""
    q = st.session_state
    if "e_zadania" not in q:
        st.markdown(f"20 zadań ze wszystkiego na poziomie **{poziom}**: słówka, gramatyka i słowa w zdaniu. "
                    f"Zaliczenie od {ZALICZENIE:.0%}. Rób go po przejściu kilku rozdziałów, np. raz w miesiącu.")
        if st.button(f"Zacznij egzamin {poziom}", key="e_start", width="stretch"):
            q.e_zadania = uloz_egzamin(bank_slowek, gramatyka, random.Random())
            q.e_nr, q.e_dobre, q.e_bledy, q.e_poziom = 0, 0, [], poziom
            st.rerun()
    elif q.e_nr >= len(q.e_zadania):
        wynik = q.e_dobre / len(q.e_zadania)
        st.markdown(f'<div class="karta"><span class="kat">Egzamin {q.e_poziom}</span>'
                    f'<p class="pl">{q.e_dobre} / {len(q.e_zadania)}</p><p class="ex">'
                    f'{"Zaliczony. Możesz przejść na wyższy poziom." if wynik >= ZALICZENIE else "Jeszcze nie. Powtórz błędy poniżej i spróbuj za kilka dni."}</p></div>',
                    unsafe_allow_html=True)
        st.markdown("".join(
            f'<div class="przeglad zle"><span>{html.escape(z.tresc)}</span>'
            f'<span>Twoja: <span class="ty-zle">{html.escape(odp or "(pusto)")}</span> · poprawnie: '
            f'<span class="ty-dobrze">{html.escape(z.odpowiedz)}</span></span></div>' for z, odp in q.e_bledy),
            unsafe_allow_html=True)
        if st.button("Zamknij", key="e_koniec", width="stretch"):
            del q.e_zadania
            st.rerun()
    else:
        z = q.e_zadania[q.e_nr]
        st.progress(q.e_nr / len(q.e_zadania), text=f"Zadanie {q.e_nr + 1} z {len(q.e_zadania)}")
        st.markdown(f'<div class="karta"><p class="pl">{z.tresc}</p>'
                    + (f'<p class="ex">{z.podpowiedz}</p>' if z.podpowiedz else "") + "</div>", unsafe_allow_html=True)
        with st.form(f"e{q.e_nr}", clear_on_submit=True, border=False):
            odp = st.text_input("Odpowiedź po angielsku", autocomplete="off")
            if st.form_submit_button("Dalej", width="stretch"):
                dobra = sprawdz(odp, z.odpowiedz, literowki=z.literowki)
                q.e_dobre += dobra
                if not dobra:
                    q.e_bledy.append((z, odp))
                q.e_nr += 1
                if q.e_nr >= len(q.e_zadania):
                    zapisz_wynik(con, "egzamin", q.e_poziom, q.e_dobre, len(q.e_zadania))
                st.rerun()

    w = wyniki(con)
    if len(w):
        st.markdown("#### Historia testów")
        nazwy = {"rozdzial": "Test rozdziału", "egzamin": "Egzamin", "czytanie": "Czytanie"}
        wiersze = "".join(f"<tr><td>{r.czas:%d.%m.%Y}</td><td>{nazwy.get(r.rodzaj, r.rodzaj)} {r.zakres}</td>"
                          f"<td class='prawo'>{r.dobre}/{r.wszystkie}</td></tr>" for r in w.head(30).itertuples())
        st.markdown(f'<table class="lista"><tr><th>dzień</th><th>co</th><th class="prawo">wynik</th></tr>{wiersze}</table>',
                    unsafe_allow_html=True)


def podsumowanie_tygodnia() -> None:
    """Co poszło lepiej, co kuleje i co z tym zrobić: ostatnie 7 dni na tle poprzednich 7."""
    t = tydzien(con, dzis)
    if not t["dzialy"]:
        return
    st.markdown("#### Ostatnie 7 dni")
    st.markdown(f'Odpowiedzi: **{t["odpowiedzi"]}**, w poprzednich 7 dniach {t["poprzednio"]}.')
    wiersze = ""
    for dzial, (teraz, wtedy) in sorted(t["dzialy"].items(), key=lambda x: x[1][0]):
        r = None if wtedy is None else round(teraz * 100) - round(wtedy * 100)
        zmiana = "pierwszy pomiar" if r is None else "bez zmian" if r == 0 else f"{r:+d} pkt proc.".replace("-", "−")
        wiersze += (f'<tr><td>{dzial}</td><td class="prawo">{teraz * 100:.0f} %</td><td class="prawo">{zmiana}</td></tr>')
    st.markdown(f'<table class="lista"><tr><th>dział</th><th class="prawo">dobrze</th><th class="prawo">zmiana</th></tr>{wiersze}</table>',
                unsafe_allow_html=True)
    slaby = t["najslabszy"]
    st.button(f"Poćwicz najsłabszy dział: {slaby}", key="tydz_slaby", type="primary", width="stretch", on_click=idz_do, args=(slaby,))


def postepy(p: dict) -> None:
    cel = st.session_state.cel_dzienny
    skut = "–" if p["skutecznosc_7d"] is None else f'{p["skutecznosc_7d"]:.0%}'
    opanowane = sum(1 for k, v in karty.items() if ":" not in k and v.interwal >= 21)
    st.markdown(f'<div class="kafle"><div><b>{p["seria"]}</b>dni z rzędu</div>'
                f'<div><b>{p["dzis"]} / {cel}</b>odpowiedzi dziś</div>'
                f'<div><b>{skut}</b>dobrych (7 dni)</div></div>', unsafe_allow_html=True)
    st.progress(min(1.0, p["dzis"] / cel), text="Cel na dziś osiągnięty!" if p["dzis"] >= cel else "Cel dzienny")
    st.markdown(f"Opanowane słówka: **{opanowane}** z {len(wszystkie_slowka)}")

    podsumowanie_tygodnia()

    d = dzienne(con, dzis, 30)
    d["dzien"] = d["dzien"].astype(str)
    wykres = alt.Chart(d).mark_bar(color=m["seria"], cornerRadiusEnd=2, size=7).encode(
        x=alt.X("dzien:T", title=None, axis=alt.Axis(format="%d.%m", labelColor=m["przygaszony"], grid=False)),
        y=alt.Y("odpowiedzi:Q", title="odpowiedzi", axis=alt.Axis(labelColor=m["przygaszony"],
                titleColor=m["przygaszony"], gridColor=m["linia"])),
        tooltip=[alt.Tooltip("dzien:T", title="dzień", format="%d.%m.%Y"),
                 alt.Tooltip("odpowiedzi:Q"), alt.Tooltip("dobre:Q")],
    ).properties(height=220, title=alt.Title("Ostatnie 30 dni", color=m["tekst"], anchor="start")
    ).configure_view(stroke=None).configure(background="transparent")
    st.altair_chart(wykres, width="stretch")

    h_poz = testy_poziomujace(con)
    if len(h_poz):
        st.altair_chart(wykres_poziomu(h_poz, 180), width="stretch")
        st.caption(f"Ostatni test poziomujący: {h_poz.iloc[-1]['poziom']}. Kolejny w sekcji Testy → Test poziomujący, raz w miesiącu.")

    s = slabe(con, 15)
    if len(s):
        st.markdown("**Słowa, które sprawiają najwięcej problemów**")
        s = s.merge(wszystkie_slowka[["slowo", "tlumaczenie"]], on="slowo", how="left")
        wiersze = "".join(f"<tr><td>{w.slowo}</td><td>{w.tlumaczenie}</td><td class='prawo'>{w.bledy} / {w.proby}</td></tr>"
                          for w in s.itertuples())
        st.markdown(f'<table class="lista"><tr><th>słowo</th><th>znaczenie</th><th class="prawo">błędy</th></tr>'
                    f'{wiersze}</table>', unsafe_allow_html=True)
        st.caption("Poćwicz je w zakładce Quiz → „Moje słabe słowa”.")

    st.markdown("**Ustawienia**")
    st.slider("Domyślnie nowych dziennie (każdy dział ma też własny limit u siebie)", 0, 30, key="limit_nowych")
    st.slider("Cel dzienny (liczba odpowiedzi)", 10, 200, step=10, key="cel_dzienny")


_p = podsumowanie(con, dzis)


ETYKIETY_ZADAN = {"slowko": "Słówko: napisz po angielsku", "gramatyka": "Gramatyka", "zdanie": "Powiedz po angielsku na głos",
                  "slowotworstwo": "Słowotwórstwo: utwórz słowo od podanego (jak w B2 First)", "phrasal": "Phrasal verb: wpisz w odpowiedniej formie",
                  "slowko_en": "Słówko: napisz po polsku"}
DLUGOSCI = {"15 zadań": 1, "30 zadań": 2, "45 zadań": 3}
DOMYSLNA_DLUGOSC = "30 zadań"


def zacznij_lekcje() -> None:
    """Układa i otwiera lekcję dnia (callback: także z planu i z ekranu końcowego)."""
    q = st.session_state
    lekcje, xp = liczba_lekcji(con), suma_xp(con)
    q.l_zadania = uloz_lekcje(slowka, gramatyka, zdania, karty, dzis, wyniki_gramatyki(con), random.Random(),
                              rodziny=rodziny, phrasal=phrasale, poziom=poziom,
                              mnoznik=DLUGOSCI[q.get("l_dlugosc_wybrana", DOMYSLNA_DLUGOSC)])
    czysta_lekcja()
    opanowane = sum(1 for k, v in karty.items() if ":" not in k and v.interwal >= 21)
    q.l_odznaki_przed = {o.nazwa for o in odznaki(_p["seria"], opanowane, xp, lekcje) if o.zdobyta}
    idz_do("Dziś")


def czysta_lekcja() -> None:
    st.session_state.update(l_nr=0, l_krok=0, l_dobre=0, l_ostatnia=None, l_czeka=False, l_odkryte=False,
                            l_xp=None, l_hist=[], l_poprawki=[], l_pokazane=set(),
                            l_nowe={z.temat for z in st.session_state.l_zadania if z.rodzaj in ("slowko", "slowko_en")
                                    and karty.get(z.temat, Karta(z.temat)).termin is None})


def zamknij_lekcje() -> None:
    for k in ("l_zadania", "l_ostatnia", "l_hist", "l_poprawki"):
        st.session_state.pop(k, None)


def ekran_dzis() -> None:
    """Start: jeden następny krok, plan dnia z ptaszkami, cel, ścieżka; punkty i odznaki na dole."""
    q = st.session_state
    if "l_zadania" in q:
        lekcja_dnia()
        return
    kroki = kroki_na_dzis()
    zostalo = [k for k in kroki if not k["zrobiony"]]
    with st.container(key="nastepny"):
        if zostalo:
            k = zostalo[0]
            st.markdown(f'<p class="nast-maly">Następny krok, {len(kroki) - len(zostalo) + 1} z {len(kroki)}</p>'
                        f'<p class="nast-tytul">{html.escape(k["tytul"])}</p><p class="nast-maly">{html.escape(k["opis"])}</p>',
                        unsafe_allow_html=True)
            st.button("Zacznij", key="l_start", type="primary", width="stretch", on_click=k["akcja"], args=k["args"])
        else:
            st.markdown('<p class="nast-maly">Plan na dziś</p><p class="nast-tytul">Wszystko zrobione</p>'
                        '<p class="nast-maly">Jeśli masz jeszcze siłę, zrób dodatkową lekcję.</p>', unsafe_allow_html=True)
            st.button("Jeszcze jedna lekcja dnia", key="l_start", type="primary", width="stretch", on_click=zacznij_lekcje)

    st.markdown("#### Na dziś")
    for n, k in enumerate(kroki):
        with st.container(key=f"krok_{'zrobiony' if k['zrobiony'] else 'czeka'}_{n}"):
            st.button(k["tytul"], key=f"plan_{n}", width="stretch", on_click=k["akcja"], args=k["args"],
                      icon=":material/check_circle:" if k["zrobiony"] else ":material/radio_button_unchecked:")

    # raz w tygodniu, dla chętnych: poza planem, bo na co dzień powtarzam tylko to, co było źle
    ostatni = ostatni_sprawdzian(con)
    if (ostatni is None or (dzis - ostatni).days >= 7) and len(do_sprawdzenia(con, list(slowka["slowo"]), dzis)) == 5:
        st.button("Sprawdź 5 dawno nauczonych słówek (minuta, raz w tygodniu)", key="spr_start", width="stretch",
                  on_click=zacznij_sprawdzian)

    def zapamietaj_dlugosc() -> None:
        q.l_dlugosc_wybrana = q.l_dlugosc or DOMYSLNA_DLUGOSC

    st.segmented_control("Długość lekcji dnia", list(DLUGOSCI), default=q.get("l_dlugosc_wybrana", DOMYSLNA_DLUGOSC),
                         key="l_dlugosc", on_change=zapamietaj_dlugosc)
    cel = q.cel_dzienny
    st.progress(min(1.0, _p["dzis"] / cel), text=f'Cel na dziś: {_p["dzis"]} z {cel} odpowiedzi, seria {_p["seria"]} dni')

    sciezka_podrecznika()
    zrobione_lekcje()

    xp, lekcje = suma_xp(con), liczba_lekcji(con)
    lvl, w_poziomie, potrzeba = poziom_gracza(xp)
    opanowane = sum(1 for k, v in karty.items() if ":" not in k and v.interwal >= 21)
    lista = odznaki(_p["seria"], opanowane, xp, lekcje)
    with st.expander(f"Punkty i odznaki: poziom {lvl}, {sum(o.zdobyta for o in lista)} z {len(lista)} odznak"):
        st.progress(w_poziomie / potrzeba, text=f"Do poziomu {lvl + 1}: {w_poziomie} / {potrzeba} XP, dziś +{xp_dnia(con, dzis)}")
        st.markdown('<div class="odznaki">' + "".join(
            f'<span class="odznaka{" ma" if o.zdobyta else ""}" title="{html.escape(o.opis)}">{html.escape(o.nazwa)}</span>'
            for o in lista) + "</div>", unsafe_allow_html=True)


def kroki_na_dzis() -> list[dict]:
    """Plan dnia: co zrobić, czy już zrobione i co otwiera kliknięcie."""
    h = testy_poziomujace(con)
    ostatni = h["czas"].iloc[-1].date() if len(h) else None
    zrobione = zrobione_dzis(con, dzis)
    lekcja_n, napis = nastepna_na_sciezce()
    kroki = []
    for sekcja_k, opis in plan_dnia(dzis, test_na_czas=not tp.czy_pora(ostatni, dzis) or "Test poziomujący" in zrobione):
        tytul, akcja, args = sekcja_k, idz_do, (sekcja_k,)
        if sekcja_k == "Dziś":
            tytul, akcja, args = "Lekcja dnia", zacznij_lekcje, ()
        elif sekcja_k == "Podręcznik":
            tytul, akcja, args = napis, otworz_podrecznik, (lekcja_n,)
        kroki.append({"tytul": tytul, "opis": opis, "zrobiony": sekcja_k in zrobione, "akcja": akcja, "args": args})
    # po lekcji dnia: krótka poprawa tego, co było źle; przy kilku błędach nie zawracam głowy
    if "Moje błędy" in zrobione or len(zadania_z_bledow()) >= 5:
        kroki.insert(next(i for i, k in enumerate(kroki) if k["tytul"] == "Lekcja dnia") + 1,
                     {"tytul": "Popraw swoje błędy", "opis": "Do 10 zadań z tego, co ostatnio było źle, ze wszystkich działów.",
                      "zrobiony": "Moje błędy" in zrobione, "akcja": popraw_bledy, "args": ()})
    # przed umówioną rozmową zamiast umiejętności dnia temat z planu przygotowań, i to na początku
    if (u := umowiona_rozmowa(con)) and (k := krok_do_rozmowy(dzis, u[0], u[1])):
        zostalo = (u[1] - dzis).days
        kiedy = {0: "Rozmowa dziś", 1: "Rozmowa jutro"}.get(zostalo, f"Rozmowa za {zostalo} dni")
        kroki[-1] = {"tytul": k.tytul, "opis": f"{kiedy}{f' ({u[2]})' if u[2] else ''}. {k.opis}",
                     "zrobiony": k.sekcja in zrobione, "akcja": idz_do, "args": (k.sekcja,)}
        kroki.insert(0, kroki.pop())
    return kroki


def opis_bledu(klucz: str) -> tuple[str, str, str, str]:
    """(rodzaj, poprawnie, znaczenie, tłumaczenie/przykład) dla klucza z tabeli odpowiedzi."""
    rodzaj, _, reszta = klucz.partition(":") if ":" in klucz else ("", "", klucz)
    if rodzaj == "phrasal":
        w = wszystkie_phrasal.set_index("czasownik")
        if reszta in w.index:
            x = w.loc[reszta]
            return ("Phrasal verb", x["wzor"], x["znaczenie"], x["zdanie"].replace("____", x["odpowiedz"].split("/")[0])
                    + f' ({x.get("zdanie_pl", "")})')
    if rodzaj == "slowotw":
        w = wszystkie_rodziny.set_index("haslo")
        if reszta in w.index:
            x = w.loc[reszta]
            return ("Słowotwórstwo", f'{reszta} → {x["odpowiedz"]}', x["znaczenie"],
                    x["zdanie"].replace("____", x["odpowiedz"].split("/")[0]) + f' ({x.get("zdanie_pl", "")})')
    if rodzaj == "gramatyka":
        return ("Gramatyka", reszta, "temat do powtórki: otwórz Gramatykę i wybierz ten temat", "")
    if rodzaj == "":
        w = wszystkie_slowka.set_index("slowo")
        if reszta in w.index:
            x = w.loc[reszta]
            return ("Słówko", reszta, x["tlumaczenie"], przyklad_z_tlumaczeniem(x["przyklad"], x.get("przyklad_pl")))
    if rodzaj == "trening":
        return ("Trening", reszta, *tr.znajdz(reszta, wczytaj("zdania")))
    nazwy = {"zdania": "Zdanie", "rozmowa": "Rozmowa", "pisownia_reg": "Pisownia", "pisanie": "Pisanie zdań",
             "wymowa": "Wymowa", "dyktando": "Dyktando", "dialog": "Dialog"}
    return (nazwy.get(rodzaj, rodzaj.capitalize() or "Inne"), reszta, "", "")


def lista_bledow(b, tylko_slowa: set | None = None, w: str = "bledy") -> None:
    """Błędy jako karty: czerwone jeszcze do poprawy, zielone już poprawione (ostatnio dobrze); przy każdej ptaszek."""
    sekcja = w
    if not len(b):
        st.markdown("Brak błędów. Tak trzymaj!")
    for w in b.itertuples():
        if tylko_slowa is not None and w.slowo not in tylko_slowa:
            continue
        rodzaj, poprawnie, znaczenie, dodatek = opis_bledu(w.slowo)
        klasa = "ok" if w.poprawione else "zle"
        stan = "już poprawione" if w.poprawione else "do poprawy"
        wiersz_z_ptaszkiem(w.slowo, bool(w.poprawione), sekcja,
                           f'<div class="przeglad {klasa}"><span class="rodz">{html.escape(rodzaj)} · błędy: {w.bledy} · {stan}</span>'
                           f'<span class="pop">{html.escape(str(poprawnie))}</span>'
                           + (f'<span>{html.escape(str(znaczenie))}</span>' if znaczenie else "")
                           + (f'<span class="tl">{html.escape(str(dodatek))}</span>' if dodatek else "") + "</div>")


def moje_bledy_ekran() -> None:
    dni = st.segmented_control("Okres", [7, 30, 90, 365], default=30, key="bl_dni",
                               format_func=lambda d: f"{d} dni" if d < 365 else "rok") or 30
    b = moje_bledy(con, dzis, dni)
    if not len(b):
        st.markdown("W tym okresie nie ma błędów. Zrób lekcję dnia albo test rozdziału.")
        return
    do_poprawy = int((~b["poprawione"]).sum())
    st.markdown(f'<div class="kafle"><div><b>{do_poprawy}</b>do poprawy</div>'
                f'<div><b>{len(b) - do_poprawy}</b>już poprawione</div></div>', unsafe_allow_html=True)
    if n := len(zadania_z_bledow()):
        st.button(f"Popraw błędy: {n} {odmien(n, 'zadanie', 'zadania', 'zadań')}", key="bl_popraw", type="primary", width="stretch",
                  on_click=popraw_bledy)
    rodzaje = sorted({opis_bledu(k)[0] for k in b["slowo"]})
    wybor = st.pills("Rodzaj", rodzaje, selection_mode="multi", key="bl_rodzaje", label_visibility="collapsed")
    if wybor:
        b = b[[opis_bledu(k)[0] in wybor for k in b["slowo"]]]
    if st.toggle("Pokaż tylko te do poprawy", value=True, key="bl_tylko"):
        b = b[~b["poprawione"]]
    st.caption("Słówka, phrasal verbs i słowotwórstwo z błędami wracają same w powtórkach (lekcja dnia, fiszki).")
    lista_bledow(b)
    st.caption("Ptaszek „Pamiętam” usuwa błąd z tej listy i przenosi słowo do nauczonych. "
               "Jeśli później znów się pomylisz, wróci tu sam.")


def menu_glowne() -> None:
    """Wszystkie działy na jednym ekranie; w każdym jego sekcje z opisem."""
    st.markdown("#### Wszystkie działy")
    for grupa_m, sekcje_m in GRUPY.items():
        with st.container(key=f"dzial_{do_adresu(sekcje_m[0])}"):
            st.markdown(f'<p class="dzial-tytul">{html.escape(grupa_m)}</p>'
                        f'<p class="dzial-opis">{html.escape(OPISY_GRUP[grupa_m])}</p>', unsafe_allow_html=True)
            kolumny = st.columns(2, gap="small")
            for i, s_m in enumerate(sekcje_m):
                with kolumny[i % 2]:
                    st.button(s_m, key=f"menu_do_{do_adresu(s_m)}", width="stretch", on_click=idz_do, args=(s_m,),
                              icon=":material/chevron_right:", icon_position="right")
                    st.markdown(f'<p class="sekcja-opis">{html.escape(OPISY[s_m])}</p>', unsafe_allow_html=True)


def otworz_podrecznik(lekcja: str) -> None:
    q = st.session_state
    q.pd_wybor = lekcja
    q.pop("pd_stan", None)
    idz_do("Podręcznik")


def postep_sciezki() -> tuple:
    """(lekcje, zrobione, otwarte, następna): zrobiona lekcja otwiera kolejną bez progu, lekcja dnia też."""
    lekcje = pd_.wczytaj_lekcje()
    zrobione = pd_.zrobione(najlepsze(con, "podrecznik"), lekcje, najlepsze(con, "rozdzial"))
    return lekcje, zrobione, pd_.dostepne(lekcje, zrobione, liczba_lekcji(con)), pd_.nastepna(lekcje, zrobione)


def nastepna_na_sciezce() -> tuple[str, str]:
    """(id, napis na przycisk) dla pierwszej niezrobionej lekcji ścieżki."""
    lekcje, _, _, lekcja = postep_sciezki()
    nr = list(lekcje["lekcja"]).index(lekcja) + 1
    return lekcja, f"Lekcja {nr} ze ścieżki: {lekcje.set_index('lekcja').loc[lekcja, 'tytul']}"


def sciezka_podrecznika() -> None:
    """Mapa postępu jak w Duolingo: kliknij kółko, żeby zobaczyć lekcję, ostatnie podejście i powtórzyć albo iść dalej."""
    q = st.session_state
    lekcje, ukonczone, otwarte, nastepna = postep_sciezki()
    info = lekcje.set_index("lekcja")
    ids = list(lekcje["lekcja"])
    punkty = pd_.mapa(lekcje, ukonczone, otwarte, nastepna)
    st.markdown(f"#### Twoja ścieżka · {len(ukonczone)} z {len(punkty)} lekcji")
    st.caption("Kliknij kółko, żeby zobaczyć lekcję i swoje ostatnie odpowiedzi, powtórzyć ją albo przejść dalej. "
               "Każda zrobiona lekcja, także lekcja dnia, otwiera kolejną. Powtarzasz tylko, jeśli chcesz.")
    okno = pd_.okno(punkty, przed=2, po=4)
    st.markdown("<style>" + "".join(f'.st-key-pkt_{p["lekcja"]} {{ padding-left: calc(({p["przesuniecie"]} + 2) * 1.5rem); }}'
                                    for p in okno) + "</style>", unsafe_allow_html=True)

    def wybierz(lekcja: str) -> None:
        q.sc_wybor = None if q.get("sc_wybor") == lekcja else lekcja

    lekcja_n, napis = nastepna_na_sciezce()
    st.button(napis, key="l_mapa", width="stretch", on_click=otworz_podrecznik, args=(lekcja_n,))

    with st.container(key="sciezka_klik"):
        for p in okno:
            if p["nowy_poziom"]:
                st.markdown(f'<div class="sciezka"><div class="etap-poziomu">Poziom {p["poziom"]}</div></div>',
                            unsafe_allow_html=True)
            with st.container(key=f"pkt_{p['lekcja']}", horizontal=True, vertical_alignment="center"):
                with st.container(key=f"stan_{p['stan']}_{p['lekcja']}", width="content"):
                    st.button("✓" if p["stan"] == "zaliczona" else str(p["nr"]), key=f"kolko_{p['lekcja']}",
                              on_click=wybierz, args=(p["lekcja"],))
                st.markdown(f'<span class="podpis-{p["stan"]}">{html.escape(p["tytul"])}</span>', unsafe_allow_html=True)
            if q.get("sc_wybor") == p["lekcja"]:
                panel_lekcji(p, info, ids, otworz_podrecznik)



def panel_lekcji(p: dict, info, ids: list[str], otworz) -> None:
    """Po kliknięciu kółka: stan lekcji, ostatnie podejście z odpowiedziami i przyciski powtórz / dalej."""
    lekcja = p["lekcja"]
    w = info.loc[lekcja]
    opis = {"zaliczona": "Zrobiona", "nastepna": "Do zrobienia teraz", "otwarta": "Otwarta",
            "zamknieta": "Zamknięta: otworzy się po zrobieniu kolejnej lekcji"}[p["stan"]]
    with st.container(border=True):
        st.markdown(f"**{p['nr']}. {html.escape(w['tytul'])}** · {opis}")
        ostatnie = [x for x in przebiegi(con, 500)
                    if (x["rodzaj"] == "Podręcznik" and x["nazwa"] == w["tytul"])
                    or (w["rodzaj"] == "slownictwo" and x["rodzaj"] == "Test rozdziału" and x["nazwa"] == w["zakres"])]
        if ostatnie:
            o = ostatnie[0]
            st.caption(f'Ostatnie podejście: {o["czas"]:%d.%m %H:%M}, {o["dobre"]} z {o["wszystkie"]} dobrze.')
            przeglad_lekcji(o["zadania"])
        elif p["stan"] == "zaliczona":
            st.caption("Ta lekcja była zrobiona, zanim aplikacja zaczęła zapisywać odpowiedzi. Powtórz ją, a następnym razem zobaczysz je tutaj.")
        if p["stan"] != "zamknieta":
            a, b = st.columns(2)
            a.button("Powtórz lekcję" if p["stan"] == "zaliczona" else "Otwórz lekcję", key=f"pl_otworz_{lekcja}",
                     width="stretch", type="primary", on_click=otworz, args=(lekcja,))
            i = ids.index(lekcja)
            if p["stan"] == "zaliczona" and i + 1 < len(ids):
                b.button(f"Dalej: {info.loc[ids[i + 1], 'tytul']}", key=f"pl_dalej_{lekcja}", width="stretch",
                         on_click=otworz, args=(ids[i + 1],))


def dlaczego(z) -> str:
    """Krótka zasada po błędzie: reguła z gramatyki, afiksu albo znaczenie phrasal verba."""
    if z.rodzaj == "gramatyka" and z.temat in tematy.index:
        return str(tematy.loc[z.temat, "zasada"])
    if z.rodzaj == "slowotworstwo":
        w = wszystkie_rodziny[(wszystkie_rodziny["haslo"] == z.podpowiedz) & (wszystkie_rodziny["odpowiedz"] == z.odpowiedz)]
        regula = sl.zasada(z.odpowiedz, w.iloc[0]["czesc"], afiksy) if len(w) else None
        return f'{regula["afiks"]}: {regula["zasada"]}' if regula else ""
    if z.rodzaj == "phrasal" and z.przyklad:
        return f"{z.przyklad}: {z.podpowiedz}"
    return ""


def pokaz_odpowiedz(o: dict, dopisek: str = "") -> None:
    """Dobra odpowiedź: jedna linijka. Zła: moja wersja, poprawna, tłumaczenie i dlaczego."""
    tl = f'<p class="tlumaczenie">{html.escape(o["tl"])}</p>' if o["tl"] else ""
    if o["dobra"]:
        st.markdown(f'<div class="odp-ok"><p class="wynik-ok">Dobrze: {html.escape(o["tekst"])}</p>{tl}</div>', unsafe_allow_html=True)
        return
    moja = f'<p>Ty: <span class="moja">{html.escape(o["wpisane"])}</span></p>' if o["wpisane"] else ""
    czemu = " ".join(t for t in (o["dlaczego"], dopisek) if t)
    st.markdown(f'<div class="odp-zle"><p class="tytul">Jeszcze nie</p>{moja}<p class="dobra">{html.escape(o["tekst"])}</p>{tl}'
                + (f'<p class="czemu">{html.escape(czemu)}</p>' if czemu else "") + "</div>", unsafe_allow_html=True)


def sprawdz_z_lekcji(z: Zadanie, odp: str, zapis: bool) -> tuple[bool, str]:
    """(czy dobrze, pełna poprawna odpowiedź). zapis=False przy poprawkach na końcu: karta zostaje do powtórki jutro."""
    luka = z.tresc.replace("____", z.odpowiedz.split("/")[0].strip())
    if z.rodzaj == "slowko_en":  # wystarczy jedno z polskich znaczeń (oddzielone przecinkiem lub ukośnikiem)
        dobra = ocen_tekst(odp, z.odpowiedz, "polski") == "dobrze"
        if zapis:
            zapisz_odpowiedz(con, z.temat, "en_pl", dobra)
        return dobra, f"{z.tresc} → {z.odpowiedz}"
    if z.rodzaj == "slowko":  # słówka z lekcji to te same karty SM-2 co w fiszkach
        dobra = ocen_tekst(odp, z.odpowiedz) == "dobrze"
        if zapis:
            karty[z.odpowiedz] = ocen(karty.get(z.odpowiedz, Karta(z.odpowiedz)), 4 if dobra else 1, dzis)
            zapisz_karte(con, karty[z.odpowiedz])
            zapisz_odpowiedz(con, z.odpowiedz, "fiszki", dobra, 4 if dobra else 1)
        return dobra, f"{z.tresc} → {z.odpowiedz}"
    if z.rodzaj == "slowotworstwo":  # ta sama karta SM-2 co w sekcji Słowotwórstwo
        dobra = sl.sprawdz(odp, z.odpowiedz)
        if zapis:
            ocen_slowotworstwo(z.podpowiedz, dobra)
        return dobra, luka
    if z.rodzaj == "phrasal":  # ta sama karta SM-2 co w sekcji Phrasal verbs
        dobra = pv.sprawdz(odp, z.odpowiedz)
        if zapis:
            ocen_karte_modulu(pv.PREFIKS + z.temat, "phrasal", dobra)
        return dobra, luka
    dobra = sprawdz(odp, z.odpowiedz, literowki=False)
    if zapis:
        zapisz_odpowiedz(con, f"gramatyka:{z.temat}", "gramatyka", dobra)
    return dobra, luka


def poznaj_slowka(nowe: list[Zadanie]) -> None:
    """Nowe słówka najpierw do obejrzenia i posłuchania (i zapisania w zeszycie), dopiero potem pytania."""
    st.markdown("#### Nowe słówka")
    st.caption("Przeczytaj, posłuchaj i powtórz na głos. Za chwilę lekcja o nie zapyta.")
    for z in nowe:
        en, pl = (z.odpowiedz, z.tresc) if z.rodzaj == "slowko" else (z.tresc, z.odpowiedz)
        with st.container(key=f"nowe_{abs(hash(en))}", horizontal=True, vertical_alignment="center"):
            st.markdown(f'<div class="przeglad nowe"><span class="pop">{html.escape(en)}</span><span>{html.escape(pl)}</span>'
                        f'<span class="tl">{html.escape(z.tlumaczenie)}</span></div>', unsafe_allow_html=True, width="stretch")
            posluchaj(en)
    st.button("Znam już, pytaj", key="l_poznane", type="primary", width="stretch", shortcut="Enter",
              on_click=st.session_state.l_pokazane.update, args=({z.temat for z in nowe},))


@st.fragment
def lekcja_dnia() -> None:
    """Jedno zadanie na ekranie. Fragment i callbacki: po odpowiedzi odświeża się tylko zadanie, i tylko raz."""
    q = st.session_state
    if q.pop("l_wyjscie", False):
        st.rerun(scope="app")
    zadania, poprawki = q.l_zadania, q.l_poprawki
    glowna = q.l_nr < len(zadania)  # potem poprawki: błędne zadania aż do dobrej odpowiedzi

    def wyjdz() -> None:
        zamknij_lekcje()
        q.l_wyjscie = True

    def dalej() -> None:
        q.l_czeka, q.l_ostatnia = False, None

    if not glowna and not poprawki and not q.l_czeka:
        if q.l_ostatnia:
            pokaz_odpowiedz(q.l_ostatnia)
        koniec_lekcji()
        return

    with st.container(key="lekcja_gora", horizontal=True, vertical_alignment="center"):
        zrobione = q.l_nr
        st.progress(min(1.0, zrobione / len(zadania)),
                    text=f"Zadanie {min(zrobione + (not q.l_czeka), len(zadania))} z {len(zadania)}" if glowna or not poprawki
                    else f"Poprawki: zostało {len(poprawki)}", width="stretch")
        st.button("Zakończ", key="l_wyjdz", on_click=wyjdz, width="content")

    if q.l_ostatnia:
        pokaz_odpowiedz(q.l_ostatnia, "To zadanie wróci na końcu lekcji.")
    if q.l_czeka:
        st.button("Dalej", key="l_dalej", type="primary", width="stretch", shortcut="Enter", on_click=dalej)
        return

    nr = q.l_nr if glowna else poprawki[0]
    z = zadania[nr]
    if glowna and (nowe := do_poznania(zadania, nr, q.l_nowe, q.l_pokazane)):
        poznaj_slowka(nowe)
        return
    etykieta = ETYKIETY_ZADAN[z.rodzaj] + (f": {z.temat}" if z.rodzaj == "gramatyka" else "")
    podpowiedz = f'<p class="ex">{html.escape(z.podpowiedz)}</p>' if z.podpowiedz and z.rodzaj == "gramatyka" else ""
    if z.rodzaj == "phrasal":
        tresc = zdanie_phrasal(z.tresc, z.podpowiedz)
    elif z.rodzaj == "slowotworstwo":
        tresc = zdanie_z_luka(z.tresc, z.podpowiedz)
    elif z.rodzaj == "gramatyka":
        tresc = f'<p class="zdanie">{html.escape(z.tresc)}</p>'
    else:
        tresc = f'<p class="pl">{html.escape(z.tresc)}</p>'

    def odpowiedziano(dobra: bool, tekst: str, wpisane: str) -> None:
        q.l_ostatnia = {"dobra": dobra, "tekst": tekst, "wpisane": wpisane, "tl": z.tlumaczenie,
                        "dlaczego": "" if dobra else dlaczego(z)}
        q.l_czeka, q.l_odkryte = not dobra, False
        q.l_poprawki = kolejka_poprawek(poprawki, nr, dobra)
        q.l_krok += 1
        if glowna:  # do wyniku i historii liczy się tylko pierwsza próba
            q.l_dobre += dobra
            q.l_nr += 1
            q.l_hist.append({"rodzaj": ETYKIETY_ZADAN[z.rodzaj].split(":")[0], "zadanie": z.tresc, "wpisane": wpisane,
                             "poprawnie": tekst, "dobra": dobra, "tlumaczenie": z.tlumaczenie, "z": asdict(z)})

    def wpisano(nie_wiem: bool = False) -> None:
        odp = "" if nie_wiem else q.get(f"l_odp{q.l_krok}", "").strip()
        if not odp and not nie_wiem:
            return  # przypadkowy Enter w pustym polu to nie błąd
        if z.rodzaj != "slowko_en" and czy_literowka(odp, z.odpowiedz, "slowko" if z.rodzaj == "slowko" else "forma"):
            return
        dobra, tekst = sprawdz_z_lekcji(z, odp, zapis=glowna)
        odpowiedziano(dobra, tekst, odp)

    def ocenil_sie(ok: bool) -> None:
        if glowna:
            zapisz_odpowiedz(con, f"zdania:{z.odpowiedz}", "lekcja_zdania", ok)
        odpowiedziano(ok, z.odpowiedz, "")

    def odkryj() -> None:
        q.l_odkryte = True

    with st.container(key="zadanie"):
        st.markdown(f'<div class="karta"><span class="kat">{html.escape(etykieta)}</span>{tresc}{podpowiedz}</div>', unsafe_allow_html=True)
        if z.rodzaj == "zdanie":  # mówienie: najpierw na głos, potem wzór i uczciwa samoocena
            if not q.l_odkryte:
                st.caption("Powiedz zdanie na głos, dopiero potem sprawdź wzór.")
                st.button("Pokaż wzór", key="l_pokaz", type="primary", width="stretch", shortcut="Space", on_click=odkryj)
                return
            st.markdown(f'<div class="karta"><p class="en">{html.escape(z.odpowiedz)}</p></div>', unsafe_allow_html=True)
            posluchaj(z.odpowiedz)
            a, b = st.columns(2)
            a.button("Powiedziałem dobrze", key="l_ocena_dobrze", width="stretch", shortcut="1", on_click=ocenil_sie, args=(True,))
            b.button("Jeszcze nie", key="l_ocena_zle", width="stretch", shortcut="2", on_click=ocenil_sie, args=(False,))
            return
        pokaz_literowke()
        with st.form(f"l{q.l_krok}", border=False):
            st.text_input("Twoja odpowiedź", autocomplete="off", key=f"l_odp{q.l_krok}")
            st.form_submit_button("Sprawdź", width="stretch", on_click=wpisano)
            st.form_submit_button("Nie wiem", width="stretch", type="tertiary", on_click=wpisano, args=(True,))


def koniec_lekcji() -> None:
    q = st.session_state
    if q.l_xp is None:  # XP zapisujemy raz, także gdy strona się odświeży
        q.l_xp = xp_za_lekcje(q.l_dobre, len(q.l_zadania))
        zapisz_xp(con, "lekcja", q.l_xp)
        zapisz_przebieg(con, "Lekcja dnia", f"{len(q.l_zadania)} zadań", q.l_hist)
    opanowane = sum(1 for k, v in karty.items() if ":" not in k and v.interwal >= 21)
    nowe = [o for o in odznaki(podsumowanie(con, dzis)["seria"], opanowane, suma_xp(con), liczba_lekcji(con))
            if o.zdobyta and o.nazwa not in q.l_odznaki_przed]
    bez_bledu = q.l_dobre == len(q.l_zadania)
    st.markdown(f'<div class="karta"><span class="kat">Lekcja ukończona</span><p class="pl">+{q.l_xp} XP</p>'
                f'<p class="ex">{q.l_dobre} z {len(q.l_zadania)} dobrze za pierwszym razem'
                f'{". Bez błędu, podwójna premia!" if bez_bledu else ". Błędne słówka wrócą jutro w powtórkach."}</p></div>',
                unsafe_allow_html=True)
    if nowe:
        st.markdown("Nowe odznaki: " + "".join(f'<span class="odznaka ma">{html.escape(o.nazwa)}</span> ' for o in nowe),
                    unsafe_allow_html=True)
    lekcja_n, napis = nastepna_na_sciezce()

    # callbacki działają we fragmencie, więc prosimy o odświeżenie całej strony (l_wyjscie)
    def na_sciezke() -> None:
        zamknij_lekcje()
        otworz_podrecznik(lekcja_n)
        q.l_wyjscie = True

    def jeszcze_jedna() -> None:
        zacznij_lekcje()
        q.l_wyjscie = True

    def wroc() -> None:
        zamknij_lekcje()
        q.l_wyjscie = True

    st.button(napis, key="l_na_sciezke", type="primary", width="stretch", on_click=na_sciezke)
    a, b = st.columns(2)
    a.button("Jeszcze jedna lekcja dnia", key="l_nastepna", width="stretch", on_click=jeszcze_jedna)
    b.button("Wróć do ekranu Dziś", key="l_koniec", width="stretch", on_click=wroc)
    przeglad_lekcji(q.l_hist)


def zrobione_lekcje() -> None:
    """Zrobione lekcje dnia, lekcje Podręcznika i testy rozdziałów: można wejść i zobaczyć, co się uzupełniało."""
    lista = przebiegi(con)
    with st.expander(f"Zrobione lekcje i testy ({len(lista)})"):
        if not lista:
            st.markdown("Tu pojawi się każda zrobiona lekcja i test, z Twoimi odpowiedziami.")
            return
        i = st.selectbox("Którą otworzyć", range(len(lista)), key="zrobione_wybor",
                         format_func=lambda i: f'{lista[i]["czas"]:%d.%m %H:%M} · {lista[i]["rodzaj"]}: {lista[i]["nazwa"]}'
                                               f' · {lista[i]["dobre"]}/{lista[i]["wszystkie"]}')
        wybrana = lista[i]["zadania"]
        if lista[i]["rodzaj"] == "Lekcja dnia" and wybrana and all("z" in h for h in wybrana):
            def powtorz() -> None:
                q = st.session_state
                q.l_zadania = [Zadanie(**h["z"]) for h in wybrana]
                czysta_lekcja()
                q.l_odznaki_przed = {o.nazwa for o in odznaki(0, 0, 0, 0)}  # bez nowych odznak za powtórkę
            st.button("Powtórz tę lekcję (te same zadania)", key="zrobione_powtorz", type="primary", width="stretch",
                      on_click=powtorz)
        elif lista[i]["rodzaj"] == "Lekcja dnia":
            st.caption("Tę lekcję zapisano przed dodaniem powtórek: obejrzysz odpowiedzi, ale powtórzyć się jej nie da.")
        przeglad_lekcji(wybrana)


def przeglad_lekcji(hist: list[dict]) -> None:
    """Przegląd po lekcji: każde zadanie z moją odpowiedzią; błędy na czerwono i na górze, żeby od razu je widzieć."""
    if not hist:
        return
    bledy = [h for h in hist if not h["dobra"]]
    st.markdown(f"#### Przegląd lekcji · {len(bledy)} do poprawy" if bledy else "#### Przegląd lekcji · wszystko dobrze")
    wiersze = []
    for h in bledy + [h for h in hist if h["dobra"]]:
        klasa = "ok" if h["dobra"] else "zle"
        twoja = (f'<span class="twoja">Twoja odpowiedź: {html.escape(h["wpisane"] or "(pusto)")}</span>'
                 if not h["dobra"] else "")
        tl = f'<span class="tl">{html.escape(h["tlumaczenie"])}</span>' if h["tlumaczenie"] else ""
        wiersze.append(f'<div class="przeglad {klasa}"><span class="rodz">{html.escape(h["rodzaj"])}</span>'
                       f'<span class="pop">{html.escape(h["poprawnie"])}</span>{twoja}{tl}</div>')
    st.markdown("".join(wiersze), unsafe_allow_html=True)


def ocen_karte_modulu(klucz: str, tryb: str, dobra: bool) -> None:
    """Karta SM-2 modułu (słowotwórstwo, phrasal verbs): dobra odpowiedź to ocena 4, zła to 1."""
    nowa = ocen(karty.get(klucz, Karta(klucz)), 4 if dobra else 1, dzis)
    karty[klucz] = replace(nowa, slowo=klucz)
    zapisz_karte(con, karty[klucz])
    zapisz_odpowiedz(con, klucz, tryb, dobra)


def ocen_slowotworstwo(haslo: str, dobra: bool) -> None:
    ocen_karte_modulu(sl.PREFIKS + haslo, "slowotworstwo", dobra)


def zdanie_z_luka(zdanie: str, haslo: str, wpisane: str | None = None) -> str:
    """Zdanie jak w arkuszu B2 First: słowo-klucz wielkimi literami (nad zdaniem, wygodniej na telefonie) i luka."""
    srodek = f'<span class="luka">{html.escape(wpisane) if wpisane else "&nbsp;" * 8}</span>'
    przed, _, po = zdanie.partition("____")
    return (f'<span class="klucz">{html.escape(haslo)}</span>'
            f'<p class="zdanie">{html.escape(przed)}{srodek}{html.escape(po)}</p>')


def tlumaczenie_zdania(w: dict) -> str:
    """Polskie tłumaczenie całego zdania (kolumna zdanie_pl), pokazywane po odpowiedzi, dobrej czy złej."""
    tl = w.get("zdanie_pl")
    return f'<p class="tlumaczenie">{html.escape(tl)}</p>' if isinstance(tl, str) and tl else ""


def wyjasnienie_slowotworstwa(w: dict) -> str:
    """Po odpowiedzi: cała rodzina słów, reguła afiksu i porada, po czym poznać potrzebną część mowy."""
    f = sl.formy(w)
    rodzina = " · ".join(f'<b>{sl.NAZWY[c]}</b>: {html.escape(", ".join(f[c]))}' for c in sl.CZESCI if f[c])
    z = sl.zasada(w["odpowiedz"], w["czesc"], afiksy)
    regula = (f'<p class="ex"><b>{html.escape(z["afiks"])}</b> · {html.escape(z["tworzy"])}. {html.escape(z["zasada"])}</p>'
              if z else '<p class="ex">Bez typowej końcówki: tę formę zapamiętaj w całości.</p>')
    return (f'{tlumaczenie_zdania(w)}<p class="ex">{html.escape(w["haslo"].lower())}: {html.escape(w["znaczenie"])}</p><p class="ex">{rodzina}</p>'
            f'{regula}<p class="ex">{html.escape(sl.PORADY[w["czesc"]])}</p>')


def slowotworstwo() -> None:
    """Słowotwórstwo jak w B2 First Part 3: powtórki SM-2, test 8 luk, rodziny słów i zasady."""
    tryb = st.segmented_control("Ćwiczenie", ["Powtórki", "Przerobione", "Test jak B2 First", "Rodziny słów", "Zasady"],
                                default="Powtórki", key="sl_tryb", label_visibility="collapsed") or "Powtórki"
    if tryb == "Przerobione":
        def rodzina_tekst(w: dict) -> str:
            f = sl.formy(w)
            return "; ".join(f'{sl.NAZWY[c]}: {", ".join(f[c])}' for c in sl.CZESCI if f[c])
        st.caption("Przy każdym haśle cała rodzina słów, żeby przy okazji utrwalać też pozostałe formy.")
        przerobione({sl.PREFIKS + w["haslo"]: (f'{w["haslo"]} ({w["znaczenie"]}) · {rodzina_tekst(w)}',
                                               f'{w["zdanie"].replace("____", w["odpowiedz"].split("/")[0])}')
                     for w in rodziny.to_dict("records")}, "slowotworstwo")
    elif tryb == "Powtórki":
        slowotworstwo_powtorki()
    elif tryb == "Test jak B2 First":
        slowotworstwo_test()
    elif tryb == "Rodziny słów":
        slowotworstwo_rodziny()
    else:
        slowotworstwo_zasady()


def slowotworstwo_powtorki() -> None:
    q = st.session_state
    df = rodziny.set_index("haslo", drop=False)
    wolne = max(0, limit_dzialu("slowotworstwo") - nowe_dzisiaj(con, "slowotworstwo", dzis))
    na_dzis = sl.kolejka(rodziny, karty, dzis, wolne)
    zalegle = sum(1 for h in na_dzis if sl.PREFIKS + h in karty)
    st.markdown(f'<div class="kafle"><div><b>{zalegle}</b>do powtórki</div><div><b>{len(na_dzis) - zalegle}</b>nowe na dziś</div>'
                f'<div><b>{sl.opanowane(rodziny, karty)} / {len(rodziny)}</b>opanowane</div></div>', unsafe_allow_html=True)
    st.caption("Od słowa zapisanego wielkimi literami utwórz formę, która pasuje do luki. Pisownia się liczy.")

    if "sl_wynik" in q:  # po odpowiedzi: wyjaśnienie, potem następne
        haslo, wpisane, dobra = q.sl_wynik
        if haslo not in df.index:  # zmiana poziomu na niższy w trakcie
            del q.sl_wynik
            st.rerun()
        w = df.loc[haslo].to_dict()
        wzor = w["odpowiedz"].split("/")[0]
        twoja = "" if dobra or not wpisane.strip() else f' (Ty: {litery_html(wpisane.strip().lower(), wzor)})'
        st.markdown(f'<p class="{"wynik-ok" if dobra else "wynik-zle"}">{"Dobrze" if dobra else "Poprawnie: " + html.escape(w["odpowiedz"])}{twoja}</p>'
                    f'<div class="karta"><span class="kat">{sl.NAZWY[w["czesc"]]}</span>'
                    f'{zdanie_z_luka(w["zdanie"], w["haslo"], w["odpowiedz"].split("/")[0])}'
                    f'{wyjasnienie_slowotworstwa(w)}</div>', unsafe_allow_html=True)
        if st.button("Następne", key="sl_dalej", width="stretch"):
            del q.sl_wynik
            st.rerun()
        return
    if not na_dzis:
        st.markdown("Na dziś wszystko. Możesz uczyć się dalej, zrobić test jak w B2 First albo przejrzeć rodziny słów.")
        wiecej_na_dzis("slowotworstwo")
        return

    w = df.loc[na_dzis[0]].to_dict()
    st.markdown(f'<div class="karta"><span class="kat">Słowotwórstwo · {w["poziom"]}</span>'
                f'{zdanie_z_luka(w["zdanie"], w["haslo"])}</div>', unsafe_allow_html=True)
    pokaz_literowke()
    with st.form(f"sl_{w['haslo']}", clear_on_submit=True, border=False):
        odp = st.text_input("Słowo w luce", autocomplete="off")
        if st.form_submit_button("Sprawdź", width="stretch"):
            if czy_literowka(odp, w["odpowiedz"], "forma"):
                st.rerun()
            dobra = sl.sprawdz(odp, w["odpowiedz"])
            ocen_slowotworstwo(w["haslo"], dobra)
            q.sl_wynik = (w["haslo"], odp, dobra)
            st.rerun()


def slowotworstwo_test() -> None:
    q = st.session_state
    if "sl_test" not in q or q.get("sl_test_poziom") != poziom:
        q.sl_test, q.sl_test_poziom, q.sl_odp = sl.zestaw(rodziny, 8, random.Random()), poziom, None
    zestaw = q.sl_test
    st.caption("Jak w B2 First, Use of English Part 3: 8 zdań, w każdym utwórz słowo od podanego. "
               "Na egzaminie jeden punkt za każdą lukę, pisownia musi być poprawna.")
    if q.sl_odp is None:
        with st.form("sl_test_form", border=False):
            odp = []
            for i, w in enumerate(zestaw, 1):
                st.markdown(f'<div class="karta"><span class="kat">{i}</span>{zdanie_z_luka(w["zdanie"], w["haslo"])}</div>',
                            unsafe_allow_html=True)
                odp.append(st.text_input(f"Luka {i}", key=f"sl_t{i}", autocomplete="off", label_visibility="collapsed",
                                         placeholder=f"Luka {i}"))
            if st.form_submit_button("Sprawdź test", width="stretch"):
                q.sl_odp = odp
                dobre = sum(sl.sprawdz(o, w["odpowiedz"]) for o, w in zip(odp, zestaw))
                zapisz_wynik(con, "slowotworstwo", "B2 First Part 3", dobre, len(zestaw))
                st.rerun()
        return

    dobre = sum(sl.sprawdz(o, w["odpowiedz"]) for o, w in zip(q.sl_odp, zestaw))
    st.markdown(f'<div class="kafle"><div><b>{dobre} / {len(zestaw)}</b>punktów</div>'
                f'<div><b>{round(100 * dobre / len(zestaw))}%</b>wynik</div></div>', unsafe_allow_html=True)
    for i, (o, w) in enumerate(zip(q.sl_odp, zestaw), 1):
        ok = sl.sprawdz(o, w["odpowiedz"])
        st.markdown(f'<div class="karta"><span class="kat">{i} · {"dobrze" if ok else "źle"}</span>'
                    f'{zdanie_z_luka(w["zdanie"], w["haslo"], w["odpowiedz"].split("/")[0])}'
                    f'{"" if ok else f"<p class=wynik-zle>Twoja odpowiedź: {html.escape(o or chr(8212))}</p>"}'
                    f'{tlumaczenie_zdania(w) if ok else wyjasnienie_slowotworstwa(w)}</div>', unsafe_allow_html=True)
    if st.button("Nowy zestaw", key="sl_nowy", width="stretch"):
        for k in ("sl_test", "sl_odp"):
            q.pop(k, None)
        st.rerun()


def slowotworstwo_rodziny() -> None:
    q = st.session_state
    szukaj = st.text_input("Szukaj słowa (po angielsku albo po polsku)", key="sl_szukaj", autocomplete="off").strip().lower()
    df = rodziny
    if szukaj:
        df = df[df.apply(lambda w: szukaj in " ".join(str(v) for v in w.values).lower(), axis=1)]
    ile = q.setdefault("sl_ile", 30)
    st.caption(f"Rodziny słów na poziomie do {poziom}: {len(df)}. Ukośnik oddziela kilka form tej samej części mowy.")
    # karty zamiast st.dataframe: tabela ma swój kolor (czarna w jasnym motywie) i na telefonie trzeba ją przewijać w bok
    karty_html = []
    for w in df.head(ile).to_dict("records"):
        f = sl.formy(w)
        formy_html = "<br>".join(f'<b>{sl.NAZWY[c]}</b>: {html.escape(", ".join(f[c]))}' for c in sl.CZESCI if f[c])
        karty_html.append(f'<div class="karta"><span class="kat">{w["poziom"]} · {html.escape(w["znaczenie"])}</span>'
                          f'<p class="en">{html.escape(w["haslo"].lower())}</p><p class="ex">{formy_html}</p></div>')
    st.markdown("".join(karty_html), unsafe_allow_html=True)
    if len(df) > ile and st.button(f"Pokaż więcej ({len(df) - ile})", key="sl_wiecej", width="stretch"):
        q.sl_ile = ile + 30
        st.rerun()


def slowotworstwo_zasady() -> None:
    st.caption("Przedrostek (na początku) zmienia znaczenie, zwykle na przeciwne. Przyrostek (na końcu) zmienia część mowy.")
    for typ, naglowek in (("przedrostek", "Przedrostki"), ("przyrostek", "Przyrostki")):
        st.markdown(f"#### {naglowek}")
        wiersze = afiksy[afiksy["typ"] == typ]
        # jedna karta na to, co afiks tworzy (np. wszystkie przyrostki rzeczowników razem): krócej na telefonie
        st.markdown("".join(
            f'<div class="karta"><span class="kat">{html.escape(tworzy)}</span>' + "".join(
                f'<p class="ex"><b>{html.escape(w.afiks)}</b> {html.escape(w.zasada)}<br>np. {html.escape(w.przyklady)}</p>'
                for w in grupa.itertuples()) + "</div>"
            for tworzy, grupa in wiersze.groupby("tworzy", sort=False)), unsafe_allow_html=True)


def zdanie_phrasal(zdanie: str, znaczenie: str, wpisane: str | None = None) -> str:
    """Znaczenie po polsku jako podpowiedź nad zdaniem, luka podkreślona zakreślaczem."""
    srodek = f'<span class="luka">{html.escape(wpisane) if wpisane else "&nbsp;" * 8}</span>'
    przed, _, po = zdanie.partition("____")
    return (f'<span class="klucz">{html.escape(znaczenie)}</span>'
            f'<p class="zdanie">{html.escape(przed)}{srodek}{html.escape(po)}</p>')


def wyjasnienie_phrasala(w: dict) -> str:
    """Wzór z miejscem na dopełnienie, czy rozdzielny (z zasadą), zwykły odpowiednik i co znaczy partykuła."""
    r = pv.rodzaj(w["wzor"])
    zwykly = (f'<p class="ex">Zwykły czasownik: <b>{html.escape(w["zwykly"])}</b> (bardziej formalny, częściej w piśmie)</p>'
              if isinstance(w.get("zwykly"), str) else "")
    g = pv.grupa(w["czasownik"])
    return (f'{tlumaczenie_zdania(w)}<p class="en">{html.escape(w["wzor"])}</p>'
            f'<p class="ex"><b>{r}</b>. {html.escape(pv.RODZAJE[r])}</p>{zwykly}'
            f'<p class="ex">{"Partykuła <b>" + g + "</b>: " if g != "inne" else ""}{html.escape(pv.ZNACZENIE_GRUP[g])}</p>')


def phrasal_verbs() -> None:
    """Phrasal verbs: powtórki SM-2 (zdania z luką), znaczenie (wybór), zamiana zwykłego czasownika i lista."""
    tryb = st.segmented_control("Ćwiczenie", ["Powtórki", "Przerobione", "Znaczenie", "Zamień", "Lista"],
                                default="Powtórki", key="pv_tryb", label_visibility="collapsed") or "Powtórki"
    if tryb == "Przerobione":
        przerobione({pv.PREFIKS + w.czasownik: (w.zdanie.replace("____", "…"), f"{w.wzor}: {w.znaczenie}")
                     for w in phrasale.itertuples()}, "phrasal")
    elif tryb == "Powtórki":
        phrasal_powtorki()
    elif tryb == "Znaczenie":
        phrasal_znaczenie()
    elif tryb == "Zamień":
        phrasal_zamien()
    else:
        phrasal_lista()


def phrasal_powtorki() -> None:
    q = st.session_state
    df = phrasale.set_index("czasownik", drop=False)
    wolne = max(0, limit_dzialu("phrasal") - nowe_dzisiaj(con, "phrasal", dzis))
    na_dzis = pv.kolejka(phrasale, karty, dzis, wolne)
    zalegle = sum(1 for c in na_dzis if pv.PREFIKS + c in karty)
    st.markdown(f'<div class="kafle"><div><b>{zalegle}</b>do powtórki</div><div><b>{len(na_dzis) - zalegle}</b>nowe na dziś</div>'
                f'<div><b>{pv.opanowane(phrasale, karty)} / {len(phrasale)}</b>opanowane</div></div>', unsafe_allow_html=True)
    st.caption("Wpisz phrasal verb w odpowiedniej formie (czas, liczba). Podpowiedzią jest znaczenie po polsku.")

    if "pv_wynik" in q:
        czasownik, wpisane, dobra = q.pv_wynik
        if czasownik not in df.index:  # zmiana poziomu na niższy w trakcie
            del q.pv_wynik
            st.rerun()
        w = df.loc[czasownik].to_dict()
        wzor = w["odpowiedz"].split("/")[0]
        twoja = "" if dobra or not wpisane.strip() else f' (Ty: {html.escape(wpisane.strip())})'
        st.markdown(f'<p class="{"wynik-ok" if dobra else "wynik-zle"}">{"Dobrze" if dobra else "Poprawnie: " + html.escape(w["odpowiedz"])}{twoja}</p>'
                    f'<div class="karta"><span class="kat">{html.escape(pv.grupa(w["czasownik"]))} · {w["temat"]}</span>'
                    f'{zdanie_phrasal(w["zdanie"], w["znaczenie"], wzor)}{wyjasnienie_phrasala(w)}</div>', unsafe_allow_html=True)
        posluchaj(w["zdanie"].replace("____", wzor))
        if st.button("Następne", key="pv_dalej", width="stretch"):
            del q.pv_wynik
            st.rerun()
        return
    if not na_dzis:
        st.markdown("Na dziś wszystko. Możesz uczyć się dalej albo poćwiczyć znaczenie i zamianę zwykłych czasowników.")
        wiecej_na_dzis("phrasal")
        return

    w = df.loc[na_dzis[0]].to_dict()
    st.markdown(f'<div class="karta"><span class="kat">Phrasal verb · {w["poziom"]}</span>'
                f'{zdanie_phrasal(w["zdanie"], w["znaczenie"])}</div>', unsafe_allow_html=True)
    pokaz_literowke()
    with st.form(f"pv_{w['czasownik']}", clear_on_submit=True, border=False):
        odp = st.text_input("Phrasal verb w luce", autocomplete="off")
        if st.form_submit_button("Sprawdź", width="stretch"):
            if czy_literowka(odp, w["odpowiedz"], "forma"):
                st.rerun()
            dobra = pv.sprawdz(odp, w["odpowiedz"])
            ocen_karte_modulu(pv.PREFIKS + w["czasownik"], "phrasal", dobra)
            q.pv_wynik = (w["czasownik"], odp, dobra)
            st.rerun()


def phrasal_znaczenie() -> None:
    """10 phrasal verbs, przy każdym 4 znaczenia do wyboru; błędne odpowiedzi z tą samą partykułą, bo te się mylą."""
    q = st.session_state
    if "pv_zn" not in q or q.get("pv_zn_poziom") != poziom:
        los = random.Random()
        zestaw = pv.zestaw(phrasale, 10, los)
        q.pv_zn = [(w, pv.opcje_znaczen(phrasale, w["czasownik"], 4, los)) for w in zestaw]
        q.pv_zn_poziom, q.pv_zn_nr, q.pv_zn_dobre, q.pv_zn_ostatnia = poziom, 0, 0, None
    if q.pv_zn_ostatnia:
        dobra, w = q.pv_zn_ostatnia
        st.markdown(f'<p class="{"wynik-ok" if dobra else "wynik-zle"}">{"Dobrze" if dobra else "Źle"}: '
                    f'{html.escape(w["czasownik"])} = {html.escape(w["znaczenie"])}</p>', unsafe_allow_html=True)
    if q.pv_zn_nr >= len(q.pv_zn):
        st.markdown(f'<div class="kafle"><div><b>{q.pv_zn_dobre} / {len(q.pv_zn)}</b>dobrze</div></div>', unsafe_allow_html=True)
        if st.button("Nowy zestaw", key="pv_zn_nowy", width="stretch"):
            q.pop("pv_zn", None)
            st.rerun()
        return
    w, opcje = q.pv_zn[q.pv_zn_nr]
    st.progress(q.pv_zn_nr / len(q.pv_zn), text=f"Pytanie {q.pv_zn_nr + 1} z {len(q.pv_zn)}")
    st.markdown(f'<div class="karta"><span class="kat">Co znaczy?</span><p class="en">{html.escape(w["czasownik"])}</p>'
                f'<p class="ex">{html.escape(w["zdanie"].replace("____", w["odpowiedz"].split("/")[0]))}</p></div>',
                unsafe_allow_html=True)
    for i, opcja in enumerate(opcje):
        if st.button(opcja, key=f"pv_zn{q.pv_zn_nr}_{i}", width="stretch"):
            dobra = opcja == w["znaczenie"]
            q.pv_zn_dobre += dobra
            q.pv_zn_ostatnia = (dobra, w)
            q.pv_zn_nr += 1
            if q.pv_zn_nr == len(q.pv_zn):
                zapisz_wynik(con, "phrasal", "znaczenie", q.pv_zn_dobre, len(q.pv_zn))
            st.rerun()


def phrasal_zamien() -> None:
    """Zwykły czasownik → phrasal verb (cancel → call off): tak brzmi swobodny angielski w mowie."""
    q = st.session_state
    z_zwyklym = phrasale[phrasale["zwykly"].notna()]
    if "pv_zm" not in q or q.get("pv_zm_poziom") != poziom:
        q.pv_zm = pv.zestaw(z_zwyklym.drop_duplicates("zwykly"), 10, random.Random())
        q.pv_zm_poziom, q.pv_zm_nr, q.pv_zm_dobre, q.pv_zm_ostatnia = poziom, 0, 0, None
    st.caption("W mowie i mailach do współpracowników phrasal verbs brzmią naturalniej niż formalne czasowniki. "
               "Wpisz phrasal verb w formie podstawowej (np. call off). Jeśli pasuje kilka, każdy jest dobry.")
    if q.pv_zm_ostatnia:
        dobra, zwykly, odpowiedz = q.pv_zm_ostatnia
        st.markdown(f'<p class="{"wynik-ok" if dobra else "wynik-zle"}">{"Dobrze" if dobra else "Źle"}: '
                    f'{html.escape(zwykly)} → {html.escape(odpowiedz.replace("/", ", "))}</p>', unsafe_allow_html=True)
    if q.pv_zm_nr >= len(q.pv_zm):
        st.markdown(f'<div class="kafle"><div><b>{q.pv_zm_dobre} / {len(q.pv_zm)}</b>dobrze</div></div>', unsafe_allow_html=True)
        if st.button("Nowy zestaw", key="pv_zm_nowy", width="stretch"):
            q.pop("pv_zm", None)
            st.rerun()
        return
    w = q.pv_zm[q.pv_zm_nr]
    st.progress(q.pv_zm_nr / len(q.pv_zm), text=f"Zadanie {q.pv_zm_nr + 1} z {len(q.pv_zm)}")
    st.markdown(f'<div class="karta"><span class="kat">Zamień na phrasal verb</span><p class="en">{html.escape(w["zwykly"])}</p>'
                f'<p class="ex">{html.escape(w["znaczenie"])}</p></div>', unsafe_allow_html=True)
    pokaz_literowke()
    with st.form(f"pv_zm{q.pv_zm_nr}", clear_on_submit=True, border=False):
        odp = st.text_input("Phrasal verb", autocomplete="off")
        if st.form_submit_button("Sprawdź", width="stretch"):
            odpowiedz = pv.odpowiedz_zamiany(z_zwyklym, w["zwykly"])
            if czy_literowka(odp, odpowiedz, "forma"):
                st.rerun()
            dobra = pv.sprawdz(odp, odpowiedz)
            zapisz_odpowiedz(con, pv.PREFIKS + w["czasownik"], "phrasal_zamiana", dobra)
            q.pv_zm_dobre += dobra
            q.pv_zm_ostatnia = (dobra, w["zwykly"], odpowiedz)
            q.pv_zm_nr += 1
            if q.pv_zm_nr == len(q.pv_zm):
                zapisz_wynik(con, "phrasal", "zamiana", q.pv_zm_dobre, len(q.pv_zm))
            st.rerun()


def phrasal_lista() -> None:
    q = st.session_state
    a, b = st.columns(2)
    grupa = a.selectbox("Partykuła", ["wszystkie", *pv.GRUPY], key="pv_grupa")
    temat = b.selectbox("Temat", ["wszystkie", *pv.TEMATY], key="pv_temat")
    szukaj = st.text_input("Szukaj (po angielsku albo po polsku)", key="pv_szukaj", autocomplete="off").strip().lower()
    df = phrasale
    if grupa != "wszystkie":
        df = df[df["czasownik"].map(pv.grupa) == grupa]
        st.caption(f"{grupa}: {pv.ZNACZENIE_GRUP[grupa]}")
    if temat != "wszystkie":
        df = df[df["temat"] == temat]
    if szukaj:
        df = df[df.apply(lambda w: szukaj in " ".join(str(v) for v in w.values).lower(), axis=1)]
    ile = q.setdefault("pv_ile", 30)
    st.caption(f"Phrasal verbs na poziomie do {poziom}: {len(df)}. sb = ktoś (somebody), sth = coś (something).")
    st.markdown("".join(
        f'<div class="karta"><span class="kat">{w["poziom"]} · {w["temat"]} · {pv.rodzaj(w["wzor"])}</span>'
        f'<p class="en">{html.escape(w["wzor"])}</p><p class="ex">{html.escape(w["znaczenie"])}'
        f'{" · " + html.escape(w["zwykly"]) if isinstance(w["zwykly"], str) else ""}</p>'
        f'<p class="ex">{html.escape(w["zdanie"].replace("____", w["odpowiedz"].split("/")[0]))}</p></div>'
        for w in df.head(ile).to_dict("records")), unsafe_allow_html=True)
    if len(df) > ile and st.button(f"Pokaż więcej ({len(df) - ile})", key="pv_wiecej", width="stretch"):
        q.pv_ile = ile + 30
        st.rerun()
    with st.expander("Rozdzielne i nierozdzielne: zasada"):
        st.markdown("".join(f'<p><b>{r}</b>: {html.escape(o)}</p>' for r, o in pv.RODZAJE.items()), unsafe_allow_html=True)


def podrecznik() -> None:
    """Podręcznik: lekcje po kolei od A2 do B2 (teoria → ćwiczenia → test), zrobiony test otwiera następną."""
    q = st.session_state
    lekcje, ukonczone, otwarte, nastepna = postep_sciezki()
    ids = list(lekcje["lekcja"])
    info = lekcje.set_index("lekcja")
    rozdzialy = najlepsze(con, "rozdzial")  # słownictwo bez testu tutaj: wynik testu rozdziału z Kursu
    wyniki_lekcji = {w.lekcja: rozdzialy[w.zakres] for w in lekcje.itertuples()
                     if w.rodzaj == "slownictwo" and w.zakres in rozdzialy} | najlepsze(con, "podrecznik")

    st.markdown(f'<div class="kafle"><div><b>{len(ukonczone)} / {len(ids)}</b>lekcji zrobionych</div>'
                f'<div><b>{info.loc[nastepna, "poziom"]}</b>Twój etap</div>'
                f'<div><b>{ids.index(nastepna) + 1}</b>następna lekcja</div></div>', unsafe_allow_html=True)
    st.progress(len(ukonczone) / len(ids), text="Ścieżka od A2 do B2: teoria, ćwiczenia i test w każdej lekcji")

    def etykieta(lekcja: str) -> str:
        w = info.loc[lekcja]
        zal = f"  ·  zrobiona ({wyniki_lekcji[lekcja]:.0%})".replace("%", " %") if lekcja in ukonczone else ""
        return f"{ids.index(lekcja) + 1}. {w['tytul']}{zal}"

    with st.expander("Spis treści"):
        st.markdown(spis_tresci(lekcje, ukonczone, otwarte, wyniki_lekcji), unsafe_allow_html=True)
        st.caption("Zrobiony test otwiera następną lekcję, bez względu na wynik. Powtórka na końcu poziomu jest zawsze otwarta: "
                   "jeśli znasz dany poziom, zdaj ją na 80 % i przejdź od razu do następnego.")

    wybor_otwarte = [i for i in ids if i in otwarte]
    if q.get("pd_wybor") not in wybor_otwarte:
        q.pd_wybor = nastepna
    lekcja = st.selectbox("Lekcja (zrobione możesz otworzyć jeszcze raz, żeby powtórzyć)", wybor_otwarte, key="pd_wybor", format_func=etykieta)
    w = info.loc[lekcja].to_dict() | {"lekcja": lekcja}

    stan = q.get("pd_stan")
    if not stan or stan["lekcja"] != lekcja:
        stan = q.pd_stan = {"lekcja": lekcja, "etap": "teoria"}

    if stan["etap"] == "teoria":
        teoria_lekcji(w, lekcje, ids.index(lekcja) + 1)
        ile_cw, ile_testu = pd_.rozmiar(w)
        napis = "Zacznij ćwiczenia" if ile_cw else f"Zacznij test ({ile_testu} pytań)"
        if st.button(napis, key="pd_start", width="stretch"):
            cw, test = pd_.uloz(pd_.pula(w, pd_.materialy(), lekcje), ile_cw, ile_testu, random.Random())
            stan.update(etap="cwiczenia" if cw else "test", cw=cw, test=test, nr=0, dobre=0, ostatnia=None, zapisany=False)
            st.rerun()
        return

    zadania_lekcji(w, stan, lekcje, ids.index(lekcja) + 1)


@st.fragment
def zadania_lekcji(w: dict, stan: dict, lekcje, nr_lekcji: int) -> None:
    """Ćwiczenia, test i wynik: po odpowiedzi odświeża się tylko ta część strony."""
    q = st.session_state
    if q.pop("pd_wyjscie", False):
        st.rerun(scope="app")

    def przerwij() -> None:
        q.pop("pd_stan", None)
        q.pd_wyjscie = True

    def dalej() -> None:
        stan.update(czeka=False, ostatnia=None)

    zadania = stan["cw"] if stan["etap"] == "cwiczenia" else stan["test"]
    if stan["nr"] < len(zadania) or stan.get("czeka"):
        nazwa = "Ćwiczenie" if stan["etap"] == "cwiczenia" else "Test"
        with st.container(key="pd_gora", horizontal=True, vertical_alignment="center"):
            st.progress(stan["nr"] / len(zadania), width="stretch",
                        text=f"{nazwa}: {min(stan['nr'] + (not stan.get('czeka')), len(zadania))} z {len(zadania)}")
            st.button("Zakończ", key="pd_wyjdz", on_click=przerwij, width="content")
    if stan["ostatnia"]:
        pokaz_odpowiedz(stan["ostatnia"])
    if stan.get("czeka"):
        st.button("Dalej", key="pd_po_bledzie", type="primary", width="stretch", shortcut="Enter", on_click=dalej)
        return
    if stan["nr"] < len(zadania):
        zadanie_podrecznika(zadania[stan["nr"]], stan)
        if stan["etap"] == "cwiczenia":
            with st.expander("Teoria tej lekcji"):
                teoria_lekcji(w, lekcje, nr_lekcji, krotko=True)
        return

    if stan["etap"] == "cwiczenia":
        st.markdown(f'<div class="karta"><span class="kat">Ćwiczenia skończone</span><p class="pl">{stan["dobre"]} / {len(zadania)}</p>'
                    f'<p class="ex">Teraz test: {len(stan["test"])} nowych pytań.</p></div>',
                    unsafe_allow_html=True)
        st.button("Przejdź do testu", key="pd_test", type="primary", width="stretch",
                  on_click=lambda: stan.update(etap="test", nr=0, dobre=0, ostatnia=None))
        return
    koniec_testu(w, stan, lekcje)


def spis_tresci(lekcje, ukonczone: set, otwarte: set, wyniki_lekcji: dict) -> str:
    czesci = []
    for poziom, grupa in lekcje.groupby("poziom", sort=False):
        wiersze = ""
        for nr, w in grupa.iterrows():
            if w["lekcja"] in ukonczone:
                stan = f'<span class="zal">{wyniki_lekcji[w["lekcja"]]:.0%}</span>'.replace("%", " %")
            else:
                stan = "otwarta" if w["lekcja"] in otwarte else "zamknięta"
            klasa = "" if w["lekcja"] in otwarte else ' class="zamknieta"'
            wiersze += (f'<tr{klasa}><td class="prawo">{nr + 1}.</td><td>{html.escape(w["tytul"])}<br>'
                        f'<small>{pd_.NAZWY[w["rodzaj"]]}</small></td><td class="prawo">{stan}</td></tr>')
        czesci.append(f'<p class="kat-spis">Poziom {poziom}</p><table class="lista spis">{wiersze}</table>')
    return "".join(czesci)


def teoria_lekcji(w: dict, lekcje, nr: int, krotko: bool = False) -> None:
    """Teoria jak na stronie podręcznika: zasada po polsku, przykłady, typowy błąd i materiał lekcji."""
    przyklady = pd_.przyklady(w)
    st.markdown(f'<div class="karta"><span class="kat">Lekcja {nr} · {pd_.NAZWY[w["rodzaj"]]} · {w["poziom"]}</span>'
                f'<p class="pl">{html.escape(w["tytul"])}</p><p class="zasada">{html.escape(w["teoria"])}</p>'
                + "".join(f'<p class="ex">{html.escape(p)}</p>' for p in przyklady) + "</div>", unsafe_allow_html=True)
    if krotko:
        return
    posluchaj(" ".join(przyklady), etykieta="Posłuchaj przykładów")
    if isinstance(w.get("pulapka"), str):
        st.markdown(f'<div class="karta pulapka"><span class="kat">Typowy błąd</span>'
                    f'<p class="zasada">{html.escape(w["pulapka"])}</p></div>', unsafe_allow_html=True)
    if w["rodzaj"] == "slownictwo":
        slowka_l = pd_.pula(w, pd_.materialy())
        with st.expander(f"Słówka z lekcji ({len(slowka_l)})"):
            wiersze = "".join(f"<tr><td><b>{html.escape(z.odpowiedz)}</b><br><small>{html.escape(z.przyklad)}</small></td>"
                              f"<td>{html.escape(z.tresc)}</td></tr>" for z in slowka_l)
            st.markdown(f'<table class="lista"><tr><th>słowo</th><th>znaczenie</th></tr>{wiersze}</table>',
                        unsafe_allow_html=True)
    elif w["rodzaj"] == "slowotworstwo":
        with st.expander("Przedrostki i przyrostki z tej lekcji"):
            st.markdown("".join(f'<p><b>{html.escape(a.afiks)}</b> ({html.escape(a.tworzy)}) {html.escape(a.zasada)}'
                                f'<br><small>np. {html.escape(a.przyklady)}</small></p>'
                                for a in pd_.afiksy_lekcji(w, afiksy).itertuples()), unsafe_allow_html=True)
    elif w["rodzaj"] == "phrasal":
        with st.expander("Co znaczą partykuły i gdzie stawiać dopełnienie"):
            st.markdown("".join(f'<p><b>{g}</b>: {html.escape(pv.ZNACZENIE_GRUP[g])}</p>' for g in pd_.czesci(w["zakres"]))
                        + "".join(f'<p><b>{r}</b>: {html.escape(o)}</p>' for r, o in pv.RODZAJE.items()),
                        unsafe_allow_html=True)


def zadanie_podrecznika(z, stan: dict) -> None:
    """Jedno zadanie ćwiczeń albo testu: karta jak w lekcji dnia, odpowiedź wpisywana i sprawdzana od razu."""
    if z.rodzaj == "phrasal":
        tresc, opis = zdanie_phrasal(z.tresc, z.podpowiedz), "Phrasal verb w odpowiedniej formie"
    elif z.rodzaj == "slowotworstwo":
        tresc, opis = zdanie_z_luka(z.tresc, z.podpowiedz), "Utwórz słowo od słowa-klucza"
    elif z.rodzaj == "gramatyka":
        podp = f'<p class="ex">{html.escape(z.podpowiedz)}</p>' if z.podpowiedz else ""
        tresc, opis = f'<p class="zdanie">{html.escape(z.tresc)}</p>{podp}', f"Gramatyka · {z.temat}"
    else:
        tresc, opis = f'<p class="pl">{html.escape(z.tresc)}</p>', "Po angielsku"
    st.markdown(f'<div class="karta"><span class="kat">{html.escape(opis)}</span>{tresc}</div>', unsafe_allow_html=True)
    klucz = f"pd_odp_{stan['lekcja']}_{stan['etap']}_{stan['nr']}"

    def wpisano(nie_wiem: bool = False) -> None:
        odp = "" if nie_wiem else st.session_state.get(klucz, "").strip()
        if not odp and not nie_wiem:
            return
        if czy_literowka(odp, z.odpowiedz, "slowko" if z.rodzaj == "slowko" else "forma"):
            return
        dobra = pd_.sprawdz(z, odp)
        zapisz_odpowiedz(con, f"podrecznik:{stan['lekcja']}", "podrecznik", dobra)
        stan["dobre"] += dobra
        stan["ostatnia"] = {"dobra": dobra, "tekst": pd_.rozwiazanie(z), "wpisane": odp, "tl": z.tlumaczenie,
                            "dlaczego": "" if dobra else dlaczego(z)}
        stan["czeka"] = not dobra
        stan.setdefault("hist", []).append({"rodzaj": "Ćwiczenie" if stan["etap"] == "cwiczenia" else "Test",
                                            "zadanie": z.tresc, "wpisane": odp, "dobra": dobra,
                                            "poprawnie": pd_.rozwiazanie(z), "tlumaczenie": z.tlumaczenie})
        stan["nr"] += 1

    with st.container(key="zadanie"):
        pokaz_literowke()
        with st.form(f"f_{klucz}", border=False):
            st.text_input("Twoja odpowiedź", autocomplete="off", key=klucz)
            st.form_submit_button("Sprawdź", width="stretch", on_click=wpisano)
            st.form_submit_button("Nie wiem", width="stretch", type="tertiary", on_click=wpisano, args=(True,))


def koniec_testu(w: dict, stan: dict, lekcje) -> None:
    q = st.session_state
    dobre, wszystkie = stan["dobre"], len(stan["test"])
    zaliczony = dobre / wszystkie >= ZALICZENIE
    if not stan["zapisany"]:  # wynik i XP zapisujemy raz, także gdy strona się odświeży
        zapisz_wynik(con, "podrecznik", w["lekcja"], dobre, wszystkie)
        zapisz_przebieg(con, "Podręcznik", w["tytul"], stan.get("hist", []))
        stan["xp"] = pd_.xp_za_test(dobre, wszystkie)
        zapisz_xp(con, "podrecznik", stan["xp"])
        stan["zapisany"] = True
    ids = list(lekcje["lekcja"])
    dalej = ids[ids.index(w["lekcja"]) + 1] if w["lekcja"] != ids[-1] else None
    otwarte = postep_sciezki()[2]
    if zaliczony:
        opis = "Bardzo dobrze." + (" Następna lekcja jest już otwarta." if dalej else " To była ostatnia lekcja podręcznika.")
    elif dalej in otwarte:
        opis = "Lekcja zrobiona, następna jest już otwarta. Możesz iść dalej albo powtórzyć test: pytania będą inne."
    else:
        opis = "Możesz powtórzyć test: pytania będą inne." + (
            " Żeby przeskoczyć poziom samą powtórką, potrzeba 80 %." if dalej else "")
    st.markdown(f'<div class="karta"><span class="kat">Wynik testu</span><p class="pl">{dobre} / {wszystkie}</p>'
                f'<p class="ex">{opis} +{stan["xp"]} XP.</p></div>', unsafe_allow_html=True)

    def przejdz(lekcja: str) -> None:  # callback: zmiana wyboru lekcji zanim selectbox się narysuje
        q.pd_wybor = lekcja
        q.pop("pd_stan", None)
        q.pd_wyjscie = True

    def do_teorii() -> None:
        q.pop("pd_stan", None)
        q.pd_wyjscie = True

    def jeszcze_raz() -> None:
        stan.update(etap="test", nr=0, dobre=0, ostatnia=None, zapisany=False, hist=[],
                    test=pd_.uloz(pd_.pula(w, pd_.materialy(), lekcje), 0, len(stan["test"]), random.Random())[1])

    if dalej in otwarte:
        st.button("Następna lekcja", key="pd_dalej", width="stretch", type="primary", on_click=przejdz, args=(dalej,))
    a, b = st.columns(2)
    a.button("Powtórz test", key="pd_znowu", width="stretch", on_click=jeszcze_raz)
    b.button("Wróć do teorii", key="pd_teoria", width="stretch", on_click=do_teorii)


def b2_zadania(z: dict, klucz: str) -> list:
    """Tekst (albo zdania z Part 4) i pola na odpowiedzi; wywoływane wewnątrz st.form, więc pisanie nie odświeża strony."""
    part, odp = z["part"], []
    if part == 4:
        for n, l in enumerate(z["luki"], 1):
            st.markdown(f'<div class="karta"><span class="kat">{n}</span><p class="zdanie">{html.escape(l["zdanie"])}</p>'
                        f'<span class="klucz">{html.escape(l["klucz"])}</span>'
                        f'<p class="zdanie">{html.escape(l["poczatek"])} <span class="luka">{"&nbsp;" * 10}</span> '
                        f'{html.escape(l["koniec"])}</p></div>', unsafe_allow_html=True)
            odp.append(st.text_input(f"Odpowiedź {n} (2–5 słów)", key=f"{klucz}_{n}", autocomplete="off"))
        return odp
    st.markdown(f'<article class="tekst b2"><h3>{html.escape(z["tytul"])}</h3>{b2.tekst_html(z["tekst"])}</article>',
                unsafe_allow_html=True)
    for n, l in enumerate(z["luki"], 1):
        if part == 1:
            odp.append(st.radio(f"Luka {n}", range(4), index=None, horizontal=True, key=f"{klucz}_{n}",
                                format_func=lambda k, l=l: f'{"ABCD"[k]}  {l["opcje"][k]}'))
        else:
            etykieta = f"Luka {n} · {l['slowo']}" if part == 3 else f"Luka {n}"
            odp.append(st.text_input(etykieta, key=f"{klucz}_{n}", autocomplete="off"))
    return odp


def b2_wyjasnienie(part: int, l: dict) -> str:
    if part == 3:
        z = sl.zasada(l["odpowiedz"], l["czesc"], afiksy)
        regula = f' · {z["afiks"]}: {z["zasada"]}' if z else ""
        return f'potrzebny {sl.NAZWY[l["czesc"]]}{regula}'
    return l["wyjasnienie"]


def b2_omowienie(z: dict, odp: list) -> int:
    """Po sprawdzeniu: tekst z poprawnymi odpowiedziami i lista luk z wyjaśnieniem przy błędach. Zwraca punkty."""
    part = z["part"]
    punkty, za_luki = b2.ocen(z, odp)
    if part != 4:
        wpisane = {n: b2.poprawna(part, l) for n, l in enumerate(z["luki"], 1)}
        st.markdown(f'<article class="tekst b2"><h3>{html.escape(z["tytul"])}</h3>{b2.tekst_html(z["tekst"], wpisane)}</article>',
                    unsafe_allow_html=True)
    wiersze = []
    for n, (l, o, p) in enumerate(zip(z["luki"], odp, za_luki), 1):
        twoja = (l["opcje"][o] if o is not None else "") if part == 1 else (o or "").strip()
        max_l = b2.PUNKTY_ZA_LUKE[part]
        klasa = "wynik-ok" if p == max_l else "wynik-zle"
        zdanie = (f'<br><small>{html.escape(l["poczatek"])} <b>{html.escape(b2.poprawna(part, l))}</b> '
                  f'{html.escape(l["koniec"])}</small>') if part == 4 else ""
        if p == max_l:
            opis = f'<span class="{klasa}">dobrze</span> {html.escape(b2.poprawna(part, l))}'
        else:
            opis = (f'<span class="{klasa}">{p} / {max_l}</span> ' if part == 4 else f'<span class="{klasa}">źle</span> ')
            opis += (f'Ty: <span class="ty-zle">{html.escape(twoja or "—")}</span> · poprawnie: '
                     f'<span class="ty-dobrze">{html.escape(b2.poprawna(part, l))}</span>'
                     f'<br><small>{html.escape(b2_wyjasnienie(part, l))}</small>')
        wiersze.append(f'<tr{"" if p == max_l else " class=\'blad\'"}><td class="prawo">{n}</td><td>{opis}{zdanie}</td></tr>')
    st.markdown(f'<table class="lista">{"".join(wiersze)}</table>', unsafe_allow_html=True)
    return punkty


def b2_first() -> None:
    """B2 First, Use of English: cztery części jak na egzaminie i próbny test na czas."""
    tryb = st.segmented_control("Część", ["Part 1", "Part 2", "Part 3", "Part 4", "Próbny test"], default="Part 1",
                                key="b2_tryb", label_visibility="collapsed") or "Part 1"
    if tryb == "Próbny test":
        b2_proba()
    else:
        b2_cwiczenie(int(tryb[-1]))


def b2_cwiczenie(part: int) -> None:
    q = st.session_state
    info = b2.PARTY[part]
    zestawy = [z for z in b2.wczytaj_zestawy() if z["part"] == part]
    best = najlepsze(con, "b2first")
    st.markdown(f"#### {info['nazwa']}")
    st.caption(info["polecenie"])
    with st.expander("Jak to rozwiązywać"):
        st.markdown("".join(f"- {p}\n" for p in info["porady"]))

    def etykieta(i: int) -> str:
        z = zestawy[i]
        wynik = best.get(z["id"])
        return f'{i + 1}. {z["tytul"]}' + ("" if wynik is None else f"   najlepiej {round(100 * wynik)} %")

    i = st.selectbox("Zestaw", range(len(zestawy)), format_func=etykieta, key=f"b2_wybor{part}")
    z = zestawy[i]
    klucz = f"b2_{z['id']}"
    if f"{klucz}_odp" not in q:
        with st.form(f"{klucz}_form", border=False):
            odp = b2_zadania(z, klucz)
            if st.form_submit_button("Sprawdź", width="stretch"):
                punkty, _ = b2.ocen(z, odp)
                maks = b2.maks_punktow(z)
                zapisz_wynik(con, "b2first", z["id"], punkty, maks)
                zapisz_xp(con, "b2first", b2.xp_za_zestaw(punkty, maks))
                q[f"{klucz}_odp"] = odp
                st.rerun()
        return

    odp, maks = q[f"{klucz}_odp"], b2.maks_punktow(z)
    punkty = b2.ocen(z, odp)[0]
    st.markdown(f'<div class="kafle"><div><b>{punkty} / {maks}</b>punktów</div><div><b>{b2.procent(punkty, maks)}</b>wynik</div>'
                f'<div><b>+{b2.xp_za_zestaw(punkty, maks)}</b>XP</div></div>', unsafe_allow_html=True)
    b2_omowienie(z, odp)

    def nastepny() -> None:
        q.pop(f"{klucz}_odp", None)
        q[f"b2_wybor{part}"] = (i + 1) % len(zestawy)

    a, b_ = st.columns(2)
    a.button("Następny zestaw", key="b2_dalej", width="stretch", type="primary", on_click=nastepny)
    b_.button("Rozwiąż jeszcze raz", key="b2_znowu", width="stretch", on_click=lambda: q.pop(f"{klucz}_odp", None))


def b2_proba() -> None:
    q = st.session_state
    st.markdown("#### Próbny test Use of English")
    zestawy = {z["id"]: z for z in b2.wczytaj_zestawy()}
    if "b2_proba" not in q:
        st.markdown(f"Cztery części po kolei, jak na egzaminie: 8 + 8 + 8 luk i 6 przekształceń, razem 36 punktów. "
                    f"Masz **{b2.CZAS_PROBY} minut**. Zestawy wybierane są spośród tych, których jeszcze nie robiłeś.")
        if st.button("Zacznij test", key="b2_start", width="stretch", type="primary"):
            proba = b2.uloz_probe(list(zestawy.values()), set(najlepsze(con, "b2first")), random.Random())
            q.b2_proba = {"ids": [z["id"] for z in proba], "start": datetime.now(), "odp": None}
            st.rerun()
        b2_historia_prob()
        return

    p = q.b2_proba
    proba = [zestawy[i] for i in p["ids"]]
    if p["odp"] is None:
        koniec = p["start"] + timedelta(minutes=b2.CZAS_PROBY)
        zostalo = b2.pozostalo(p["start"], datetime.now())
        zegar = (f'<p class="pasek">Koniec o <b>{koniec:%H:%M}</b> · zostało <b class="zegar" data-koniec="{int(koniec.timestamp() * 1000)}">'
                 f'{zostalo // 60}:{zostalo % 60:02d}</b></p>')
        st.html(zegar + SKRYPT_ZEGARA, unsafe_allow_javascript=True)
        with st.form("b2_proba_form", border=False):
            odp = []
            for z in proba:
                info = b2.PARTY[z["part"]]
                st.markdown(f"#### {info['nazwa']}")
                st.caption(info["polecenie"])
                odp.append(b2_zadania(z, f"b2p_{z['id']}"))
            st.html(zegar)  # drugi zegar przy przycisku: pierwszy znika przy przewijaniu długiego testu
            if st.form_submit_button("Zakończ i sprawdź", width="stretch"):
                p["odp"], p["czas"] = odp, datetime.now()
                suma = maks = 0
                for z, o in zip(proba, odp):
                    pkt = b2.ocen(z, o)[0]
                    zapisz_wynik(con, "b2first", z["id"], pkt, b2.maks_punktow(z))
                    suma, maks = suma + pkt, maks + b2.maks_punktow(z)
                zapisz_wynik(con, "b2first_proba", "Use of English", suma, maks)
                zapisz_xp(con, "b2first", b2.xp_za_zestaw(suma, maks))
                st.rerun()
        return

    wyniki_partow = [(z, b2.ocen(z, o)[0], b2.maks_punktow(z)) for z, o in zip(proba, p["odp"])]
    suma, maks = sum(w[1] for w in wyniki_partow), sum(w[2] for w in wyniki_partow)
    minuty = round((p["czas"] - p["start"]).total_seconds() / 60)
    st.markdown(f'<div class="karta"><span class="kat">Wynik próbnego testu</span><p class="pl">{suma} / {maks} · {b2.procent(suma, maks)}</p>'
                f'<p class="ex">{b2.ocena_slowna(suma / maks)}</p>'
                f'<p class="ex">Czas: {minuty} min z {b2.CZAS_PROBY}{" (po czasie)" if minuty > b2.CZAS_PROBY else ""}.</p></div>'
                + '<div class="kafle">' + "".join(f'<div><b>{pkt} / {mx}</b>Part {z["part"]}</div>' for z, pkt, mx in wyniki_partow)
                + '</div>', unsafe_allow_html=True)
    for z, o in zip(proba, p["odp"]):
        with st.expander(f'{b2.PARTY[z["part"]]["nazwa"]}: omówienie'):
            b2_omowienie(z, o)
    st.button("Nowy test", key="b2_nowa", width="stretch", on_click=lambda: q.pop("b2_proba", None))
    b2_historia_prob()


def b2_historia_prob() -> None:
    w = wyniki(con)
    w = w[w["rodzaj"] == "b2first_proba"].head(10)
    if len(w):
        wiersze = "".join(f'<tr><td>{r.czas:%d.%m.%Y %H:%M}</td><td class="prawo">{r.dobre} / {r.wszystkie}</td>'
                          f'<td class="prawo">{b2.procent(r.dobre, r.wszystkie)}</td></tr>' for r in w.itertuples())
        st.markdown(f'**Poprzednie próby**<table class="lista"><tr><th>kiedy</th><th class="prawo">punkty</th>'
                    f'<th class="prawo">wynik</th></tr>{wiersze}</table>', unsafe_allow_html=True)

NAZWY_REJESTRU = {"formalny": "formalny", "neutralny": "neutralny", "nieformalny": "nieformalny"}


def pisanie() -> None:
    """Pisanie: zadania jak w B2 First i w pracy, licznik słów, lista kontrolna, LanguageTool, wzór i bank zwrotów."""
    tryb = st.segmented_control("Pisanie", ["Zadania", "Bank zwrotów", "Moje prace"], default="Zadania",
                                key="pis_tryb", label_visibility="collapsed") or "Zadania"
    if tryb == "Bank zwrotów":
        pisanie_zwroty()
    elif tryb == "Moje prace":
        pisanie_historia()
    else:
        pisanie_zadanie()


def pisanie_zadanie() -> None:
    q = st.session_state
    grupa = st.segmented_control("Grupa", list(pis.GRUPY), default=pis.GRUPY[0], key="pis_grupa",
                                 label_visibility="collapsed") or pis.GRUPY[0]
    zadania = [z for z in pis.wczytaj_zadania() if z["grupa"] == grupa]
    ile = prace(con)["zadanie"].value_counts().to_dict()

    def etykieta(i: int) -> str:
        z = zadania[i]
        n = ile.get(z["id"], 0)
        return f'{pis.TYPY[z["typ"]]}: {z["tytul"]}' + (f"   napisane {n}×" if n else "")

    i = st.selectbox("Zadanie", range(len(zadania)), format_func=etykieta, key=f"pis_wybor_{grupa}")
    z = zadania[i]
    punkty = "".join(f"<li>{html.escape(pk)}</li>" for pk in z["punkty"])
    st.markdown(f'<div class="karta"><span class="kat">{pis.TYPY[z["typ"]]} · styl {NAZWY_REJESTRU[z["rejestr"]]} · '
                f'{z["min_slow"]}–{z["max_slow"]} słów</span><p class="polecenie">{html.escape(z["polecenie"])}</p>'
                f'<p class="ex">{html.escape(z["wskazowki"])}</p>'
                f'<span class="kat">Co musi się znaleźć w tekście</span><ul class="bledy">{punkty}</ul></div>',
                unsafe_allow_html=True)
    with st.expander("Przydatne zwroty do tego tekstu"):
        tabela_zwrotow(pis.zwroty_dla(pis.wczytaj_zwroty(), z["typ"]))

    klucz = f"pis_{z['id']}"
    tekst = st.text_area("Twój tekst", key=klucz, height=340, placeholder="Pisz tutaj. Akapity oddzielaj pustą linią.")
    n = pis.liczba_slow(tekst)
    st.html(f'<p class="licznik" data-min="{z["min_slow"]}" data-max="{z["max_slow"]}" '
            f'data-stan="{pis.stan_limitu(n, z["min_slow"], z["max_slow"])}">Słowa: <b>{n}</b> · limit '
            f'{z["min_slow"]}–{z["max_slow"]}</p>' + pis.SKRYPT_LICZNIKA, unsafe_allow_javascript=True)

    wynik = q.get(f"{klucz}_wynik")
    if st.button("Sprawdź pracę", key="pis_sprawdz", width="stretch"):
        if not tekst.strip():
            st.caption("Najpierw napisz tekst w polu powyżej.")
        else:
            lista = pis.lista_kontrolna(tekst, z)
            zapisz_prace(con, z["id"], tekst, n, sum(k.ok for k in lista), len(lista))
            zapisz_xp(con, "pisanie", pis.xp_za_prace(lista))
            q[f"{klucz}_wynik"] = wynik = {"tekst": tekst, "lista": lista}
            q.pop(f"lt_{klucz}", None)
    if wynik:
        lista = wynik["lista"]
        if wynik["tekst"] != tekst:
            st.caption("Tekst zmienił się od sprawdzenia. Kliknij „Sprawdź pracę” jeszcze raz.")
        st.markdown(f'<div class="kafle"><div><b>{pis.liczba_slow(wynik["tekst"])}</b>słów</div>'
                    f'<div><b>{sum(k.ok for k in lista)} / {len(lista)}</b>lista kontrolna</div>'
                    f'<div><b>+{pis.xp_za_prace(lista)}</b>XP</div></div>', unsafe_allow_html=True)
        wiersze = "".join(f'<tr><td><span class="{"wynik-ok" if k.ok else "wynik-zle"}">{"tak" if k.ok else "nie"}</span></td>'
                          f'<td><b>{html.escape(k.nazwa)}</b><br><small>{html.escape(k.porada)}</small></td></tr>'
                          for k in lista)
        st.markdown(f'<table class="lista">{wiersze}</table>', unsafe_allow_html=True)
        st.caption("Lista sprawdza formę tekstu. Treść oceń sam: czy odpowiedziałeś na każdy punkt polecenia?")
        sprawdz_gramatyke(wynik["tekst"], klucz)
    with st.expander("Wzorcowa odpowiedź (łączniki zaznaczone)"):
        st.markdown(f'<article class="tekst wzor">{pis.podswietl_laczniki(z["wzor"])}</article>', unsafe_allow_html=True)
        st.caption(f"{pis.liczba_slow(z['wzor'])} słów. Przeczytaj po napisaniu własnej wersji i porównaj strukturę akapitów.")


def tabela_zwrotow(df) -> None:
    wiersze = "".join(f'<tr><td><span class="zwrot">{html.escape(r.en)}</span><br><small>{html.escape(r.pl)}</small></td>'
                      f'<td><small>{html.escape(r.rejestr)}</small></td></tr>' for r in df.itertuples())
    st.markdown(f'<table class="lista">{wiersze}</table>', unsafe_allow_html=True)


def pisanie_zwroty() -> None:
    zwroty = pis.wczytaj_zwroty()
    st.caption(f"{len(zwroty)} zwrotów do maili, esejów, recenzji, raportów i podsumowań w pracy, z tłumaczeniem i stylem.")
    typ = st.selectbox("Rodzaj tekstu", ["wszystkie"] + list(pis.TYPY), key="pis_zw_typ",
                       format_func=lambda t: "Wszystkie rodzaje" if t == "wszystkie" else pis.TYPY[t])
    if typ != "wszystkie":
        zwroty = pis.zwroty_dla(zwroty, typ)
    for kategoria, grupa in zwroty.groupby("kategoria", sort=False):
        st.markdown(f'<p class="kat-spis">{html.escape(kategoria)}</p>', unsafe_allow_html=True)
        tabela_zwrotow(grupa)


def pisanie_historia() -> None:
    h = prace(con)
    if h.empty:
        st.markdown("Nie masz jeszcze zapisanych prac. Każda sprawdzona praca zapisuje się tutaj z wynikiem listy kontrolnej.")
        return
    tytuly = {z["id"]: z["tytul"] for z in pis.wczytaj_zadania()}
    razem = f'{int(h["slowa"].sum()):,}'.replace(",", " ")
    st.markdown(f'<div class="kafle"><div><b>{len(h)}</b>prac</div><div><b>{razem}</b>słów razem</div>'
                f'<div><b>{h["zadanie"].nunique()}</b>różnych zadań</div></div>', unsafe_allow_html=True)
    for r in h.head(30).itertuples():
        with st.expander(f"{r.czas:%d.%m.%Y %H:%M} · {tytuly.get(r.zadanie, r.zadanie)} · {r.slowa} słów · {r.spelnione} / {r.wszystkie}"):
            st.markdown(f'<article class="tekst">{pis.podswietl_laczniki(r.tekst)}</article>', unsafe_allow_html=True)


CZAS_MOWY = {"monolog": 60, "pytanie": 30, "praca": 120}


def mowienie() -> None:
    """Mówienie: monolog na czas (B2 Part 2), pytania Part 1 i 4, opowieści z pracy (STAR), shadowing i historia."""
    tryb = st.segmented_control("Mówienie", ["Monolog", "Pytania", "O pracy", "Shadowing", "Historia"],
                                default="Monolog", key="mw_tryb", label_visibility="collapsed") or "Monolog"
    dane = mw.wczytaj()
    if tryb == "Monolog":
        mowienie_monolog(dane["monologi"])
    elif tryb == "Pytania":
        mowienie_pytania(dane["pytania"])
    elif tryb == "O pracy":
        mowienie_praca(dane["praca"])
    elif tryb == "Shadowing":
        shadowing()
    else:
        mowienie_historia(dane)


def wybierz_zadanie(zadania: list[dict], klucz: str, etykieta) -> dict:
    """Wybór zadania z listy; przycisk „Następne zadanie” (nastepne_zadanie) przestawia ten sam klucz."""
    i = st.selectbox("Zadanie", range(len(zadania)), format_func=lambda i: etykieta(zadania[i]), key=klucz)
    return zadania[i]


def nastepne_zadanie(klucz: str, ile: int, klucz_wyniku: str) -> None:
    def dalej() -> None:
        st.session_state.pop(klucz_wyniku, None)
        st.session_state[klucz] = (st.session_state.get(klucz, 0) + 1) % ile
    st.button("Następne zadanie", key=f"{klucz}_dalej", width="stretch", on_click=dalej)


def mowienie_monolog(monologi: list[dict]) -> None:
    st.markdown("#### Monolog: porównaj dwie sytuacje")
    st.caption("Jak B2 First Speaking Part 2: mówisz sam około minuty. Porównaj obie sytuacje (nie opisuj każdej osobno) "
               "i odpowiedz na pytanie, zgadując, co czują ludzie i dlaczego.")
    z = wybierz_zadanie(monologi, "mw_mono", lambda z: f'{z["id"][2:]}. {z["tytul"]}')
    st.markdown(f'<div class="karta"><span class="kat">{html.escape(z["tytul"])} · około 1 minuty</span>'
                f'<p class="sytuacja"><b>A</b>{html.escape(z["sytuacja_a"])}</p>'
                f'<p class="sytuacja"><b>B</b>{html.escape(z["sytuacja_b"])}</p>'
                f'<p class="zdanie">{html.escape(z["pytanie"])}</p>'
                f'<p class="ex">{html.escape(z["polecenie"])}</p>'
                + "".join(f'<p class="tlumaczenie">{html.escape(z[k])}</p>' for k in ("pytanie_pl", "polecenie_pl") if z.get(k))
                + '</div>', unsafe_allow_html=True)
    with st.expander("Zwroty do porównywania i zgadywania"):
        st.markdown("- **Porównanie:** Both situations show... · In the first one..., whereas in the second one... · "
                    "One big difference is that... · ...is more relaxing than...\n"
                    "- **Zgadywanie:** They might be... · It looks as if... · I imagine... · They're probably... · "
                    "He seems to be...\n"
                    "- **Twoje zdanie na koniec:** Personally, I'd prefer... because...")
    nagraj_i_ocen("monolog", z["id"], z["wzor"], wzor_pl=z.get("wzor_pl", ""))
    nastepne_zadanie("mw_mono", len(monologi), f"mw_wynik_{z['id']}")


def mowienie_pytania(pytania_mw: list[dict]) -> None:
    part = st.segmented_control("Część", ["Part 1 · o sobie", "Part 4 · dyskusja"], default="Part 1 · o sobie",
                                key="mw_part", label_visibility="collapsed") or "Part 1 · o sobie"
    nr = 1 if part.startswith("Part 1") else 4
    lista = [p for p in pytania_mw if p["part"] == nr]
    st.caption("Part 1: krótko o sobie, 2–3 zdania z powodem albo przykładem (20–30 sekund). "
               "Part 4: opinia z uzasadnieniem i drugą stroną (30–60 sekund).")
    z = wybierz_zadanie(lista, f"mw_pyt{nr}", lambda z: f'{z["pytanie"]}  ·  {z["temat"]}')
    st.markdown(f'<div class="karta"><span class="kat">Part {nr} · {html.escape(z["temat"])}</span>'
                f'<p class="zdanie">{html.escape(z["pytanie"])}</p>'
                + (f'<p class="tlumaczenie">{html.escape(z["pytanie_pl"])}</p>' if z.get("pytanie_pl") else "")
                + '</div>', unsafe_allow_html=True)
    posluchaj(z["pytanie"], etykieta="Posłuchaj pytania")
    nagraj_i_ocen("pytanie", z["id"], z["wzor"], sekundy=30 if nr == 1 else 60, wzor_pl=z.get("wzor_pl", ""))
    nastepne_zadanie(f"mw_pyt{nr}", len(lista), f"mw_wynik_{z['id']}")


def mowienie_praca(praca: list[dict]) -> None:
    st.markdown("#### Opowiedz o swojej pracy")
    st.caption("Pytania z rozmów rekrutacyjnych, na które odpowiada się historią. Mów 1–2 minuty, w pierwszej osobie.")
    z = wybierz_zadanie(praca, "mw_praca", lambda z: z["polecenie"])
    st.markdown(f'<div class="karta"><span class="kat">Opowiedz · 1–2 minuty</span>'
                f'<p class="zdanie">{html.escape(z["polecenie"])}</p>'
                + (f'<p class="tlumaczenie">{html.escape(z["polecenie_pl"])}</p>' if z.get("polecenie_pl") else "")
                + f'<p class="ex">{html.escape(z["wskazowki"])}</p></div>',
                unsafe_allow_html=True)
    posluchaj(z["polecenie"], etykieta="Posłuchaj pytania")
    nagraj_i_ocen("praca", z["id"], z["wzor"], wzor_pl=z.get("wzor_pl", ""))
    nastepne_zadanie("mw_praca", len(praca), f"mw_wynik_{z['id']}")


def nagraj_i_ocen(rodzaj: str, zadanie_id: str, wzor: str, sekundy: int | None = None, wzor_pl: str = "") -> None:
    """Stoper, nagranie (albo wpisany tekst), analiza wypowiedzi, zapis w bazie i przykładowa odpowiedź."""
    q = st.session_state
    klucz = f"mw_wynik_{zadanie_id}"
    czas = sekundy or CZAS_MOWY[rodzaj]
    st.html(f'<button class="stoper" type="button" data-sekundy="{czas}">Stoper {mw.czas_slownie(czas)}</button>'
            + mw.SKRYPT_STOPERA, unsafe_allow_javascript=True, width="content")
    nr = q.get(f"{klucz}_nr", 0)
    nagranie = mic_recorder("Nagrywaj", "Zakończ", just_once=True, format="wav", key=f"mic_{zadanie_id}_{nr}")
    if nagranie:
        with st.spinner("Słucham..."):
            tekst = rozpoznaj(nagranie)
        if tekst is None:
            st.markdown('<p class="wynik-zle">Nic nie usłyszałem. Mów wyraźnie, bliżej mikrofonu.</p>', unsafe_allow_html=True)
        else:
            q[klucz] = {"tekst": tekst, "sekundy": sekundy(nagranie), "zapisany": False}
    with st.expander("Bez mikrofonu: wpisz, co powiedziałeś"):
        with st.form(f"{klucz}_form", border=False):
            wpisane = st.text_area("Twoja odpowiedź", key=f"{klucz}_wpis", height=120)
            if st.form_submit_button("Oceń", width="stretch") and wpisane.strip():
                q[klucz] = {"tekst": wpisane, "sekundy": None, "zapisany": False}

    wynik = q.get(klucz)
    if wynik:
        a = mw.analiza(wynik["tekst"], wynik["sekundy"], rodzaj)
        if not wynik["zapisany"]:
            zapisz_wypowiedz(con, rodzaj, zadanie_id, wynik["tekst"], wynik["sekundy"], a.slowa)
            zapisz_xp(con, "mowienie", mw.xp_za_wypowiedz(a.slowa))
            wynik["zapisany"] = True
            q[f"{klucz}_nr"] = nr + 1  # nowy klucz nagrywarki: kolejne nagranie zamiast starego
        kafle = f'<div><b>{a.slowa}</b>słów</div>'
        if a.sekundy:
            kafle += f'<div><b>{mw.czas_slownie(a.sekundy)}</b>czas</div><div><b>{a.tempo}</b>słów / min</div>'
        kafle += f'<div><b>+{mw.xp_za_wypowiedz(a.slowa)}</b>XP</div>'
        wiersze = "".join(f'<tr><td><span class="{"wynik-ok" if k.ok else "wynik-zle"}">{"tak" if k.ok else "nie"}</span></td>'
                          f'<td><b>{html.escape(k.nazwa)}</b><br><small>{html.escape(k.porada)}</small></td></tr>' for k in a.lista)
        st.markdown(f'<div class="kafle">{kafle}</div><div class="karta"><span class="kat">'
                    f'{"Usłyszałem" if a.sekundy else "Twoja odpowiedź"}</span>'
                    f'<article class="tekst wzor">{mw.podswietl(wynik["tekst"])}</article></div>'
                    f'<table class="lista">{wiersze}</table>', unsafe_allow_html=True)
        st.caption("Rozpoznawanie mowy nie słyszy wszystkiego: pominięte słowa to często te, które warto wymówić wyraźniej.")
    with st.expander("Przykładowa odpowiedź"):
        st.markdown(f'<article class="tekst wzor">{mw.podswietl(wzor)}</article>', unsafe_allow_html=True)
        posluchaj(wzor, etykieta="Posłuchaj wzoru")
        if wzor_pl:
            st.markdown(f'<p class="tlumaczenie">{html.escape(wzor_pl)}</p>', unsafe_allow_html=True)
        st.caption("Posłuchaj, potem powiedz swoją wersję jeszcze raz. Zaznaczone łączniki wpleć we własną odpowiedź.")


def shadowing() -> None:
    """Shadowing: słuchasz zdania i mówisz razem z lektorem, potem sam. Ocena jak w czytaniu na głos."""
    q = st.session_state
    st.markdown("#### Shadowing")
    st.caption("1. Posłuchaj zdania. 2. Puść jeszcze raz i mów razem z lektorem, tym samym rytmem. "
               "3. Nagraj się sam. Ćwiczy płynność, akcent i łączenie słów.")
    if "sh_zdanie" not in q:
        w = zdania.sample(1).iloc[0]
        q.sh_zdanie, q.sh_wynik = (w.en, w.pl), None
        q.sh_nr = q.get("sh_nr", 0) + 1
    tekst, pl = q.sh_zdanie
    st.markdown(f'<div class="karta"><span class="kat">Powtarzaj za lektorem</span><p class="zdanie">{html.escape(tekst)}</p>'
                f'<p class="ex">{html.escape(pl)}</p></div>', unsafe_allow_html=True)
    a, b = st.columns(2)
    with a:
        posluchaj(tekst, tempo=0.95, etykieta="Normalnie")
    with b:
        posluchaj(tekst, tempo=0.7, etykieta="Wolniej")
    nagranie = mic_recorder("Nagrywaj", "Zakończ", just_once=True, format="wav", key=f"mic_sh{q.sh_nr}")
    if nagranie:
        with st.spinner("Słucham..."):
            rozpoznane = rozpoznaj(nagranie)
        if rozpoznane is None:
            st.markdown('<p class="wynik-zle">Nic nie usłyszałem. Mów wyraźnie, bliżej mikrofonu.</p>', unsafe_allow_html=True)
        else:
            w = ocen_wymowe(rozpoznane, tekst)
            q.sh_wynik = (rozpoznane, w, slowa_na_minute(rozpoznane, sekundy(nagranie)))
            zapisz_wypowiedz(con, "shadowing", tekst[:60], rozpoznane, sekundy(nagranie), len(rozpoznane.split()))
            zapisz_xp(con, "mowienie", mw.XP_ZA_WYPOWIEDZ)
    if q.sh_wynik:
        rozpoznane, w, tempo = q.sh_wynik
        slowa = " ".join(html.escape(s) if ok else f'<span class="zle">{html.escape(s)}</span>' for s, ok in w.slowa)
        st.markdown(f'<div class="karta"><span class="kat">Zrozumiałem {round(100 * w.trafnosc)} % słów · tempo {tempo} słów na minutę</span>'
                    f'<p class="zdanie">{slowa}</p><p class="ex">Usłyszałem: {html.escape(rozpoznane)}</p></div>',
                    unsafe_allow_html=True)
    if st.button("Następne zdanie", key="sh_dalej", width="stretch"):
        del q.sh_zdanie
        st.rerun()


def mowienie_historia(dane: dict) -> None:
    h = wypowiedzi(con)
    if h.empty:
        st.markdown("Nie masz jeszcze zapisanych wypowiedzi. Każde nagranie i każda wpisana odpowiedź zapisuje się tutaj.")
        return
    nagrane = h[h["sekundy"].notna()]
    minuty = int(nagrane["sekundy"].sum() // 60)
    tempo = round(nagrane["slowa"].sum() / nagrane["sekundy"].sum() * 60) if len(nagrane) else None
    st.markdown(f'<div class="kafle"><div><b>{len(h)}</b>wypowiedzi</div><div><b>{minuty}</b>minut nagrań</div>'
                + (f'<div><b>{tempo}</b>średnio słów / min</div>' if tempo else "") + '</div>', unsafe_allow_html=True)
    nazwy = {z["id"]: z.get("tytul") or z.get("pytanie") or z.get("polecenie")
             for rodzaj in mw.RODZAJE for z in dane[rodzaj]}
    for r in h.head(30).itertuples():
        czas = f" · {mw.czas_slownie(r.sekundy)}" if r.sekundy == r.sekundy and r.sekundy else ""  # NaN != NaN
        with st.expander(f"{r.czas:%d.%m.%Y %H:%M} · {nazwy.get(r.zadanie, r.zadanie)} · {r.slowa} słów{czas}"):
            st.markdown(f'<article class="tekst">{html.escape(r.tekst)}</article>', unsafe_allow_html=True)


def wykres_poziomu(h, wysokosc: int = 200):
    """Wynik CEFR z kolejnych testów poziomujących: jedna seria, oś Y z nazwami poziomów."""
    d = h.assign(wartosc=h["poziom"].map(tp.wartosc), dzien=h["czas"].dt.strftime("%Y-%m-%dT%H:%M"))
    os_y = alt.Axis(values=[1, 2, 3, 4, 5], labelExpr="['', 'A1', 'A2', 'B1', 'B2', 'C1'][datum.value]",
                    labelColor=m["przygaszony"], gridColor=m["linia"], title=None)
    baza_w = alt.Chart(d).encode(
        x=alt.X("dzien:T", title=None, axis=alt.Axis(format="%d.%m", labelColor=m["przygaszony"], grid=False)),
        y=alt.Y("wartosc:Q", scale=alt.Scale(domain=[1, 5]), axis=os_y),
        tooltip=[alt.Tooltip("dzien:T", title="dzień", format="%d.%m.%Y"), alt.Tooltip("poziom:N", title="poziom"),
                 alt.Tooltip("dobre:Q", title="dobre odpowiedzi")])
    linia = baza_w.mark_line(color=m["seria"], strokeWidth=2)
    punkty = baza_w.mark_point(color=m["seria"], filled=True, size=70)
    return (linia + punkty).properties(height=wysokosc, title=alt.Title("Poziom z testów poziomujących", color=m["tekst"],
                                       anchor="start")).configure_view(stroke=None).configure(background="transparent")


def test_poziomujacy() -> None:
    """Test poziomujący: 40 pytań od A2 do C1, wynik CEFR, raz w miesiącu."""
    q = st.session_state
    h = testy_poziomujace(con)
    if "tp_pytania" not in q:
        st.markdown("#### Test poziomujący")
        st.caption("40 pytań od A2 do C1 (gramatyka i słownictwo), około 20 minut. Rób go raz w miesiącu: na wykresie "
                   "zobaczysz, jak rośnie twój poziom.")
        if len(h):
            ost = h.iloc[-1]
            termin = tp.nastepny_termin(ost["czas"].date())
            st.markdown(f'<div class="kafle"><div><b>{ost["poziom"]}</b>ostatni wynik</div>'
                        f'<div><b>{ost["czas"]:%d.%m.%Y}</b>kiedy</div><div><b>{termin:%d.%m}</b>następny test</div></div>'
                        f'<p class="ex">{html.escape(tp.rada(ost["poziom"]))}</p>', unsafe_allow_html=True)
            if not tp.czy_pora(ost["czas"].date(), dzis):
                st.caption(f"Kolejny test najlepiej po {termin:%d.%m.%Y}: po miesiącu nauki różnica jest widoczna. "
                           "Możesz zrobić go wcześniej, ale wynik może być zawyżony, bo pamiętasz pytania.")
        if st.button("Zacznij test", key="tp_start", width="stretch"):
            q.tp_pytania, q.tp_odp = tp.uloz(tp.wczytaj(), random.Random()), None
            q.tp_zapisany = False
            st.rerun()
        if len(h) > 1:
            st.altair_chart(wykres_poziomu(h), width="stretch")
        return

    pytania_t = q.tp_pytania
    if q.tp_odp is None:
        st.markdown("#### Test poziomujący")
        st.caption("Pytania są coraz trudniejsze. Jeśli nie znasz odpowiedzi, zostaw puste: zgadywanie zawyża wynik.")
        with st.form("tp_form", border=False):
            # numer pogrubiony (bez tego „1.” zrobiłoby z etykiety listę), luka jako kropki (___ to w markdown podkreślenie)
            odp = [st.radio(f"**{n}.** {p['zdanie'].replace('___', '……')}", range(4), index=None, key=f"tp_{p['id']}",
                            format_func=lambda k, p=p: p["opcje"][k]) for n, p in enumerate(pytania_t, 1)]
            if st.form_submit_button("Zakończ i sprawdź", width="stretch"):
                q.tp_odp = odp
                st.rerun()
        return

    wyniki_p = tp.wyniki_poziomow(pytania_t, q.tp_odp)
    poziom_t = tp.poziom_cefr(wyniki_p)
    dobre = sum(w[0] for w in wyniki_p.values())
    if not q.tp_zapisany:
        zapisz_test_poziomujacy(con, poziom_t, dobre, len(pytania_t),
                                json.dumps({k: list(v) for k, v in wyniki_p.items()}))
        zapisz_xp(con, "poziomujacy", tp.XP_ZA_TEST)
        q.tp_zapisany = True
    nauka = tp.poziom_nauki(poziom_t)
    if nauka != poziom:
        if st.button(f"Ucz się od teraz na poziomie {nauka} (słówka, lekcje i zadania pod Twój wynik)",
                     key="tp_ustaw", type="primary", width="stretch"):
            q._poziom_nowy = nauka
            st.rerun()
    else:
        st.caption(f"Materiały są już ustawione na poziom {nauka}, dopasowany do Twojego wyniku.")
    st.markdown(f'<div class="karta"><span class="kat">Twój poziom</span><p class="pl">{poziom_t}</p>'
                f'<p class="ex">{html.escape(tp.rada(poziom_t))}</p></div>'
                + '<div class="kafle">' + "".join(f'<div><b>{d} / {w}</b>{p}</div>' for p, (d, w) in wyniki_p.items())
                + f'<div><b>+{tp.XP_ZA_TEST}</b>XP</div></div>', unsafe_allow_html=True)
    st.caption("Poziom jest zaliczony od 6 z 10 dobrych odpowiedzi, ale tylko gdy zaliczone są niższe. "
               "Plus (np. B1+) znaczy, że następny poziom masz już w połowie.")
    bledy = [(n, p, o) for n, (p, o) in enumerate(zip(pytania_t, q.tp_odp), 1) if o != p["poprawna"]]
    if bledy:
        with st.expander(f"Błędy z wyjaśnieniami ({len(bledy)})"):
            wiersze = "".join(
                f'<tr class="blad"><td class="prawo">{n}</td><td>{html.escape(p["zdanie"]).replace("___", "<span class=ty-dobrze>" + html.escape(p["opcje"][p["poprawna"]]) + "</span>")}'
                f'<br><small>Ty: <span class="ty-zle">{html.escape(p["opcje"][o]) if o is not None else "—"}</span> · {p["poziom"]} · '
                f'{html.escape(p["wyjasnienie"])}'
                + (f'<br><i>{html.escape(p["zdanie_pl"])}</i>' if p.get("zdanie_pl") else "")
                + '</small></td></tr>' for n, p, o in bledy)
            st.markdown(f'<table class="lista">{wiersze}</table>', unsafe_allow_html=True)
    h = testy_poziomujace(con)
    if len(h) > 1:
        st.altair_chart(wykres_poziomu(h), width="stretch")
    def wroc() -> None:
        for k in ("tp_pytania", "tp_odp"):
            q.pop(k, None)
    st.button("Wróć", key="tp_koniec", width="stretch", on_click=wroc)


def wybierz_sekcje(klucz: str) -> None:
    if st.session_state[klucz] is not None:
        st.session_state.wybrana = st.session_state[klucz]


def idz_do(nazwa: str) -> None:
    """Przejście do sekcji z przycisku na stronie (np. z mapy na ekranie Dziś)."""
    st.session_state.wybrana = nazwa


q_ = st.session_state
if "wybrana" not in q_:
    q_.wybrana = z_adresu(st.query_params.get("sekcja"))
# Renderuje się tylko wybrana sekcja. Menu stałe (z boku albo na górze), nad treścią zakładki sekcji z tego działu.
sekcja = q_.wybrana
grupa = grupa_sekcji(sekcja)
q_.setdefault("ostatnie_w_grupie", {})[grupa] = sekcja
st.query_params["sekcja"] = do_adresu(sekcja)
stan_pd = q_.get("pd_stan") or {}
skupienie = (sekcja == "Dziś" and "l_zadania" in q_) or (sekcja == "Podręcznik" and stan_pd.get("etap") in ("cwiczenia", "test"))
if skupienie:  # w trakcie zadań tylko zadanie; nagłówek ukryty stylem, bo jego kontrolki muszą trzymać stan
    st.markdown("<style>.st-key-naglowek { display: none; }</style>", unsafe_allow_html=True)
else:
    with st.container(key="nawigacja"):
        for grupa_n, (napis_n, ikona_n) in NAWIGACJA.items():
            cel_n = "Menu" if grupa_n is None else GRUPY[grupa_n][0] if grupa_n == "Start" else \
                q_.ostatnie_w_grupie.get(grupa_n, GRUPY[grupa_n][0])
            st.button(napis_n, icon=f":material/{ikona_n}:", key=f"naw_{ikona_n}", width="stretch", on_click=idz_do,
                      args=(cel_n,), type="primary" if grupa_n == grupa else "secondary")
    if grupa is not None:
        klucz_menu = f"menu_{do_adresu(GRUPY[grupa][0])}"
        q_[klucz_menu] = sekcja
        st.segmented_control("Sekcja", GRUPY[grupa], key=klucz_menu, on_change=wybierz_sekcje, args=(klucz_menu,),
                             label_visibility="collapsed")
        if sekcja != "Dziś":
            st.markdown(f'<p class="opis-sekcji">{html.escape(OPISY[sekcja])}</p>', unsafe_allow_html=True)

if sekcja == "Menu":
    menu_glowne()
elif sekcja == "Dziś":
    ekran_dzis()

elif sekcja == "Podręcznik":
    podrecznik()
elif sekcja == "Kurs":
    kurs()
elif sekcja == "Czytanie":
    czytanie()
elif sekcja == "Pisownia":
    pisownia()
elif sekcja == "Słówka":
    talia("slowka", slowka, "slowo", "tlumaczenie", "slowo", "przyklad")
elif sekcja == "Moje słówka":
    moj_notatnik()
elif sekcja == "Zdania":
    talia("zdania", zdania, "en", "pl", "en", None)
elif sekcja == "Dialogi":
    dialogi()
elif sekcja == "Trening":
    trening()
elif sekcja == "Gramatyka":
    lekcja_gramatyki()
elif sekcja == "Słowotwórstwo":
    slowotworstwo()
elif sekcja == "Phrasal verbs":
    phrasal_verbs()
elif sekcja == "Słuchanie i wymowa":
    cwiczenie = st.segmented_control("Ćwiczenie", ["Dyktando", "Zrozum ze słuchu", "Czytaj na głos (wymowa)"], default="Dyktando",
                                     key="sl_tryb", label_visibility="collapsed")
    if cwiczenie == "Czytaj na głos (wymowa)":
        czytaj_na_glos()
    elif cwiczenie == "Zrozum ze słuchu":
        zrozum_ze_sluchu()
    else:
        dyktando()
elif sekcja == "Quiz":
    quiz()
elif sekcja == "Rozmowa":
    if klient_ai() is not None and st.segmented_control(
            "Tryb", ["Pytania z bazy", "Rozmowa z AI-rekruterem"], default="Pytania z bazy",
            key="tryb_rozmowy", label_visibility="collapsed") == "Rozmowa z AI-rekruterem":
        rozmowa_z_ai()
    else:
        probna_rozmowa()
elif sekcja == "Egzamin":
    egzamin()
elif sekcja == "B2 First":
    b2_first()
elif sekcja == "Pisanie":
    pisanie()
elif sekcja == "Mówienie":
    mowienie()
elif sekcja == "Test poziomujący":
    test_poziomujacy()
elif sekcja == "Moje błędy":
    moje_bledy_ekran()
else:
    postepy(_p)
# ustawienia zapamiętane w adresie, żeby przetrwały odświeżenie strony
st.query_params["limit_nowych"] = st.session_state.limit_nowych
st.query_params["cel_dzienny"] = st.session_state.cel_dzienny
