"""Die CKAN-Hülle wird bestätigt, nicht angenommen (FID-006).

Sechs Werkzeuge lasen die Trefferliste mit zwei Defaults hintereinander:

    datasets = search_result.get("result", {}).get("results", [])

Fällt `result` weg — weil opendata.swiss seine Antwort umbaut oder die Anfrage
nie richtig war —, war `datasets` leer, und die Werkzeuge antworteten «Keine
SECO-Datensätze für '<Suche>' gefunden» samt Vorschlägen für andere
Suchbegriffe. Für das Modell ist das nicht davon zu unterscheiden, dass es zu
dieser Anfrage wirklich nichts gibt — und der Vorschlag, es mit
«Arbeitslosigkeit» statt «Kurzarbeit» zu versuchen, macht den Ausfall noch
überzeugender.

Fünf der sechs Stellen sahen das `success`-Envelope dabei gar nicht erst an.

Der Portfolio-Durchlauf am 2026-08-07 fand acht Server, die mit CKAN sprechen;
alle acht prüfen das `success`-Envelope irgendwo, sieben defaulteten `result`
danach.
"""

import httpx
import pytest
import respx

from seco_labor_mcp.server import (
    CKAN_BASE,
    DatasetSearchInput,
    UpstreamSchemaError,
    _ckan_get_dataset,
    _ckan_json,
    _ckan_result,
    _ckan_results,
    _einzeilig,
    _to_execution_error,
    seco_search_datasets,
)


def _mock(payload):
    return respx.get(f"{CKAN_BASE}/package_search").mock(
        return_value=httpx.Response(200, json=payload)
    )


# --- Die Helfer --------------------------------------------------------------


def test_a_missing_result_raises_instead_of_returning_nothing():
    with pytest.raises(UpstreamSchemaError):
        _ckan_results({"success": True, "help": "…"})


def test_the_message_names_the_keys_that_are_actually_there():
    """Ohne die vorhandenen Schlüssel ist der nächste Schritt Raten."""
    with pytest.raises(UpstreamSchemaError) as excinfo:
        _ckan_results({"success": True, "help": "…", "payload": {}})
    message = str(excinfo.value)
    assert "'help'" in message and "'payload'" in message, message
    assert "package_search" in message
    assert "keine Leermenge" in message


def test_a_result_without_results_is_rejected():
    """Die Ebene darunter zählt genauso.

    CKAN liefert `results` auch bei null Treffern. Fehlt es, ist das eine
    andere Antwort und keine leere Suche.
    """
    with pytest.raises(UpstreamSchemaError) as excinfo:
        _ckan_results({"result": {"count": 0}})
    assert "results" in str(excinfo.value)


def test_a_non_object_response_is_rejected():
    with pytest.raises(UpstreamSchemaError) as excinfo:
        _ckan_results(["unerwartet", "liste"])
    assert "list" in str(excinfo.value)


def test_an_empty_hit_list_is_still_a_normal_answer():
    """Ein Wächter, der die echte Leermenge mitfängt, wird abgeschaltet.

    Bestätigt wird die **Anwesenheit** von `results`, nicht sein Inhalt.
    """
    assert _ckan_results({"result": {"results": [], "count": 0}}) == []


def test_the_dataset_helper_confirms_the_root_too():
    """`package_show` liest denselben Wurzelpfad mit demselben Default."""
    assert _ckan_result({"result": {"title": "x"}}, "package_show") == {"title": "x"}
    with pytest.raises(UpstreamSchemaError):
        _ckan_result({"success": True}, "package_show")


# --- Wohin der Fehler geht ---------------------------------------------------


def test_a_schema_error_is_not_an_execution_error():
    """Die Einordnung ist die eigentliche Entscheidung.

    `_to_execution_error` gibt für Ausführungsfehler eine Zeichenkette an das
    Modell zurück, damit es etwas anderes versuchen kann. Bei einer
    Formänderung gibt es nichts anderes zu versuchen — ein anderer Suchbegriff
    hilft nicht. Der Typ ist `_to_execution_error` deshalb unbekannt und wird
    weitergereicht, sodass FastMCP daraus `isError: true` macht (OBS-001).
    """
    with pytest.raises(UpstreamSchemaError):
        _to_execution_error(UpstreamSchemaError("Antwort ohne `result`."))


# --- Am Werkzeug -------------------------------------------------------------


@pytest.mark.asyncio
@respx.mock
async def test_the_search_tool_reports_a_shape_change_instead_of_no_hits():
    """Die Zusage dort, wo der Nutzer sie merkt.

    Vorher: «Keine SECO-Datensätze für 'kurzarbeit' gefunden» plus vier
    Vorschläge — die exakt gleiche Antwort wie bei einer korrekten Suche ohne
    Treffer.
    """
    _mock({"success": True, "help": "https://opendata.swiss/api/3/"})
    with pytest.raises(UpstreamSchemaError):
        await seco_search_datasets(DatasetSearchInput(query="kurzarbeit"))


@pytest.mark.asyncio
@respx.mock
async def test_a_real_empty_search_still_suggests_other_terms():
    """Die Gegenrichtung, und sie ist die wichtigere Hälfte.

    `results: []` ist eine Aussage der Quelle. Genau diese Antwort muss
    weiterhin die freundliche Vorschlagsliste ergeben.
    """
    _mock({"success": True, "result": {"results": [], "count": 0}})
    out = await seco_search_datasets(DatasetSearchInput(query="gibtesnicht"))
    assert "Keine Datensätze" in out
    assert "Arbeitslosigkeit" in out


# --- Ein 2xx ohne JSON -------------------------------------------------------
#
# Am 11. und 12.12.2026 war die geplante Live-Suite rot, und uebrig blieb
# `JSONDecodeError: Expecting value: line 1 column 1 (char 0)`. Weil
# `raise_for_status()` genau die 2xx durchlaesst, heisst das: Die Quelle hat
# mit Erfolg geantwortet und keinen JSON-Koerper geschickt. Die Meldung sagte
# das nicht — sie nannte weder Quelle noch Status noch Inhaltstyp.


def _antwort(code, body, ctype, mit_location=False):
    kopf = {"content-type": ctype}
    if mit_location:
        kopf["location"] = "https://example.invalid/"
    return httpx.Response(
        code,
        content=body,
        headers=kopf,
        request=httpx.Request("GET", f"{CKAN_BASE}/package_show"),
    )


def test_a_2xx_without_json_names_the_answer_instead_of_the_parser():
    seite = b"<html>\n<head><title>403 Forbidden</title></head>\n<body>\n</body>\n</html>\n"
    with pytest.raises(UpstreamSchemaError) as excinfo:
        _ckan_json(_antwort(200, seite, "text/html"), "package_show")
    message = str(excinfo.value)
    assert "package_show" in message
    assert "HTTP 200" in message, message
    assert "text/html" in message, message
    assert str(len(seite)) in message, message
    assert "403 Forbidden" in message, message


def test_an_empty_2xx_body_is_named_as_empty_and_not_as_html():
    """Die Parser-Meldung kann die beiden Faelle nicht trennen, diese schon.

    `Expecting value: line 1 column 1 (char 0)` kommt sowohl bei einem
    HTML-Koerper als auch bei einem leeren. Genau deshalb steht hier nicht
    eine Vermutung in der Meldung, sondern Laenge und Inhaltstyp — und die
    beiden Meldungen muessen sich unterscheiden.
    """
    leer = _antwort(204, b"", "text/html")
    html = _antwort(200, b"<html></html>", "text/html")
    with pytest.raises(UpstreamSchemaError) as a:
        _ckan_json(leer, "package_show")
    with pytest.raises(UpstreamSchemaError) as b:
        _ckan_json(html, "package_show")
    assert "(leer)" in str(a.value), str(a.value)
    assert "0 Byte" in str(a.value), str(a.value)
    assert str(a.value) != str(b.value)


def test_a_redirect_never_reaches_the_guard():
    """Die tragende Annahme des Helfers, einzeln geprueft.

    Stuende `raise_for_status()` nicht davor oder liesse es 3xx durch, waere
    «2xx ohne JSON» die falsche Diagnose: Ein leerer Umleitungskoerper ergibt
    denselben Parser-Fehler. Gemessen an httpx 0.28.1 und 0.29.0 wirft
    `raise_for_status` fuer alles, was nicht `is_success` ist.
    """
    for code in (301, 302, 307, 403, 500):
        resp = _antwort(code, b"", "text/html", mit_location=300 <= code < 400)
        with pytest.raises(httpx.HTTPStatusError):
            resp.raise_for_status()
    # Und die Gegenrichtung: 2xx kommt durch, auch 204.
    for code in (200, 204):
        _antwort(code, b'{"success": true}', "application/json").raise_for_status()


def test_the_excerpt_is_one_line_and_bounded():
    """Eine Fehlerseite kann Kilobytes gross sein und Zeilenumbrueche tragen."""
    auszug = _einzeilig("a\nb\tc\r\nd" + "x" * 500)
    assert "\n" not in auszug and "\t" not in auszug and "\r" not in auszug
    assert auszug.startswith("a b c d")
    assert len(auszug) <= 130, len(auszug)
    assert auszug.endswith("…")


def test_valid_json_still_passes_through():
    """Die Gegenrichtung, und sie ist die wichtigere Haelfte."""
    resp = _antwort(200, b'{"success": true, "result": {"id": "x"}}', "application/json")
    assert _ckan_json(resp, "package_show") == {
        "success": True,
        "result": {"id": "x"},
    }


@pytest.mark.asyncio
@respx.mock
async def test_the_dataset_helper_reports_a_html_body_instead_of_a_parser_error():
    """Derselbe Weg, den die Live-Suite genommen hat — bis zum Aufrufer."""
    respx.get(f"{CKAN_BASE}/package_show").mock(
        return_value=httpx.Response(
            200, content=b"<html><body>wartung</body></html>", headers={"content-type": "text/html"}
        )
    )
    with pytest.raises(UpstreamSchemaError) as excinfo:
        await _ckan_get_dataset("2be419d8-0dc5-4881-8e93-963d5a5cc772")
    message = str(excinfo.value)
    assert "HTTP 200" in message
    assert "wartung" in message
    # Ohne die Kennung bleibt offen, *welcher* Datensatz betroffen ist. Am
    # 13.12.2026 war genau das die Luecke: 19 von 21 Live-Tests gruen, zwei
    # rot, und welcher Kanton es war, stand in keinem Log.
    assert "2be419d8-0dc5-4881-8e93-963d5a5cc772" in message, message


def test_no_ckan_response_is_parsed_past_the_guard():
    """Eine vergessene Stelle halbiert die Zusage still.

    Geprueft wird die Regel und nicht eine feste Zahl von Fundstellen: **kein
    `.json()` direkt auf einer CKAN-Antwort.** Der Helfer selbst ist die
    einzige Stelle, die `resp.json()` rufen darf.
    """
    from pathlib import Path

    source = Path(__file__).parent.parent / "src" / "seco_labor_mcp" / "server.py"
    zeilen = source.read_text(encoding="utf-8").split("\n")
    treffer = [
        (i + 1, z)
        for i, z in enumerate(zeilen)
        if ".json()" in z and not z.lstrip().startswith("#")
    ]
    assert len(treffer) == 1, treffer
    nummer, zeile = treffer[0]
    assert "return resp.json()" in zeile, zeile
    # Und diese eine Stelle steht im Helfer, nicht irgendwo sonst. Gesucht
    # wird die umschliessende Funktion und nicht ein Fenster fester Groesse:
    # Ein Fenster bindet den Test an die Laenge des Docstrings darueber und
    # faellt beim naechsten Absatz, ohne dass an der Regel etwas anders waere.
    davor = [z for z in zeilen[: nummer - 1] if z.startswith("def ") or z.startswith("async def ")]
    assert davor, "keine umschliessende Funktion gefunden"
    assert davor[-1].startswith("def _ckan_json("), davor[-1]


# --- Dass alle sechs Suchstellen umgestellt sind -----------------------------


def test_every_search_tool_goes_through_the_helper():
    """Keine Suchstelle liest die Trefferliste an der Bestätigung vorbei.

    Eine davon zu vergessen halbiert die Zusage still: die betroffenen
    Werkzeuge verschlucken ihren CKAN-Fehler ohnehin (`except Exception:
    datasets = []`) und würden auch nach dem Fix nicht von selbst rot.

    Gezählt wird deshalb nicht mehr eine feste Zahl von Fundstellen — die
    änderte sich mit jedem Umbau, zuletzt von sechs auf drei, ohne dass an der
    Regel etwas anders wäre. Geprüft wird die Regel selbst: **jedem
    `_ckan_search(` folgt in den nächsten Zeilen ein `_ckan_results(`.**
    """
    from pathlib import Path

    source = Path(__file__).parent.parent / "src" / "seco_labor_mcp" / "server.py"
    zeilen = source.read_text(encoding="utf-8").split("\n")
    aufrufe = [
        i
        for i, z in enumerate(zeilen)
        if "await _ckan_search(" in z and not z.lstrip().startswith("#")
    ]
    assert aufrufe, "keine einzige Suchstelle gefunden — Test ins Leere gelaufen"
    for i in aufrufe:
        umgebung = "\n".join(zeilen[i : i + 6])
        assert "_ckan_results(" in umgebung, (
            f"Suchstelle in Zeile {i + 1} liest die Trefferliste ohne "
            f"`_ckan_results()`:\n{umgebung}"
        )
    assert '.get("result", {}).get("results", [])' not in "\n".join(zeilen)
