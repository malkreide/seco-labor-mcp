"""Die Messung «2xx ohne JSON» steht an zwei Stellen — sie muessen uebereinstimmen.

Der Abschnitt «Und ein 200 kann gar keine Antwort auf die Frage sein» in
`CLAUDE.md` und der Docstring des Waechters
`test_zuerich_ist_weiterhin_zurueckgezogen` nennen dieselben Zahlen: zwei
Antwortlaengen, ihre Differenz, die Statuscodes der Nachstellung und — seit dem
21.12.2026, als die Quelle die Frage beantwortet hat — die beiden 4xx-Codes,
mit denen sie den Datensatz absagt. Zwei Stellen mit derselben Zahl driften
auseinander, sobald eine davon nachgezogen wird und die andere nicht — und
nichts wird dabei rot.

Dieselbe Klasse wie `tests/test_codex_tabellen_doku.py` und
`tests/test_handgriff_zahlen_doku.py`: Gegatet wird nicht, ob die Aussage
stimmt, sondern dass die Datei sich nicht selbst widerspricht.

WAS HIER NICHT GEPRUEFT WIRD
----------------------------
Ob opendata.swiss heute noch so antwortet. Das misst der Live-Waechter, und
nur er. Die Zahlen hier sind eine Aufzeichnung vom 13.12.2026, am 21.12.2026
unveraendert nachgemessen, und sollen sich nicht mit der Quelle aendern — aendert sich die Quelle, kommt eine neue
Messung dazu, und dann ist diese hier Vergangenheit und bleibt stehen.

WARUM DIE DIFFERENZ MITGEPRUEFT WIRD
------------------------------------
Sie ist die einzige Zahl des Abschnitts, die aus den anderen folgt. Eine
Laenge nachzuziehen und die Differenz stehen zu lassen ist die wahrschein-
lichste Drift, und sie ist die einzige, die ein Test rechnen kann.
"""

from __future__ import annotations

import pathlib
import re

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_CLAUDE_MD = _ROOT / "CLAUDE.md"
_LIVE = _ROOT / "tests" / "test_live.py"
_SHAPE = _ROOT / "tests" / "test_response_shape.py"

# Schweizer Tausendertrennung — so stehen die Laengen in beiden Dateien.
_LAENGE = re.compile(r"\b\d{1,3}'\d{3}\b")

# Die Schleifenkoepfe der Nachstellung. Die Codes werden *aus ihr gelesen* und
# nicht hier aufgezaehlt: Eine Liste an dieser Stelle waere eine dritte Stelle,
# die driften kann, und genau das soll der Test ja verhindern.
_SCHLEIFE = re.compile(r"for code in \(([\d,\s]+)\):")

# Nur die Zahlen der Aufzaehlung hinter «Nachgestellt über», nicht jede
# dreistellige Zahl des Abschnitts. Erste Fassung dieses Tests prüfte jeden
# Code als blosse Teilzeichenkette — und bestand deshalb aus dem falschen
# Grund: `302` steht im Abschnitt auch in «`bfs.admin.ch` (302)», `403` auch in
# «nginx-403». Aufgefallen ist das erst der Gegenprobe, die einen Code aus der
# Aufzaehlung nahm und nichts fallen sah.
_AUFZAEHLUNG = re.compile(r"Nachgestellt über ([^—]+)—")

# Die Codes, mit denen `ckan.opendata.swiss` den zurueckgezogenen Datensatz
# absagt. Im Abschnitt stehen sie fett, im Waechter als Tupel — zwei Stellen,
# dieselbe Messung.
_FETT = re.compile(r"\*\*(\d{3})\*\*")
_TUPEL = re.compile(r"status_code in \(([\d,\s]+)\)")


def _abschnitt(text: str, anfang: str, ende: str) -> str:
    """Den Bereich zwischen zwei Markierungen, oder laut scheitern.

    Kein `find`-Default: Ein Erkenner, der bei verschobener Markierung still
    den ganzen Text zurueckgibt, misst etwas anderes als gemeint und faellt
    nie auf.
    """
    i = text.find(anfang)
    assert i != -1, f"Anfangsmarkierung nicht gefunden: {anfang!r}"
    j = text.find(ende, i + len(anfang))
    assert j != -1, f"Endmarkierung nicht gefunden: {ende!r}"
    return text[i:j]


def _md_abschnitt() -> str:
    return _abschnitt(
        _CLAUDE_MD.read_text(encoding="utf-8"),
        "**Und ein 200 kann gar keine Antwort auf die Frage sein.**",
        "**Dieselbe Falle bei einer Konfigurationsoption:",
    )


def _waechter_docstring() -> str:
    return _abschnitt(
        _LIVE.read_text(encoding="utf-8"),
        "async def test_zuerich_ist_weiterhin_zurueckgezogen",
        '"""\n        with pytest.raises(',
    )


def _laengen(text: str) -> list[int]:
    return sorted({int(t.replace("'", "")) for t in _LAENGE.findall(text)})


def test_beide_stellen_nennen_ueberhaupt_laengen() -> None:
    """Kontrolle vor der Messung: Ein Erkenner ohne Treffer prueft nichts."""
    md = _laengen(_md_abschnitt())
    waechter = _laengen(_waechter_docstring())
    assert len(md) == 2, f"CLAUDE.md nennt {len(md)} Laengen statt zwei: {md}"
    assert len(waechter) == 2, f"Der Waechter nennt {len(waechter)} Laengen statt zwei: {waechter}"


def test_die_beiden_stellen_nennen_dieselben_laengen() -> None:
    """Das eigentliche Gate: CLAUDE.md gegen den Docstring des Waechters."""
    md = _laengen(_md_abschnitt())
    waechter = _laengen(_waechter_docstring())
    assert md == waechter, (
        f"CLAUDE.md nennt {md}, der Waechter in tests/test_live.py nennt "
        f"{waechter}. Eine der beiden Stellen ist nachgezogen worden und die "
        "andere nicht."
    )


def test_die_genannte_differenz_stimmt() -> None:
    """Die einzige Zahl des Abschnitts, die aus den anderen folgt."""
    abschnitt = _md_abschnitt()
    kleiner, groesser = _laengen(abschnitt)
    differenz = groesser - kleiner
    # Auf eine Zeile bringen: Der Umbruch faellt im Fliesstext irgendwohin, und
    # ohne diesen Schritt misst der Test die Zeilenlaenge statt die Aussage.
    einzeilig = " ".join(abschnitt.split())
    assert f"{differenz} Byte verschieden lang" in einzeilig, (
        f"Aus {groesser} und {kleiner} folgt eine Differenz von {differenz}; "
        "so steht sie nicht im Abschnitt."
    )


def _nachgestellte_codes() -> list[int]:
    """Die Codes, ueber die die Nachstellung wirklich laeuft."""
    shape = _SHAPE.read_text(encoding="utf-8")
    probe = _abschnitt(
        shape,
        "def test_a_redirect_never_reaches_the_guard(",
        "\ndef ",
    )
    codes: set[int] = set()
    for gruppe in _SCHLEIFE.findall(probe):
        codes.update(int(z) for z in gruppe.replace(" ", "").split(",") if z)
    return sorted(codes)


def _genannte_codes() -> list[int]:
    """Die Codes, die der Abschnitt als nachgestellt ausgibt."""
    einzeilig = " ".join(_md_abschnitt().split())
    treffer = _AUFZAEHLUNG.search(einzeilig)
    assert treffer, "Der Abschnitt nennt keine Aufzaehlung hinter «Nachgestellt über»."
    return sorted(int(z) for z in re.findall(r"\b\d{3}\b", treffer.group(1)))


def test_die_nachstellung_laeuft_ueberhaupt_ueber_codes() -> None:
    """Kontrolle vor der Messung, auf beiden Seiten."""
    nachgestellt = _nachgestellte_codes()
    genannt = _genannte_codes()
    assert len(nachgestellt) >= 4, (
        f"Nachstellung liefert nur {nachgestellt} — Erkenner greift nicht"
    )
    assert len(genannt) >= 4, f"Abschnitt nennt nur {genannt} — Erkenner greift nicht"


def test_der_abschnitt_nennt_genau_die_nachgestellten_statuscodes() -> None:
    """Die tragende Annahme ist gegatet — der Abschnitt muss dasselbe nennen.

    Stuende `raise_for_status()` nicht davor oder liesse es 3xx durch, waere
    «2xx ohne JSON» die falsche Diagnose: Ein leerer Umleitungskoerper ergibt
    denselben Parser-Fehler. Nachgestellt ist das in
    `test_a_redirect_never_reaches_the_guard`.

    Verglichen werden die Codes der Schleifenkoepfe mit denen der Aufzaehlung
    im Abschnitt — nicht als Teilzeichenketten irgendwo im Text. Die erste
    Fassung tat das und bestand deshalb aus dem falschen Grund.
    """
    nachgestellt = _nachgestellte_codes()
    genannt = _genannte_codes()
    assert genannt == nachgestellt, (
        f"Der Abschnitt gibt {genannt} als nachgestellt aus, nachgestellt sind "
        f"aber {nachgestellt}. Eine der beiden Stellen ist nachgezogen worden "
        "und die andere nicht."
    )


def _rueckzug_abschnitt() -> str:
    """Der Absatz, der die Absage der Quelle beziffert."""
    return _abschnitt(
        _CLAUDE_MD.read_text(encoding="utf-8"),
        "**Zehn Tage später ist die Frage beantwortet",
        "**Und die Verpackung hängt an einer eigenen Kopfzeile.**",
    )


def _abgesagt_laut_abschnitt() -> list[int]:
    """Die 4xx-Codes des Absatzes — nicht jede dreistellige Zahl darin.

    Gelesen wird nur, was fett ausgezeichnet ist: Der Absatz nennt daneben
    auch 200 und 302, und die sind die Antwort des *anderen* Hosts.
    """
    return sorted({int(c) for c in _FETT.findall(_rueckzug_abschnitt()) if c.startswith("4")})


def _abgesagt_laut_waechter() -> list[int]:
    treffer = _TUPEL.search(_LIVE.read_text(encoding="utf-8"))
    assert treffer, "der Waechter prueft keinen Statuscode mehr — Erkenner pruefen"
    return sorted(int(z) for z in treffer.group(1).replace(" ", "").split(",") if z)


def test_beide_stellen_nennen_ueberhaupt_absagecodes() -> None:
    """Kontrolle vor der Messung, auf beiden Seiten."""
    abschnitt = _abgesagt_laut_abschnitt()
    waechter = _abgesagt_laut_waechter()
    assert len(abschnitt) == 2, f"der Absatz nennt {abschnitt} statt zweier 4xx-Codes"
    assert len(waechter) == 2, f"der Waechter prueft {waechter} statt zweier Codes"


def test_der_waechter_akzeptiert_genau_die_abgesagten_codes() -> None:
    """Prosa gegen Zusicherung: Der Waechter muss dieselben Codes tragen.

    Faellt der Absatz auf einen anderen Code zurueck — etwa weil der Kanton
    den Datensatz loescht statt ihn zu sperren und aus dem 403 ein 404 wird —,
    dann prueft der Waechter weiter einen Zustand, den die Quelle nicht mehr
    hat. Gruen bliebe er trotzdem, weil er beide Codes akzeptiert; gemerkt
    haette es niemand. Diese Zusicherung merkt es.
    """
    abschnitt = _abgesagt_laut_abschnitt()
    waechter = _abgesagt_laut_waechter()
    assert abschnitt == waechter, (
        f"CLAUDE.md nennt {abschnitt} als Absage der Quelle, der Waechter in "
        f"tests/test_live.py akzeptiert {waechter}. Eine der beiden Stellen ist "
        "nachgezogen worden und die andere nicht."
    )
