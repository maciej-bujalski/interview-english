from interview_english.wymowa import przycisk_html


def test_tekst_jest_bezpiecznie_wstawiony_do_js():
    html = przycisk_html("It's \"done\" </script>", "#fff", "#000")
    assert "</script>\"" not in html  # nie da się zamknąć skryptu z tekstu
    assert "speechSynthesis" in html and "en-GB" in html


def test_przycisk_bez_ramki_ma_bezpieczny_atrybut_z_tekstem():
    from interview_english.wymowa import SKRYPT_ODSLUCHU, przycisk_bez_ramki

    html = przycisk_bez_ramki('It\'s "done" <b>', 0.8)
    assert html.startswith('<button class="sluchaj"') and "<b>" not in html
    assert 'data-tekst="It&#x27;s &quot;done&quot; &lt;b&gt;"' in html  # nie da się wyjść z atrybutu
    assert 'data-tempo="0.8"' in html and "onclick" not in html
    assert "button.sluchaj" in SKRYPT_ODSLUCHU and "en-GB" in SKRYPT_ODSLUCHU
