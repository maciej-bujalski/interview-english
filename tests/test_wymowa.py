from interview_english.wymowa import przycisk_html


def test_tekst_jest_bezpiecznie_wstawiony_do_js():
    html = przycisk_html("It's \"done\" </script>", "#fff", "#000")
    assert "</script>\"" not in html  # nie da się zamknąć skryptu z tekstu
    assert "speechSynthesis" in html and "en-GB" in html
