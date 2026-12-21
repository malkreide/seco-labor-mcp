"""Jeder externe Endpunkt, gefahren aus einer aufgezeichneten Antwort.

Die uebrige Suite arbeitet auf nachgebildeten Fixturen — `test_uvg.py` sagt das
in seinem eigenen Docstring: «Was diese Tests nicht koennen: eine falsche
Grundannahme fangen. Ein Mock bildet ab, was beim Schreiben erwartet wurde.»
Genau diese Luecke schliessen die Dateien hier: sie sind nicht nachgebildet,
sondern von der Quelle geholt, mit Datum.

Was handgeschrieben bleibt, bleibt es zu Recht: Timeouts, 5xx, ein kaputtes PDF.
Die lassen sich nicht auf Zuruf aufzeichnen.

Herkunft, Datum, Auswahlregel und SHA-256 je Datei stehen in
`tests/fixtures/PROVENANCE.md`; neu aufzeichnen mit
`python scripts/record_fixtures.py`.
"""

from __future__ import annotations

import datetime as dt
import io
import json
import re

import httpx
import pytest
import respx
from fixture_data import fixture_bytes, fixture_json, provenance, recorded_names

from seco_labor_mcp import kantone, sources, uvg
from seco_labor_mcp import server as _server_mod
from seco_labor_mcp.server import (
    CANTON_CODES,
    CKAN_BASE,
    DatasetDetailsInput,
    DatasetSearchInput,
    JobSeekersInput,
    ResponseFormat,
    UnemploymentInput,
    UvgBranchInput,
    YouthUnemploymentInput,
    seco_get_dataset,
    seco_get_job_seekers,
    seco_get_unemployment_overview,
    seco_get_uvg_by_branch,
    seco_get_youth_unemployment,
    seco_search_datasets,
)

# Jeder externe Endpunkt dieses Servers und die Fixture dazu. Ein Endpunkt ohne
# Aufzeichnung faellt in `test_jeder_endpunkt_hat_eine_aufzeichnung`.
ENDPUNKTE = {
    "ckan/package_search": "ckan_package_search.json",
    "ckan/package_show": "ckan_package_show.json",
    "ckan/package_show (gepinnte Jahresreihe)": "ckan_package_show_jahresreihe.json",
    "die XLS-Ressource der gepinnten Jahresreihe": "bfs_jahresreihe.xlsx",
    "unfallstatistik/schluesselzahlen_d.htm": "uvg_schluesselzahlen.html",
    "unfallstatistik/publikationen_d.htm": "uvg_publikationen.html",
    "unfallstatistik/Ts{yy}.pdf": "uvg_jahresbericht_ts26.pdf",
    "unfallstatistik/WirtKl_{scheme}_{noga}.pdf": "uvg_branche_buv_41.pdf",
}


# --------------------------------------------------------------------------
# Herkunft
# --------------------------------------------------------------------------


def test_provenance_nennt_ein_brauchbares_aufnahmedatum():
    """Eine Aufzeichnung ohne Datum ist eine undatierte Behauptung ueber die Quelle."""
    match = re.search(r"Aufgezeichnet am \*\*(\d{4}-\d{2}-\d{2})\*\*", provenance())
    assert match, "PROVENANCE.md nennt kein Aufnahmedatum im erwarteten Format"
    when = dt.date.fromisoformat(match.group(1))
    assert when <= dt.datetime.now(dt.UTC).date(), "Aufnahmedatum liegt in der Zukunft"


def test_jede_fixture_steht_in_der_provenance():
    """Sonst waechst der Ordner und der Nachweis bleibt zurueck."""
    text = provenance()
    fehlend = [n for n in recorded_names() if f"## `{n}`" not in text]
    assert not fehlend, f"ohne Eintrag in PROVENANCE.md: {fehlend}"


def test_jeder_provenance_block_hat_eine_fixture():
    """Die Gegenrichtung — und sie fehlte, bis sie gebraucht wurde.

    Der Test darueber faengt eine Datei ohne Eintrag. Ein Eintrag ohne Datei
    fiel niemandem auf: Am 2026-12-21 entfiel `kanton_zh.csv` mit dem
    Zuercher Adapter, und ohne diese Zusicherung haette der Nachweis weiter
    eine Aufzeichnung beschrieben, die es nicht mehr gibt — samt Pruefsumme,
    die niemand mehr nachrechnen kann. Dieselbe Klasse wie ein Register mit
    einem Kanton, den kein Adapter liest.
    """
    text = provenance()
    bloecke = set(re.findall(r"^## `([^`]+)`", text, flags=re.MULTILINE))
    assert bloecke, "PROVENANCE.md nennt gar keine Bloecke — Erkenner greift nicht"
    verwaist = sorted(bloecke - set(recorded_names()))
    assert not verwaist, f"Bloecke in PROVENANCE.md ohne Datei in tests/fixtures/: {verwaist}"


def test_jeder_endpunkt_hat_eine_aufzeichnung():
    """Bewacht die Regel selbst: eine aufgezeichnete Antwort je externem Endpunkt."""
    fehlend = sorted(set(ENDPUNKTE.values()) - set(recorded_names()))
    assert not fehlend, f"Endpunkte ohne Aufzeichnung: {fehlend}"


# --------------------------------------------------------------------------
# Die gepinnte BFS-Tabelle mit den SECO-Reihen
# --------------------------------------------------------------------------


def test_die_gepinnte_kennung_zeigt_auf_den_aufgezeichneten_datensatz():
    """Ein Literal-Register statt eines Namensabgleichs — und der Beleg dazu.

    Der Organisationsfilter war ein Namensabgleich und lief still ins Leere, als
    die Organisation verschwand. Die Kennung in `sources.py` ist dagegen eine
    UUID, und diese Zusicherung haelt sie gegen eine datierte Antwort der
    Quelle. Der Live-Test in `test_live.py` prueft dieselbe Kennung gegen die
    echte Quelle — zusammen ergibt das: verschwindet der Datensatz, wird ein
    Test rot statt eine Antwort leer.
    """
    ds = fixture_json("ckan_package_show_jahresreihe.json")["result"]
    assert ds["id"] == sources.JAHRESREIHE.ckan_id
    assert ds["name"] == sources.JAHRESREIHE.slug
    formate = {(r.get("format") or "").upper() for r in ds["resources"]}
    assert "XLS" in formate or "XLSX" in formate, (
        f"der Datensatz fuehrt keine Tabellenressource mehr: {sorted(formate)}"
    )


DEUTSCHE_MAPPE = "https://dam-api.bfs.admin.ch/hub/api/dam/assets/36346864/master"
FRANZOESISCHE_MAPPE = "https://dam-api.bfs.admin.ch/hub/api/dam/assets/36346867/master"


def test_der_datensatz_fuehrt_die_tabelle_zweimal():
    """Die Voraussetzung des naechsten Tests, an der Aufzeichnung belegt.

    Ohne diese Zusicherung prueft die Sprachwahl unten irgendwann nichts mehr:
    faellt die franzoesische Mappe aus dem Datensatz, waehlt auch ein
    reihenfolgeblinder Griff wieder richtig, und der Test bliebe gruen, ohne
    dass die Regel noch gilt.
    """
    ds = fixture_json("ckan_package_show_jahresreihe.json")["result"]
    mappen = [r for r in ds["resources"] if (r.get("format") or "").upper() in {"XLS", "XLSX"}]
    urls = {r["url"] for r in mappen}
    assert urls == {DEUTSCHE_MAPPE, FRANZOESISCHE_MAPPE}, urls
    sprachen = {r["url"]: _server_mod._ressourcensprachen(r) for r in mappen}
    assert "de" in sprachen[DEUTSCHE_MAPPE]
    assert "de" not in sprachen[FRANZOESISCHE_MAPPE]


@pytest.mark.parametrize("umgedreht", [False, True])
def test_die_mappe_wird_nach_sprache_gewaehlt_und_nicht_nach_reihenfolge(umgedreht):
    """Der Fehlschlag der Live-Laeufe vom 25. und 26.8.2026, offline nachgestellt.

    Beide Mappen tragen Format `XLS` und beide das Blatt `T3.3.0.1`; uebersetzt
    sind nur die Zeilenbeschriftungen. Wer die erste XLS-Ressource nimmt, liest
    die franzoesische, sobald CKAN sie zuerst nennt — und `parse_jahresreihe`
    meldet dann `Reihen nicht gefunden` mit franzoesischen Beschriftungen.
    Genau so stand es in beiden roten Laeufen.

    Der umgedrehte Fall ist die Gegenprobe: mit der alten Auswahl
    (`next(... format == XLS ...)`) faellt er, mit der Sprachwahl nicht.
    """
    ds = fixture_json("ckan_package_show_jahresreihe.json")["result"]
    if umgedreht:
        ds["resources"] = list(reversed(ds["resources"]))
    assert _server_mod._deutsche_xls_ressource(ds)["url"] == DEUTSCHE_MAPPE


def test_ohne_deutsche_mappe_wird_das_benannt_statt_uebersetzt_gelesen():
    """Verschwindet die deutsche Ausgabe, ist das eine benannte Ausnahme.

    Die franzoesische stillschweigend zu nehmen hiesse: ein Parser, der
    deutsche Beschriftungen sucht, laeuft auf uebersetzte — dieselbe leere
    Antwort, die dieser Server schon einmal hatte.
    """
    ds = fixture_json("ckan_package_show_jahresreihe.json")["result"]
    ds["resources"] = [r for r in ds["resources"] if r.get("url") == FRANZOESISCHE_MAPPE]
    with pytest.raises(_server_mod.UpstreamSchemaError, match="deutschsprachig"):
        _server_mod._deutsche_xls_ressource(ds)


def test_ohne_jede_sprachangabe_bleibt_nur_die_erste_mappe():
    """Wo die Quelle nichts sagt, gibt es nichts zu entscheiden.

    Kein Freibrief: Sobald *eine* Ressource eine Sprache nennt, greift der
    Test darueber. Diese Zusicherung haelt nur fest, dass ein Datensatz ohne
    jede Sprachangabe weiter bedient wird, statt an der neuen Regel zu
    scheitern.
    """
    ds = fixture_json("ckan_package_show_jahresreihe.json")["result"]
    for r in ds["resources"]:
        r["language"] = []
        r["title"] = ""
    mappen = [r for r in ds["resources"] if (r.get("format") or "").upper() == "XLS"]
    assert _server_mod._deutsche_xls_ressource(ds)["url"] == mappen[0]["url"]


def test_ohne_mappe_bleibt_es_bei_der_alten_meldung():
    """Kein Format-Rueckschritt: Fehlt jede Tabellenressource, sagt der Fehler das."""
    ds = fixture_json("ckan_package_show_jahresreihe.json")["result"]
    ds["resources"] = [
        r for r in ds["resources"] if (r.get("format") or "").upper() not in {"XLS", "XLSX"}
    ]
    with pytest.raises(_server_mod.UpstreamSchemaError, match="keine XLS-Ressource"):
        _server_mod._deutsche_xls_ressource(ds)


def test_die_drei_reihen_stehen_in_der_aufgezeichneten_tabelle():
    """Beschriftungen wörtlich, nicht über die Zeilenposition geraten."""
    daten = sources.parse_jahresreihe(fixture_bytes("bfs_jahresreihe.xlsx"))
    assert set(daten["series"]) == set(sources.REIHEN)
    for schluessel, praefix in sources.REIHEN.items():
        assert daten["labels"][schluessel].startswith(praefix)
    jahre = daten["years"]
    assert jahre == sorted(jahre) and len(jahre) > 20
    for schluessel, werte in daten["series"].items():
        assert werte, f"Reihe {schluessel} ist leer"
        assert set(werte) <= set(jahre)


def test_die_ilo_reihe_ist_nicht_die_registrierte():
    """Die Verwechslung, die dieser Umbau verhindern soll — an Zahlen.

    Beide Reihen stehen im selben Blatt untereinander und sehen dadurch
    vergleichbar aus. Wer die eine fuer die andere einsetzt, weil gerade nur
    die eine erreichbar ist, produziert eine Zahl, die plausibel aussieht und
    im Jahr 2000 um drei Viertel danebenliegt.
    """
    daten = sources.parse_jahresreihe(fixture_bytes("bfs_jahresreihe.xlsx"))
    registriert = daten["series"]["registrierte_arbeitslose"]
    ilo = daten["series"]["erwerbslose_ilo"]
    gemeinsam = sorted(set(registriert) & set(ilo))
    assert gemeinsam, "die beiden Reihen teilen keine Jahre"
    abstaende = [ilo[j] / registriert[j] for j in gemeinsam if registriert[j]]
    assert max(abstaende) > 1.3, (
        "die ILO-Reihe liegt nirgends deutlich ueber der registrierten — dann "
        "misst die Aufzeichnung nicht mehr, was dieser Test meint"
    )
    # Und die Stellensuchenden liegen ihrerseits ueber den Arbeitslosen: sie
    # schliessen Massnahmen und Zwischenverdienst ein.
    suchende = daten["series"]["registrierte_stellensuchende"]
    assert all(suchende[j] > registriert[j] for j in gemeinsam if j in suchende)


def test_die_tabelle_meldet_eine_formaenderung_statt_sie_zu_verschlucken():
    """Fehlt eine Reihe, ist eine benannte Ausnahme das Ergebnis, keine leere Reihe."""
    import openpyxl

    wb = openpyxl.load_workbook(io.BytesIO(fixture_bytes("bfs_jahresreihe.xlsx")))
    ws = wb[sources.JAHRESREIHE.blatt]
    for zeile in ws.iter_rows(max_row=12):
        if isinstance(zeile[0].value, str) and zeile[0].value.startswith(
            sources.REIHEN["registrierte_arbeitslose"]
        ):
            zeile[0].value = "Irgendetwas anderes"
            break
    puffer = io.BytesIO()
    wb.save(puffer)
    with pytest.raises(sources.TabelleNichtLesbarError, match="Registrierte Arbeitslose"):
        sources.parse_jahresreihe(puffer.getvalue())


@pytest.mark.parametrize("name", sorted(ENDPUNKTE.values()))
def test_jede_aufzeichnung_ist_nicht_leer(name):
    """Eine leere Aufzeichnung sieht aus wie eine gueltige und prueft nichts."""
    assert fixture_bytes(name), f"{name} ist leer — neu aufzeichnen"


# --------------------------------------------------------------------------
# CKAN — und der Befund, den nur eine Aufzeichnung datieren kann
# --------------------------------------------------------------------------


def test_der_filter_trifft_niemanden():
    """Der gepinnte Organisationsfilter schliesst zurzeit alles aus.

    Beide Aufzeichnungen stammen aus derselben Minute und derselben Suche; der
    einzige Unterschied ist `fq=organization:…`. Mit Filter null Treffer, ohne
    Filter mehrere tausend. Damit ist der Filter die Ursache und nicht die
    Suche, nicht das Netz und nicht die Quelle.

    Faellt dieser Test, weil die Organisation zurueck ist, ist das eine gute
    Nachricht — dann gehoert die Aufzeichnung erneuert und der Befund aus
    PROVENANCE.md gestrichen.
    """
    mit = fixture_json("ckan_package_search.json")
    ohne = fixture_json("ckan_package_search_ohne_organisation.json")
    assert mit["success"] is True, "die Quelle meldet Erfolg, nicht einen Fehler"
    assert mit["result"]["count"] == 0, (
        "der Organisationsfilter liefert wieder Treffer — Aufzeichnung erneuern "
        "und den Befund in PROVENANCE.md streichen"
    )
    assert ohne["result"]["count"] > 0, "ohne Filter antwortet derselbe Endpunkt normal"
    assert "staatssekretariat-fur-wirtschaft-seco" in provenance(), (
        "der Befund nennt die Organisation, auf die frueher gefiltert wurde"
    )


@respx.mock
async def test_die_suche_schickt_keinen_organisationsfilter_mehr():
    """Hält die Behebung fest, an der abgeschickten Anfrage.

    Der Filter war die Ursache des Ausfalls: ein Namensabgleich auf eine
    Organisation, die es nicht mehr gibt. Diese Zusicherung liest die
    tatsächlich gestellte Anfrage, nicht die Absicht — kehrt der Filter zurück,
    fällt sie, und zwar bevor wieder jede Suche leer antwortet.
    """
    route = respx.get(url__startswith=f"{CKAN_BASE}/package_search").mock(
        return_value=httpx.Response(
            200, json=fixture_json("ckan_package_search_ohne_organisation.json")
        )
    )
    antwort = await seco_search_datasets(DatasetSearchInput(query="arbeitslose kantone"))
    gestellt = str(route.calls.last.request.url)
    assert "organization" not in gestellt, f"die Suche filtert wieder: {gestellt}"
    assert "Keine Datensätze" not in antwort, antwort[:200]


@respx.mock
async def test_jeder_treffer_nennt_seinen_herausgeber():
    """Ohne Filter stammen die Treffer von anderen Häusern — das muss dranstehen.

    Die aufgezeichnete ungefilterte Suche liefert Datensätze des BFS, mehrerer
    Kantone und des liechtensteinischen Amts für Statistik. Sie unter der
    Überschrift «SECO-Datensätze» zu zeigen wäre genau die Verwechslung, die
    dieser Umbau behebt.
    """
    aufzeichnung = fixture_json("ckan_package_search_ohne_organisation.json")
    respx.get(url__startswith=f"{CKAN_BASE}/package_search").mock(
        return_value=httpx.Response(200, json=aufzeichnung)
    )
    antwort = await seco_search_datasets(DatasetSearchInput(query="arbeitslose", limit=5))
    assert "SECO-Datensätze" not in antwort, "die Treffer stammen nicht von SECO"
    assert "Herausgeber" in antwort
    herausgeber = {
        (ds.get("organization") or {}).get("name") for ds in aufzeichnung["result"]["results"][:5]
    }
    assert len(herausgeber) > 1, (
        "die Aufzeichnung führt nur einen Herausgeber — dann prüft dieser Test wenig"
    )


@respx.mock
async def test_datensatz_details_aus_der_aufzeichnung():
    """Der Befund, den diese Aufzeichnung als Absturz aufgedeckt hat.

    CKAN schickt `last_modified` mit — aber als `null`. Gemessen am 2026-08-14
    in **165 von 165** Ressourcen aus 38 Datensaetzen. `r.get("last_modified",
    "")` greift bei einem vorhandenen Schluessel nicht zum Vorgabewert, und das
    anschliessende `[:10]` lief auf `None`: `TypeError`, fuer jeden Datensatz
    mit Ressourcen. Der handgeschriebene Stub setzte dort einen String.

    Der Test faehrt das Tool an der echten Antwort und verlangt keinen Wert,
    sondern eine Antwort: das Datum fehlt, weil die Quelle keines schickt, und
    das ist die richtige Ausgabe — kein Absturz und keine Erfindung.
    """
    aufzeichnung = fixture_json("ckan_package_show.json")
    ressourcen = aufzeichnung["result"]["resources"]
    assert all(r.get("last_modified") is None for r in ressourcen), (
        "die Quelle fuellt `last_modified` wieder — dann prueft dieser Test nichts mehr"
    )
    respx.get(url__startswith=f"{CKAN_BASE}/package_show").mock(
        return_value=httpx.Response(200, json=aufzeichnung)
    )
    antwort = await seco_get_dataset(DatasetDetailsInput(dataset_id=aufzeichnung["result"]["name"]))
    assert not antwort.startswith("Error"), antwort[:200]
    assert ressourcen[0]["url"] in antwort, "die Ressourcen stehen in der Antwort"
    assert "Aktualisiert" in antwort, "das Datum des Datensatzes kommt aus `metadata_modified`"


def test_der_titel_kommt_als_sprachwoerterbuch():
    """Eine Form, die ein Stub leicht als blanken String geraten haette.

    `_extract_title` faengt beides ab — belegt ist erst hier, welche der beiden
    Formen die Quelle wirklich schickt.
    """
    ds = fixture_json("ckan_package_show.json")["result"]
    assert isinstance(ds["title"], dict), "CKAN liefert den Titel je Sprache"
    assert ds["title"].get("de"), "und mindestens die deutsche Fassung ist gefuellt"


# --------------------------------------------------------------------------
# unfallstatistik.ch — die Parser an der echten Quelle
# --------------------------------------------------------------------------


def test_schluesselzahlen_aus_der_aufzeichnung():
    """Die HTML-Tabelle, so wie sie ankommt — nicht so, wie ein Stub sie setzt."""
    ergebnis = uvg.parse_key_figures(
        fixture_bytes("uvg_schluesselzahlen.html").decode("utf-8-sig", errors="replace")
    )
    assert ergebnis["parsed"], ergebnis.get("reason")
    assert len(ergebnis["years"]) == 5, "die Quelle zeigt fuenf Jahresspalten"
    assert ergebnis["years"] == sorted(ergebnis["years"]), "aufsteigend, wie im Kopf"
    assert ergebnis["rows"], "und mindestens eine Datenzeile"


def test_die_luecken_verschieben_die_jahre_nicht():
    """Die meisten Zeilen sind kuerzer als der Tabellenkopf — und das ist richtig.

    Nicht jedes Jahr ist in jeder Zeile gefuellt: die Quelle setzt dort `&nbsp;`,
    und der Parser laesst die Zelle weg statt einen Wert zu erfinden. 16 der 21
    aufgezeichneten Zeilen fuehren deshalb vier statt fuenf Werte.

    Entscheidend ist, dass jeder verbliebene Wert **sein eigenes Jahr** behaelt.
    Die Aufzeichnung enthaelt beide Faelle: «Versicherte Betriebe» fehlt das
    juengste Jahr, «UV IV» das aelteste. Wuerde der Parser die Werte einfach von
    links auffuellen, stuende bei «UV IV» der Wert von 2022 unter 2021 — eine
    Zahl beim falschen Jahr, die kein Formfehler ist und die niemandem
    auffiele. Ein erfundener Stub haette ueberall volle Zeilen gesetzt und diese
    Frage nie gestellt.
    """
    ergebnis = uvg.parse_key_figures(
        fixture_bytes("uvg_schluesselzahlen.html").decode("utf-8-sig", errors="replace")
    )
    jahre = ergebnis["years"]
    vorne, hinten = 0, 0
    for zeile in ergebnis["rows"]:
        gelesen = [w["year"] for w in zeile["values"]]
        assert gelesen, f"{zeile['label']!r} ohne einen einzigen Wert"
        # Teilfolge in unveraenderter Reihenfolge: jeder Wert steht bei einem
        # Jahr des Kopfes, und die Reihenfolge bleibt.
        rest = iter(jahre)
        assert all(j in rest for j in gelesen), (
            f"{zeile['label']!r} liest {gelesen} — keine Teilfolge von {jahre}"
        )
        vorne += gelesen[0] != jahre[0]
        hinten += gelesen[-1] != jahre[-1]
    assert hinten, "keine Zeile ohne juengstes Jahr — dann prueft dieser Test nichts"
    assert vorne, (
        "keine Zeile ohne aeltestes Jahr — genau die widerlegt ein Auffuellen "
        "von links; ohne sie ist die Zusicherung nur halb"
    )


@pytest.mark.parametrize("tabelle", ["1.2", "2.4_BUV", "2.4_NBUV"])
def test_die_jahrestabellen_lesen_sich_aus_dem_echten_pdf(tabelle):
    """Alle drei Tabellen aus dem aufgezeichneten Jahresbericht.

    Der Parser verbindet Zahlen aus dem Layout-Modus mit Beschriftungen aus dem
    Textmodus. Ob das traegt, entscheidet die Satzweise des echten Dokuments —
    Silbentrennung, Leerzeichen in Zahlen, Sternchen — und keine nachgebildete
    Seite.
    """
    pdf = fixture_bytes("uvg_jahresbericht_ts26.pdf")
    ergebnis = uvg.parse_branch_table(
        uvg._pdf_pages(pdf, layout=True), uvg._pdf_pages(pdf), tabelle
    )
    assert ergebnis["parsed"], ergebnis.get("reason")
    assert ergebnis["rows"], "die Tabelle traegt Zeilen"
    spalten = uvg.TABLE_SPECS[tabelle]["columns"]
    assert all(set(spalten) <= set(r) for r in ergebnis["rows"]), (
        f"jede Zeile fuehrt alle Spalten {spalten}"
    )
    assert any(r["row_type"] == "branch" for r in ergebnis["rows"]), (
        "mindestens eine NOGA-Zeile — sonst hat die Verbindung ueber den Code nicht getragen"
    )
    assert ergebnis["printed_total"], "die gedruckte Total-Zeile gehoert dazu"


@pytest.mark.parametrize("tabelle", ["1.2", "2.4_BUV", "2.4_NBUV"])
def test_die_summenprobe_geht_auch_offline_auf(tabelle):
    """Die Summenprobe der Live-Suite, hier gegen die Aufzeichnung.

    Live allein reichte nicht. Ab pypdf 6.20.0 (2026-10-09) verfehlte 2.4 BUV
    das gedruckte Total um 256 536, und diese Datei blieb gruen: Sie pruefte,
    dass eine Total-Zeile da ist, nicht dass die Zeilen sich zu ihr addieren.
    Gesehen hat es erst der naechtliche Lauf. Ein Bruch, der aus dem Extraktor
    kommt und nicht aus der Quelle, gehoert in die CI des Pull Requests, der
    ihn einzieht.

    Exakt und nicht bloss in der Toleranz: Auf dieser Aufzeichnung geht die
    Probe in allen drei Tabellen auf 0 auf (gemessen 2026-10-14).
    """
    pdf = fixture_bytes("uvg_jahresbericht_ts26.pdf")
    ergebnis = uvg.parse_branch_table(
        uvg._pdf_pages(pdf, layout=True), uvg._pdf_pages(pdf), tabelle
    )
    check = ergebnis["totals_check"]
    assert check["available"], check.get("reason")
    assert check["match"], (
        f"Zeilen {check['sum_rows']} vs. gedrucktes Total {check['printed_total']} "
        f"(Delta {check['delta']})"
    )


# Das Raster der Jahrestabellen 1.2 und 2.4: drei Sektoren und 50
# Branchengruppen, in dieser Reihenfolge und Schreibweise im Textmodus der
# Aufzeichnung (Ts26.pdf, aufgezeichnet 2026-08-15). Alle drei Tabellen teilen
# es. Eine Liste und keine Untergrenze: Unter pypdf 6.19 kamen je Tabelle nur
# 47 Codes richtig an, «01» stand fuer «01 – 03», «05 – 09» fehlte ganz — und
# sowohl die Summenprobe als auch die Live-Untergrenze von 40 Zeilen hielten
# das fuer vollstaendig.
TS26_RASTER = [
    "I", "01 – 03",
    "II", "05 – 09", "10 – 12", "13 – 15", "16 – 18", "19 – 20", "21", "22 – 23",
    "24 – 25", "26", "27", "28", "29 – 30", "31 – 33", "35", "36 – 39", "41 – 42", "43",
    "III", "45", "46", "47", "49", "50 – 51", "52", "53", "55", "56", "58 – 60", "61",
    "62 – 63", "64", "65", "66", "68", "69", "70", "71", "72", "73 – 75", "77, 79 – 82",
    "78", "84", "85", "86", "87", "88", "90 – 93", "94 – 96", "97 – 98", "99",
]  # fmt: skip


@pytest.mark.parametrize(("tabelle", "unbekannt"), [("1.2", 0), ("2.4_BUV", 1), ("2.4_NBUV", 1)])
def test_die_jahrestabellen_kommen_vollstaendig_an(tabelle, unbekannt):
    """Jede Zeile des Rasters, mit vollem Code.

    Die Summenprobe addiert nur Sektoren und «Unbekannt». Ob darunter eine
    Branche fehlt oder einen abgeschnittenen Code traegt, sieht sie nicht —
    und eine Abfrage nach NOGA 05 fand dann nichts, ohne dass etwas rot wurde.
    """
    pdf = fixture_bytes("uvg_jahresbericht_ts26.pdf")
    ergebnis = uvg.parse_branch_table(
        uvg._pdf_pages(pdf, layout=True), uvg._pdf_pages(pdf), tabelle
    )
    zeilen = ergebnis["rows"]
    codes = [z["code"] for z in zeilen if z["row_type"] != "unknown"]
    fehlend = [c for c in TS26_RASTER if c not in codes]
    fremd = [c for c in codes if c not in TS26_RASTER]
    assert codes == TS26_RASTER, f"fehlend: {fehlend}, fremd: {fremd}"
    assert sum(z["row_type"] == "unknown" for z in zeilen) == unbekannt


# --------------------------------------------------------------------------
# Die Summenprobe haelt das Werkzeug an, nicht nur den Test
# --------------------------------------------------------------------------

# Die fuenf Zeilen, die ab 2026-10-10 unter pypdf 6.20 aus 2.4 BUV fielen. Aus
# dem echten Ergebnis entfernt statt nachgebildet: So steht genau der Zustand
# jener vier Tage auf dem Tisch, mit demselben Delta von -256 536.
VERLOREN_AB_10_10 = {"II", "41 – 42", "43", "III", "78"}


def _aufzeichnung_ist_die_aktuelle_ausgabe(monkeypatch) -> None:
    async def ausgabe():
        return 26, fixture_bytes("uvg_jahresbericht_ts26.pdf"), None

    monkeypatch.setattr(uvg, "resolve_latest_edition", ausgabe)


def _parser_mit_eingriff(monkeypatch, eingriff) -> None:
    """Der echte Parser, danach `eingriff(ergebnis)`, danach die Probe neu."""
    echt = uvg.parse_branch_table

    def parse(pages_layout, pages_text, table):
        ergebnis = echt(pages_layout, pages_text, table)
        eingriff(ergebnis)
        ergebnis["totals_check"] = uvg._totals_check(
            ergebnis["rows"], ergebnis["printed_total"], ergebnis["columns"][0]
        )
        return ergebnis

    monkeypatch.setattr(uvg, "parse_branch_table", parse)


def _wie_ab_10_10(ergebnis) -> None:
    ergebnis["rows"] = [z for z in ergebnis["rows"] if z.get("code") not in VERLOREN_AB_10_10]


async def test_bestandene_probe_liefert_das_raster(monkeypatch):
    """Positivkontrolle: Ohne Eingriff kommen alle Zeilen, und NOGA 42 findet
    die Sammelzeile «41 – 42»."""
    _aufzeichnung_ist_die_aktuelle_ausgabe(monkeypatch)
    raster = await uvg.uvg_by_branch_impl()
    assert raster["degraded"] is False
    assert raster["returned"] == len(TS26_RASTER) + 1  # plus «Unbekannt»
    treffer = await uvg.uvg_by_branch_impl(noga="42")
    assert [z["code"] for z in treffer["rows"]] == ["41 – 42"]
    assert "hint" not in treffer


async def test_bei_bestandener_probe_bleibt_eine_luecke_ein_befund(monkeypatch):
    """Der andere Zweig: Ist das Raster belegt, darf eine Leermenge weiter
    sagen, dass es die Zeile nicht gibt. NOGA 04 hat keine."""
    _aufzeichnung_ist_die_aktuelle_ausgabe(monkeypatch)
    envelope = await uvg.uvg_by_branch_impl(noga="04")
    assert envelope["degraded"] is False
    assert envelope["returned"] == 0
    assert envelope["hint"] == uvg._NO_MATCH_HINT


@pytest.mark.parametrize("noga", [None, "42", "86"])
async def test_verfehlte_probe_liefert_keine_zeilen_und_kein_gibt_es_nicht(monkeypatch, noga):
    """Der Zustand ab dem 10.10., jetzt als Befund statt als Daten.

    «86» war damals nicht betroffen und kommt trotzdem nicht: Welche Zeilen
    stimmen, weiss bei verfehlter Probe niemand. «42» bekam damals den
    Hinweis «Kein Wirtschaftszweig mit diesem Code» — eine falsche
    Sachauskunft, die hier nicht mehr entstehen darf.
    """
    _aufzeichnung_ist_die_aktuelle_ausgabe(monkeypatch)
    _parser_mit_eingriff(monkeypatch, _wie_ab_10_10)
    envelope = await uvg.uvg_by_branch_impl(noga=noga)
    assert envelope["degraded"] is True
    assert envelope["degraded_kind"] == uvg.UNLESBAR
    assert "rows" not in envelope
    assert "hint" not in envelope
    assert "Delta -256536" in envelope["note"]
    assert "Ts26.pdf auf S." in envelope["note"], "der Weg zur Quelle gehoert dazu"
    assert "erneut versuchen" not in envelope["note"]


async def test_ohne_total_zeile_gilt_die_probe_nicht_als_bestanden(monkeypatch):
    """Nicht durchfuehrbar zaehlt wie verfehlt: Dieselbe Spaltentrennung, die
    Zeilen verliert, kann die Total-Zeile mitnehmen."""

    def ohne_total(ergebnis):
        ergebnis["printed_total"] = None

    _aufzeichnung_ist_die_aktuelle_ausgabe(monkeypatch)
    _parser_mit_eingriff(monkeypatch, ohne_total)
    envelope = await uvg.uvg_by_branch_impl()
    assert envelope["degraded_kind"] == uvg.UNLESBAR
    assert "nicht durchführbar" in envelope["note"]


async def test_rundung_der_quelle_haelt_die_zeilen_nicht_zurueck(monkeypatch):
    """Die Toleranz bleibt wirksam. Die Quelle rundet selbst (Ausgabe 2025:
    Tabelle 1.2 um 1 daneben); eine solche Abweichung ist kein Bruch."""

    def eins_daneben(ergebnis):
        unbekannt = next(z for z in ergebnis["rows"] if z["row_type"] == "unknown")
        unbekannt["accepted_cases"] += 1

    _aufzeichnung_ist_die_aktuelle_ausgabe(monkeypatch)
    _parser_mit_eingriff(monkeypatch, eins_daneben)
    envelope = await uvg.uvg_by_branch_impl()
    assert envelope["degraded"] is False
    assert envelope["totals_check"]["delta"] == 1
    assert envelope["returned"] == len(TS26_RASTER) + 1


@pytest.mark.parametrize("noga", [None, "42"])
async def test_markdown_zeigt_bei_verfehlter_probe_keine_tabelle(monkeypatch, noga):
    """Was das Modell tatsaechlich liest: kein «Kein Treffer», keine Zeilen,
    und keine Ueberschrift, die eine Stoerung behauptet. Beide Abfragen, weil
    damals die eine eine Tabelle zeigte und die andere «Kein Treffer»."""
    _aufzeichnung_ist_die_aktuelle_ausgabe(monkeypatch)
    _parser_mit_eingriff(monkeypatch, _wie_ab_10_10)
    text = await seco_get_uvg_by_branch(UvgBranchInput(noga=noga))
    assert "nicht lesbar" in text
    assert "Kein Treffer" not in text
    assert "Quelle nicht erreichbar" not in text
    assert "| Code |" not in text


def test_die_gekuerzten_seiten_tragen_ihre_tabellen_vollstaendig():
    """Gekuerzt ist die Zahl der Seiten, nie ihr Inhalt.

    Drei von 70 Seiten sind aufgezeichnet — die drei, auf denen die Tabellen
    stehen. Der Recorder sucht sie an ihrer Beschriftung, statt Seitenzahlen zu
    pinnen: verschiebt die Quelle ihre Tabellen, faellt das Aufzeichnen auf,
    nicht erst der Parser.
    """
    seiten = uvg._pdf_pages(fixture_bytes("uvg_jahresbericht_ts26.pdf"))
    assert len(seiten) == 3, f"{len(seiten)} Seiten aufgezeichnet — Auswahlregel pruefen"
    gesamt = "\n".join(seiten)
    assert "Tabelle 1.2" in gesamt
    assert "Berufsunfallversicherung" in gesamt
    assert "Nichtberufsunfallversicherung" in gesamt


def test_die_branchenreihe_liest_apostrophe_als_tausendertrenner():
    """Dieselbe Quelle, zwei Zahlenformate — belegt statt behauptet.

    Die Jahrestabellen trennen Tausender mit einem Leerzeichen, diese
    PDF-Familie mit einem Apostroph. Eine erfundene Fixture haette leicht
    ueberall dasselbe Format gezeigt.
    """
    roh = fixture_bytes("uvg_branche_buv_41.pdf")
    assert "'" in "\n".join(uvg._pdf_pages(roh)), "die Aufzeichnung traegt Apostroph-Zahlen"
    ergebnis = uvg.parse_branch_series(uvg._pdf_pages(roh))
    assert ergebnis["parsed"], ergebnis.get("reason")
    assert len(ergebnis["years"]) == 10, "eine 10-Jahres-Reihe"
    assert ergebnis["years"] == sorted(ergebnis["years"])


def test_die_publikationsliste_nennt_ausgaben():
    """Aus ihr leitet `resolve_latest_edition` her, welcher Jahrgang existiert."""
    text = fixture_bytes("uvg_publikationen.html").decode("utf-8-sig", errors="replace")
    assert re.search(r"Ts\d{2}", text) or re.search(r"20\d{2}", text), (
        "die Seite soll Ausgaben oder Jahre nennen"
    )


# --------------------------------------------------------------------------
# Die Werkzeuge an der aufgezeichneten Tabelle
# --------------------------------------------------------------------------


def _mock_jahresreihe() -> None:
    """Beide Schritte des Servers: `package_show` und dann die XLS-Ressource."""
    aufzeichnung = fixture_json("ckan_package_show_jahresreihe.json")
    respx.get(url__startswith=f"{CKAN_BASE}/package_show").mock(
        return_value=httpx.Response(200, json=aufzeichnung)
    )
    xls = next(
        r
        for r in aufzeichnung["result"]["resources"]
        if (r.get("format") or "").upper() in {"XLS", "XLSX"}
    )
    respx.get(xls["url"]).mock(
        return_value=httpx.Response(200, content=fixture_bytes("bfs_jahresreihe.xlsx"))
    )


@respx.mock
async def test_die_uebersicht_liefert_wieder_zahlen():
    """Vorher lief dieses Werkzeug nie an eine Quelle — jetzt schon."""
    _mock_jahresreihe()
    roh = await seco_get_unemployment_overview(
        UnemploymentInput(response_format=ResponseFormat.JSON)
    )
    daten = json.loads(roh)
    assert daten["registrierte_arbeitslose_seco"] > 0
    assert daten["granularity"] == "annual_national"
    assert "SECO" in daten["source"] and "BFS" in daten["source"], (
        "die Herkunft nennt beide Häuser: SECOs Zahl, BFS' Veröffentlichung"
    )
    # Die drei Reihen kommen getrennt heraus und nicht ineinander gerechnet.
    assert daten["erwerbslose_ilo_bfs"] != daten["registrierte_arbeitslose_seco"]


@respx.mock
async def test_die_uebersicht_erfindet_keine_kantonale_zahl():
    """Statt der früheren Rangliste vom April 2025 eine benannte Absage.

    Ein Warnhinweis neben einer Zahl verliert gegen die Zahl: gelesen wird die
    Quote, nicht der Hinweis. Eine Absage kann man nicht falsch zitieren.

    Geprüft an Bern: seit der kantonalen Schicht liefert Zürich echte Werte,
    und der Test hätte sonst still aufgehört, eine Absage zu prüfen.
    """
    _mock_jahresreihe()
    roh = await seco_get_unemployment_overview(
        UnemploymentInput(canton="BE", response_format=ResponseFormat.JSON)
    )
    daten = json.loads(roh)
    assert daten["data_available"] is False
    assert "amstat.ch" in " ".join(daten["where"])
    text = await seco_get_unemployment_overview(UnemploymentInput(canton="BE"))
    assert "%" not in text, f"eine Quote in einer Absage ist eine Zahl zu viel: {text[:200]}"


@respx.mock
async def test_die_stellensuchenden_zeigen_den_abstand():
    """Die Differenz ist die Aussage dieser Reihe, nicht die Zahl allein."""
    _mock_jahresreihe()
    daten = json.loads(
        await seco_get_job_seekers(JobSeekersInput(response_format=ResponseFormat.JSON))
    )
    assert daten["registrierte_stellensuchende_seco"] > daten["registrierte_arbeitslose_seco"]
    assert daten["differenz_in_massnahmen"] > 0


async def test_die_jugendarbeitslosigkeit_nennt_keine_beispielzahl():
    """Die erfundene Zahl ist weg — und darf nicht zurückkommen.

    Vorher stand hier «+2'186 Jugendarbeitslose (+18.6%)» als Beispielwert aus
    einem Snapshot. Eine als Beispiel eingeführte Zahl wird als Zahl zitiert;
    der Zusatz «Snapshot» überlebt das Zitieren nicht.
    """
    text = await seco_get_youth_unemployment(YouthUnemploymentInput())
    assert "2'186" not in text and "18.6" not in text
    # Keine Tausendertrenner und keine Prozentwerte. Jahreszahlen wie das
    # Pruefdatum sind erlaubt — sie datieren den Befund, statt ihn zu ersetzen.
    assert not re.search(r"\d[\.\d]*\s?%", text), f"Prozentwert in der Absage: {text[:300]}"
    assert not re.search(r"\d['’]\d", text), f"Tausenderzahl in der Absage: {text[:300]}"
    assert "keine zahlen verfügbar" in text.lower()
    daten = json.loads(
        await seco_get_youth_unemployment(
            YouthUnemploymentInput(response_format=ResponseFormat.JSON)
        )
    )
    assert daten["data_available"] is False
    assert "amstat" in json.dumps(daten)


@respx.mock
async def test_eine_formaenderung_der_tabelle_wird_gemeldet():
    """Kommt die Mappe ohne die erwartete Reihe, ist das ein Fehler und keine Null."""
    aufzeichnung = fixture_json("ckan_package_show_jahresreihe.json")
    respx.get(url__startswith=f"{CKAN_BASE}/package_show").mock(
        return_value=httpx.Response(200, json=aufzeichnung)
    )
    xls = next(
        r
        for r in aufzeichnung["result"]["resources"]
        if (r.get("format") or "").upper() in {"XLS", "XLSX"}
    )
    respx.get(xls["url"]).mock(return_value=httpx.Response(200, content=b"kein xlsx"))
    # Bewusst eine Ausnahme und keine Zeichenkette: eine Formaenderung ist
    # nichts, was das Modell mit anderen Argumenten umgehen koennte. `OBS-001`
    # laesst genau diese Klasse durch, damit FastMCP `isError: true` daraus
    # macht — dieselbe Regel wie bei `UpstreamSchemaError`.
    with pytest.raises(sources.TabelleNichtLesbarError, match="nicht lesbar"):
        await seco_get_unemployment_overview(UnemploymentInput(response_format=ResponseFormat.JSON))


# --------------------------------------------------------------------------
# Die kantonale Schicht: drei Kantone, drei Schemata
# --------------------------------------------------------------------------

KANTONS_FIXTURES = {
    "TG": "kanton_tg.csv",
    "FR": "kanton_fr.csv",
    "ZG": "kanton_zg.csv",
}


def _kantonsdaten(kuerzel: str) -> dict:
    reihe = kantone.KANTONE[kuerzel]
    payload = fixture_bytes(KANTONS_FIXTURES[kuerzel])
    if kuerzel == "ZG":
        return kantone.parse_zg(payload, reihe, fixture_bytes("kanton_zg_quoten.csv"))
    return kantone.PARSER[kuerzel](payload, reihe)


@pytest.mark.parametrize("kuerzel", sorted(KANTONS_FIXTURES))
def test_jeder_kanton_hat_eine_aufzeichnung(kuerzel):
    """Ein gepinnter Kanton ohne Aufzeichnung ist eine ungeprüfte Zusage."""
    assert KANTONS_FIXTURES[kuerzel] in recorded_names()
    assert fixture_bytes(KANTONS_FIXTURES[kuerzel])


@pytest.mark.parametrize("kuerzel", sorted(KANTONS_FIXTURES))
def test_jeder_adapter_liest_seine_aufzeichnung(kuerzel):
    """Drei Schemata, drei Adapter — jeder gegen die echte Antwort seines Kantons."""
    daten = _kantonsdaten(kuerzel)
    assert daten["kanton"] == kuerzel
    assert daten["granularitaet"] == kantone.KANTONE[kuerzel].granularitaet
    inhalt = next(v for k, v in daten.items() if k.startswith("nach_"))
    assert inhalt, f"{kuerzel}: der Adapter liefert keine Datenpunkte"


@pytest.mark.parametrize("kuerzel", sorted(KANTONS_FIXTURES))
def test_ein_umbenanntes_feld_wird_gemeldet(kuerzel):
    """Ohne diese Prüfung würde ein Schemawechsel zu null Treffern statt zu einem Fehler.

    Genau das ist beim ersten Lauf passiert: die über CKAN verlinkte Freiburger
    Ressource trägt beschriftete Spalten (`Total chômeurs`), nicht die
    technischen Namen des Portals. Der Adapter hat es gemeldet, statt eine
    leere Reihe zu liefern.
    """
    reihe = kantone.KANTONE[kuerzel]
    roh = fixture_bytes(KANTONS_FIXTURES[kuerzel]).decode("utf-8-sig")
    zeilen = roh.split("\n")
    zeilen[0] = zeilen[0].replace(reihe.felder[0], "umbenannt", 1)
    kaputt = "\n".join(zeilen).encode("utf-8")
    with pytest.raises(kantone.KantonsReiheNichtLesbarError, match="Spalten fehlen"):
        if kuerzel == "ZG":
            kantone.parse_zg(kaputt, reihe, None)
        else:
            kantone.PARSER[kuerzel](kaputt, reihe)


def test_freiburg_fuehrt_die_schweizer_zeile_mit():
    """Der zweite Fund: eine kantonale Quelle trägt die Monatszahl der Schweiz.

    PR #28 hielt fest, es gebe keine maschinenlesbare monatliche Reihe für die
    Schweiz. Das stimmt für Datensätze *über* die Schweiz; die Freiburger Reihe
    führt sie als Vergleichszeile mit. Der Befund gehört korrigiert, nicht
    stehengelassen.
    """
    daten = _kantonsdaten("FR")
    periode = sorted(daten["nach_gebiet"])[-1]
    werte = daten["nach_gebiet"][periode]
    assert set(werte) == {"FR", "CH"}
    assert werte["CH"]["arbeitslose"] > werte["FR"]["arbeitslose"] * 10, (
        "die Schweizer Zeile soll deutlich über der kantonalen liegen"
    )
    assert werte["FR"]["stellensuchende"] > werte["FR"]["arbeitslose"], (
        "Stellensuchende schliessen die Arbeitslosen ein"
    )


def test_zug_fuehrt_die_jugend_nur_als_quote():
    """Eine Quote ist keine Anzahl — und Zug liefert nur die Quote."""
    daten = _kantonsdaten("ZG")
    werte = daten["nach_periode"][sorted(daten["nach_periode"])[-1]]
    assert "Jugendarbeitslosenquote" in werte
    assert werte["Jugendarbeitslosenquote"] < 100, "eine Quote in Prozent, keine Anzahl"
    assert werte["Arbeitslose"] > 100, "die Anzahl steht daneben und ist eine andere Grösse"


def test_thurgau_fuehrt_die_jugend_als_anzahl():
    """Und Thurgau nur die Anzahl — die beiden Kantone sind nicht vergleichbar."""
    daten = _kantonsdaten("TG")
    periode = sorted(daten["nach_alter"])[-1]
    jung = daten["nach_alter"][periode]["15-24 Jahre"]
    assert jung["Registrierte Arbeitslose"] > 1, "eine Anzahl, keine Quote"
    assert jung["Registrierte Stellensuchende"] > jung["Registrierte Arbeitslose"]


def test_das_register_nennt_genau_die_kantone_mit_daten():
    """Die Teilabdeckung steht im Register, nicht in einem Kommentar."""
    assert set(kantone.KANTONE) == set(KANTONS_FIXTURES)
    assert len(kantone.KANTONE) < kantone.KANTONE_SCHWEIZ, (
        f"{len(kantone.KANTONE)} von {kantone.KANTONE_SCHWEIZ} — keine "
        "gesamtschweizerische Abdeckung"
    )
    for kuerzel, reihe in kantone.KANTONE.items():
        assert kuerzel in CANTON_CODES
        assert reihe.granularitaet in ("monatlich", "jaehrlich")
        assert reihe.herausgeber and reihe.ab


# --------------------------------------------------------------------------
# Welche der Ressourcen eines Datensatzes gelesen wird
# --------------------------------------------------------------------------

# Die Kopfzeile der zweiten CSV-Ressource von `arbeitsmarktstatistik`, so
# beobachtet am 2026-08-29 unter `https://data.zg.ch/store/1/resource/1334`
# («Arbeitslose nach Altersgruppe»). Nur die Kopfzeile ist hier von Belang: sie
# trägt drei der vier Pflichtspalten und **nicht** `kennzahl`. Die Datenzeile
# darunter ist erfunden und behauptet nichts über Zug — belegt wird an ihr
# nichts, gebraucht wird sie nur, damit die Datei eine Datei ist.
ZG_ALTERSGRUPPEN = b"jahr,monat,altersgruppe,anzahl\n2026,Juli,15-24 Jahre,341\n"

ZG_REIHE_URL = "https://example.test/zg_arbeitsmarktstatistik.csv"
ZG_ALTER_URL = "https://example.test/zg_altersgruppen.csv"


def _mock_zwei_ressourcen(*ressourcen: tuple[str, bytes]) -> respx.Route:
    """Ein Paket mit mehreren CSV-Ressourcen, in genau dieser Reihenfolge."""
    reihe = kantone.KANTONE["ZG"]
    respx.get(
        url__startswith=f"{CKAN_BASE}/package_show", params__contains={"id": reihe.ckan_id}
    ).mock(
        return_value=httpx.Response(
            200,
            json={
                "success": True,
                "result": {
                    "id": reihe.ckan_id,
                    "name": reihe.slug,
                    "metadata_modified": "2026-08-29T00:00:00",
                    "resources": [{"format": "CSV", "url": url} for url, _ in ressourcen],
                },
            },
        )
    )
    letzte = None
    for url, inhalt in ressourcen:
        letzte = respx.get(url).mock(return_value=httpx.Response(200, content=inhalt))
    return letzte


@pytest.fixture
def _netz_erlauben(monkeypatch):
    async def _erlauben(_url: str) -> None:
        return None

    monkeypatch.setattr(_server_mod, "_validate_external_url", _erlauben)


@pytest.mark.parametrize("reihe_zuerst", [True, False])
@respx.mock
async def test_zug_waehlt_die_reihe_und_nicht_die_altersgruppen(reihe_zuerst, _netz_erlauben):
    """Über die Reihenfolge seiner Ressourcen sagt CKAN nichts zu.

    `arbeitsmarktstatistik` führt zwei CSV-Ressourcen: die Reihe
    (`jahr,monat,kennzahl,anzahl`) und eine nach Altersgruppen
    (`jahr,monat,altersgruppe,anzahl`). Sie unterscheiden sich in genau einer
    Spalte. Wer die erste nimmt, liest an manchen Tagen die falsche — dieselbe
    Klasse wie die französische BFS-Mappe, nur dass hier `kennzahl` fehlt statt
    einer deutschen Beschriftung.

    Gegenprobe ist der umgedrehte Fall: mit `next(... CSV ...)` fällt er.
    """
    reihe_res = (ZG_REIHE_URL, fixture_bytes("kanton_zg.csv"))
    alter_res = (ZG_ALTER_URL, ZG_ALTERSGRUPPEN)
    _mock_zwei_ressourcen(*((reihe_res, alter_res) if reihe_zuerst else (alter_res, reihe_res)))

    reihe = kantone.KANTONE["ZG"]
    url, payload, geaendert = await _server_mod._csv_mit_den_erwarteten_spalten(
        reihe.ckan_id, reihe.slug, reihe.felder, reihe.trennzeichen
    )
    assert url == ZG_REIHE_URL
    assert kantone.fehlende_felder(payload, reihe.trennzeichen, reihe.felder) == []
    assert geaendert == "2026-08-29"


@respx.mock
async def test_die_passende_ressource_wird_genau_einmal_geholt(_netz_erlauben):
    """Steht die richtige vorn, kostet die Auswahl keinen zusätzlichen Abruf.

    Sonst wäre der Preis der Reihenfolgeunabhängigkeit, dass jeder Aufruf jede
    Ressource des Pakets herunterlädt — bezahlt an einer Quelle, die ihre
    TLS-Verhandlung ohnehin sporadisch abbricht.
    """
    zweite = _mock_zwei_ressourcen(
        (ZG_REIHE_URL, fixture_bytes("kanton_zg.csv")),
        (ZG_ALTER_URL, ZG_ALTERSGRUPPEN),
    )
    reihe = kantone.KANTONE["ZG"]
    await _server_mod._csv_mit_den_erwarteten_spalten(
        reihe.ckan_id, reihe.slug, reihe.felder, reihe.trennzeichen
    )
    assert not zweite.called, "die zweite Ressource wurde geholt, obwohl die erste passte"


@respx.mock
async def test_passt_keine_ressource_werden_alle_benannt(_netz_erlauben):
    """Eine Absage, die nur «keine passende CSV» sagt, verlängert die Suche.

    Genannt wird deshalb je Kandidat, welche Spalten fehlten — das ist der
    Unterschied zwischen «die Quelle hat umbenannt» und «wir greifen daneben».
    """
    _mock_zwei_ressourcen(
        (ZG_ALTER_URL, ZG_ALTERSGRUPPEN),
        (ZG_REIHE_URL, b"etwas,ganz,anderes\n1,2,3\n"),
    )
    reihe = kantone.KANTONE["ZG"]
    with pytest.raises(_server_mod.UpstreamSchemaError) as fehler:
        await _server_mod._csv_mit_den_erwarteten_spalten(
            reihe.ckan_id, reihe.slug, reihe.felder, reihe.trennzeichen
        )
    meldung = str(fehler.value)
    assert ZG_ALTER_URL in meldung and ZG_REIHE_URL in meldung
    assert "kennzahl" in meldung


@respx.mock
async def test_eine_kopfzeile_ohne_datenzeilen_gilt_als_passend(_netz_erlauben):
    """Leer ist nicht dasselbe wie umbenannt, und beides braucht seine Meldung.

    Die Auswahl liest die Kopfzeile über `fieldnames`, nicht über die erste
    Datenzeile. Sonst hiesse eine Quelle, die gerade nichts liefert, «Spalten
    fehlen» — eine falsche Fährte genau dann, wenn ohnehin etwas nicht stimmt.
    Die leere Reihe meldet danach der Adapter, mit seinem eigenen Satz.
    """
    _mock_zwei_ressourcen((ZG_REIHE_URL, b"jahr,monat,kennzahl,anzahl\n"))
    reihe = kantone.KANTONE["ZG"]
    url, payload, _ = await _server_mod._csv_mit_den_erwarteten_spalten(
        reihe.ckan_id, reihe.slug, reihe.felder, reihe.trennzeichen
    )
    assert url == ZG_REIHE_URL
    with pytest.raises(kantone.KantonsReiheNichtLesbarError, match="keine Zeilen"):
        kantone.parse_zg(payload, reihe, None)


def test_zug_meldet_eine_umbenannte_quotenspalte():
    """Der zweite Datensatz wurde bis zum 2026-08-29 ungeprüft gelesen.

    `parse_zg` griff mit `.get("quote")` zu. Eine umbenannte Spalte lieferte
    damit für jede Zeile `None`, keine Ausnahme und eine Antwort, in der beide
    Quoten fehlten — die Anzahlen aus der ersten Datei standen ja noch da. Und
    die Jugendarbeitslosigkeit gibt es bei Zug **nur** als Quote: still
    verschwunden wäre genau die Zahl, die der `hinweis` als einzigen Weg
    ausweist.
    """
    reihe = kantone.KANTONE["ZG"]
    haupt = fixture_bytes("kanton_zg.csv")
    quoten = fixture_bytes("kanton_zg_quoten.csv")

    vollstaendig = kantone.parse_zg(haupt, reihe, quoten)
    juengste = vollstaendig["nach_periode"][sorted(vollstaendig["nach_periode"])[-1]]
    assert "Jugendarbeitslosenquote" in juengste, (
        "die Aufzeichnung trägt die Quote nicht mehr — dann prüft dieser Test nichts"
    )

    umbenannt = quoten.replace(b"quote", b"wert", 1)
    with pytest.raises(kantone.KantonsReiheNichtLesbarError, match=r"ZG \(Quoten\).*quote"):
        kantone.parse_zg(haupt, reihe, umbenannt)


# --------------------------------------------------------------------------
# Die Werkzeuge über der kantonalen Schicht
# --------------------------------------------------------------------------


def _mock_kanton(kuerzel: str) -> None:
    """`package_show` auf die gepinnte Kennung, dann die CSV-Ressource."""
    reihe = kantone.KANTONE[kuerzel]
    url = f"https://example.test/{kuerzel}.csv"
    paket = {
        "success": True,
        "result": {
            "id": reihe.ckan_id,
            "name": reihe.slug,
            "metadata_modified": "2026-08-15T00:00:00",
            "resources": [{"format": "CSV", "url": url}],
        },
    }
    routen = [(reihe.ckan_id, paket, url, KANTONS_FIXTURES[kuerzel])]
    if reihe.zweite_ckan_id:
        url2 = f"https://example.test/{kuerzel}_quoten.csv"
        routen.append(
            (
                reihe.zweite_ckan_id,
                {
                    "success": True,
                    "result": {
                        "id": reihe.zweite_ckan_id,
                        "name": reihe.zweiter_slug,
                        "metadata_modified": "2026-08-15T00:00:00",
                        "resources": [{"format": "CSV", "url": url2}],
                    },
                },
                url2,
                "kanton_zg_quoten.csv",
            )
        )
    for ckan_id, antwort, res_url, fixture in routen:
        respx.get(
            url__startswith=f"{CKAN_BASE}/package_show", params__contains={"id": ckan_id}
        ).mock(return_value=httpx.Response(200, json=antwort))
        respx.get(res_url).mock(return_value=httpx.Response(200, content=fixture_bytes(fixture)))


@pytest.mark.parametrize("kuerzel", sorted(KANTONS_FIXTURES))
@respx.mock
async def test_die_uebersicht_liefert_kantonale_zahlen(kuerzel, monkeypatch):
    """Wo eine Reihe existiert, kommt eine Zahl heraus — mit ihrer Herkunft."""

    async def _erlauben(_url: str) -> None:
        return None

    monkeypatch.setattr(_server_mod, "_validate_external_url", _erlauben)
    _mock_kanton(kuerzel)
    daten = json.loads(
        await seco_get_unemployment_overview(
            UnemploymentInput(canton=kuerzel, response_format=ResponseFormat.JSON)
        )
    )
    assert daten["canton"] == kuerzel
    assert daten["granularity"] == (
        "annual" if kantone.KANTONE[kuerzel].granularitaet == "jaehrlich" else "monthly"
    )
    assert kantone.KANTONE[kuerzel].herausgeber in daten["source"]
    assert "SECO" in daten["source"], "die Datenquelle bleibt SECO, auch wenn ein Kanton publiziert"
    warnung = daten["not_comparable_across_cantons"]
    assert "addiert" in warnung and "keine Schweizer Zahl" in warnung, warnung


@respx.mock
async def test_ein_kanton_ohne_reihe_bekommt_weiter_eine_absage():
    """Die Kantone ohne Reihe bekommen keine fremde Zahl.

    Hier stand «22 Kantone publizieren nicht». Am 2026-12-21 fiel ZH weg, und
    damit war die Zahl falsch, ohne dass etwas rot wurde — eine geschriebene
    Zahl neben einem lebenden Register. Gerechnet wird sie jetzt dort, wo sie
    hingehoert: in `test_die_absage_rechnet_die_kantonszahlen`.
    """
    daten = json.loads(
        await seco_get_unemployment_overview(
            UnemploymentInput(canton="BE", response_format=ResponseFormat.JSON)
        )
    )
    assert daten["data_available"] is False
    assert set(daten["cantons_with_data"]) == set(kantone.KANTONE)
    text = await seco_get_unemployment_overview(UnemploymentInput(canton="BE"))
    assert "keine Daten" in text
    assert not re.search(r"\d['’]\d", text), f"Zahl in der Absage: {text[:300]}"


@respx.mock
async def test_die_absage_rechnet_die_kantonszahlen():
    """Die Zahlen der Absage folgen dem Register, in beide Richtungen.

    Am 2026-12-21 fiel ZH aus `KANTONE`, und «Vier Kantone tun es, 22 nicht»
    stand an vier Stellen weiter. Vier Behauptungen, die mit dem Register
    nichts mehr zu tun hatten, und kein Test fiel: Geschrieben stimmt eine Zahl
    immer mit sich selbst ueberein.

    Geprueft wird deshalb nicht, dass dort «drei» und «23» steht, sondern dass
    dort steht, was sich aus `KANTONE` ergibt. Ein Register mit einem Kanton
    mehr zieht die Antwort mit; eine Antwort mit einer festen Zahl faellt.
    """
    markdown = await seco_get_unemployment_overview(UnemploymentInput(canton="BE"))
    json_text = await seco_get_unemployment_overview(
        UnemploymentInput(canton="BE", response_format=ResponseFormat.JSON)
    )
    mit = len(kantone.KANTONE)
    ohne = kantone.KANTONE_SCHWEIZ - mit
    wort = kantone.zahlwort(mit, gross=True)
    assert f"{wort} Kantone publizieren:" in markdown, (
        f"Die Markdown-Absage nennt nicht «{wort} Kantone publizieren:»: {markdown[:400]}"
    )
    assert f"{wort} Kantone tun es, {ohne} nicht." in json.loads(json_text)["reason"], (
        f"Die JSON-Absage nennt nicht «{wort} Kantone tun es, {ohne} nicht.»: "
        f"{json.loads(json_text)['reason']}"
    )
    # Die Gegenrichtung: kein Zahlwort eines anderen Bestandes steht daneben.
    for falsch in {kantone.zahlwort(n, gross=True) for n in range(2, 8)} - {wort}:
        assert f"{falsch} Kantone" not in markdown, (
            f"«{falsch} Kantone» steht in der Absage, das Register fuehrt {mit}"
        )


@respx.mock
async def test_die_jugendzahl_kommt_nur_aus_den_zwei_kantonen(monkeypatch):
    """TG als Anzahl, ZG als Quote — und beide nicht als dasselbe Feld."""

    async def _erlauben(_url: str) -> None:
        return None

    monkeypatch.setattr(_server_mod, "_validate_external_url", _erlauben)
    _mock_kanton("TG")
    tg = json.loads(
        await seco_get_youth_unemployment(
            YouthUnemploymentInput(canton="TG", response_format=ResponseFormat.JSON)
        )
    )
    assert tg["measure"] == "count"
    assert tg["youth_15_24"]["Registrierte Arbeitslose"] > 1
    assert "youth_unemployment_rate_pct" not in tg


@respx.mock
async def test_zug_liefert_eine_quote_und_nennt_sie_so(monkeypatch):
    async def _erlauben(_url: str) -> None:
        return None

    monkeypatch.setattr(_server_mod, "_validate_external_url", _erlauben)
    _mock_kanton("ZG")
    zg = json.loads(
        await seco_get_youth_unemployment(
            YouthUnemploymentInput(canton="ZG", response_format=ResponseFormat.JSON)
        )
    )
    assert zg["measure"] == "rate_pct"
    assert zg["youth_unemployment_rate_pct"] < 100
    assert "youth_15_24" not in zg, "eine Quote darf nicht im Anzahl-Feld landen"


async def test_ein_kanton_mit_reihe_aber_ohne_alter_sagt_das_auch():
    """Freiburg publiziert Arbeitslose, aber nicht nach Alter — ein dritter Fall.

    Ihn wie «keine Quelle» zu beantworten schickte jemanden zu amstat.ch, der
    zwei Zeilen weiter eine kantonale Reihe bekommen hätte.

    Bis zum 2026-12-21 stand hier ZH. Mit dem Wegfall des Kantons waere der
    Test nicht rot geworden, sondern **gegenstandslos**: ZH faellt seither in
    den ersten Fall, und die Zusicherung haette weiter geprueft, was sie prueft
    — nur eben an einem Kanton, der den dritten Fall nicht mehr bildet. FR ist
    der Kanton, der ihn jetzt bildet, und der Test prueft das mit: Er verlangt
    einen Kanton aus `KANTONE`, der nicht in `JUGEND_KANTONE` steht.
    """
    dritter_fall = sorted(set(kantone.KANTONE) - set(_server_mod.JUGEND_KANTONE))
    assert dritter_fall == ["FR"], (
        f"Den dritten Fall bilden jetzt {dritter_fall} — der Test prueft FR. "
        "Ist FR nicht mehr dabei, ist er gegenstandslos und gehoert umgehaengt "
        "oder entfernt."
    )
    daten = json.loads(
        await seco_get_youth_unemployment(
            YouthUnemploymentInput(canton="FR", response_format=ResponseFormat.JSON)
        )
    )
    assert daten["data_available"] is False
    assert daten["available_from_this_canton"] == "seco_get_unemployment_overview"
    assert set(daten["cantons_with_youth_data"]) == {"TG", "ZG"}


# --------------------------------------------------------------------------
# Der Nachweis, nachgerechnet
# --------------------------------------------------------------------------
@pytest.mark.parametrize("name", sorted(n for n in recorded_names() if n != "PROVENANCE.md"))
def test_die_pruefsumme_im_nachweis_stimmt(name):
    """Eine Pruefsumme, die niemand nachrechnet, ist Zierde.

    Sie steht im Nachweis, um genau einen Fall zu fangen: eine Aufzeichnung,
    die nach dem Lauf von Hand nachgebessert wurde. Eine korrigierte Antwort
    ist wieder eine erfundene — und von aussen ist ihr das nicht anzusehen.
    Ohne diesen Test faengt die Summe nichts.

    Gerechnet wird ueber die Bytes auf der Platte, nicht ueber den Loader:
    genau die hat der Recorder gehasht, und ein Loader, der unterwegs dekodiert
    oder normalisiert, wuerde die Pruefung gegen sich selbst fuehren.
    """
    import hashlib
    import re
    from pathlib import Path

    teile = provenance().split(f"## `{name}`", 1)
    assert len(teile) == 2, f"{name} hat keinen Block in PROVENANCE.md"
    treffer = re.search(r"\*\*SHA-256:\*\*\s*`([0-9a-f]{64})`", teile[1].split("## ", 1)[0])
    assert treffer, f"{name} steht ohne Pruefsumme im Nachweis"
    roh = (Path(__file__).resolve().parent / "fixtures" / name).read_bytes()
    assert hashlib.sha256(roh).hexdigest() == treffer.group(1), (
        f"{name} weicht vom Nachweis ab — von Hand nachgebessert? Neu aufzeichnen."
    )
