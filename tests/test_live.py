"""
Live API tests for seco-labor-mcp.

These require internet access to opendata.swiss and SECO endpoints.
By default they are skipped (see conftest.py); run them explicitly with:

    pytest tests/test_live.py --run-live -v

CI excludes this file via `pytest -m "not live"`.
"""

import functools
import json
import sys
from pathlib import Path
from typing import Any

import httpx
import pytest

from seco_labor_mcp import kantone, sources, uvg
from seco_labor_mcp.server import (
    CANTON_CODES,
    JUGEND_KANTONE,
    DatasetSearchInput,
    ResponseFormat,
    UpstreamSchemaError,
    UpstreamUnreachableError,
    YouthUnemploymentInput,
    _bfs_jahresreihe,
    _ckan_get_dataset,
    _deutsche_xls_ressource,
    _kantonsreihe,
    _ressourcensprachen,
    seco_get_youth_unemployment,
    seco_list_cantons,
    seco_search_datasets,
)

# Die Marke fuer «Quelle hat nicht geantwortet» wohnt beim Reporter, der sie
# liest — `scripts/` ist kein Paket, deshalb der Pfad-Einschub. Eine zweite
# Kopie hier wuerde beim naechsten Umformulieren still auseinanderlaufen.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from classify_live_run import QUELLE_AUS_MARKE  # noqa: E402


def _quelle_muss_geantwortet_haben(envelope: dict[str, Any]) -> dict[str, Any]:
    """Ueberspringt den Test, wenn die Quelle gar nicht geantwortet hat.

    Ein Live-Test misst den Vertrag mit der Quelle. Kam keine Antwort, hat er
    ihn nicht gemessen — das ist ein Skip und kein Fehlschlag. Als Fehlschlag
    gebucht, wird daraus ein Issue, das einen Vergleich behauptet, den es nie
    gab; am 5.9.2026 ist genau das passiert (Issue #72, Lauf 33953313377).

    Der Unterschied zwischen den beiden `degraded`-Wegen ist der ganze Punkt.
    ``unreachable`` heisst: kein Transport, keine Auskunft, nichts gemessen.
    ``unreadable`` heisst: Die Quelle hat geantwortet und ihr Layout oder ihre
    Adressen bewegt — der Befund, fuer den diese Suite ueberhaupt existiert.
    Wer pauschal auf ``degraded`` ueberspraenge, blendete genau ihn aus und
    haette einen Test gebaut, der bei kaputter Quelle gruen schweigt.
    """
    if envelope.get("degraded") and envelope.get("degraded_kind", uvg.STUMM) == uvg.STUMM:
        pytest.skip(f"{QUELLE_AUS_MARKE} {envelope.get('note') or 'ohne Begruendung'}")
    assert envelope.get("degraded") is not True, envelope.get("note")
    return envelope


class TestQuelleMussGeantwortetHaben:
    """Der Waechter selbst — bewusst ohne `live`-Marke, damit die CI ihn faehrt.

    Er entscheidet, ob ein roter Live-Lauf ein Issue erzeugt. Bliebe er
    ungeprueft, haette dieser Umbau genau die Eigenschaft, gegen die er
    geschrieben ist: eine Zusicherung, die niemand widerlegen kann.
    """

    def test_stumme_quelle_wird_uebersprungen(self):
        with pytest.raises(pytest.skip.Exception) as exc:
            _quelle_muss_geantwortet_haben(
                {"degraded": True, "degraded_kind": uvg.STUMM, "note": "ConnectError"}
            )
        assert str(exc.value).startswith(QUELLE_AUS_MARKE), (
            "ohne die Marke findet der Reporter den Ausfall nicht und bucht wieder `finding`"
        )

    def test_unlesbare_antwort_faellt_durch(self):
        """Der wichtigste Fall: Hier hat die Quelle geantwortet.

        Wuerde er uebersprungen, bliebe ein gebrochenes Layout still — und die
        Live-Suite verloere den einzigen Zweck, den sie hat.

        Der Skip wird ausdruecklich abgefangen und in einen Fehlschlag
        verwandelt. Mit `pytest.raises(AssertionError)` allein stand hier ein
        Test, der bei entfernter Unterscheidung nicht fiel, sondern sich selbst
        uebersprang — und ein uebersprungener Test meldet nichts. Die
        Gegenprobe vom 9.9.2026 hat genau das aufgedeckt.
        """
        try:
            _quelle_muss_geantwortet_haben(
                {"degraded": True, "degraded_kind": uvg.UNLESBAR, "note": "Layout"}
            )
        except pytest.skip.Exception as exc:  # noqa: PT017
            pytest.fail(f"uebersprungen statt gefallen — der Befund verschwindet still: {exc}")
        except AssertionError:
            return
        pytest.fail("weder uebersprungen noch gefallen: der Waechter laesst alles durch")

    def test_ohne_kind_gilt_stumm(self):
        """Ein Envelope aus einem aelteren Pfad ohne `degraded_kind`.

        Die vorsichtige Annahme ist «nichts festgestellt»: Sie erzeugt ein
        Ueberspringen, kein falsches Issue.
        """
        with pytest.raises(pytest.skip.Exception):
            _quelle_muss_geantwortet_haben({"degraded": True, "note": "alt"})

    def test_gesundes_envelope_geht_durch(self):
        """Auch hier der Skip explizit: uebersprungen ist nicht bestanden."""
        envelope = {"degraded": False, "rows": [1]}
        try:
            assert _quelle_muss_geantwortet_haben(envelope) is envelope
        except pytest.skip.Exception as exc:  # noqa: PT017
            pytest.fail(f"gesundes Envelope uebersprungen: {exc}")


def _ohne_antwort_kein_befund(test):
    """Dasselbe fuer die Arbeitsmarkt-Pfade, die keinen Envelope liefern.

    `_quelle_muss_geantwortet_haben` liest `degraded_kind` aus dem Envelope der
    UVG-Werkzeuge. Die Tests in `TestLiveAPI` rufen die Abrufwege direkt auf,
    und dort kommt ein Ausfall als Ausnahme an. Bis 2026-11 war das ein roher
    `httpx.ReadTimeout` von opendata.swiss, gebucht als `finding`, mit Issue:
    am 21.9. (#78), am 11.10. (in #83), am 8.11. (#89) und am 10.11.2026
    (#90), jedes Mal in der Nacht darauf wieder gruen. Gemessen war die
    Erreichbarkeit der Quelle, nicht der Vertrag mit ihr.

    Uebersprungen wird nur, was keine Antwort ist: `UpstreamUnreachableError`
    (alle Versuche ohne Antwort oder mit 5xx) und ein Netz- oder Zeitfehler.
    Ein `HTTPStatusError` ist eine Antwort — ein 403 oder 404 auf eine gepinnte
    Kennung ist genau der Befund, fuer den diese Suite existiert.
    """

    @functools.wraps(test)
    async def lauf(*args: Any, **kwargs: Any) -> Any:
        try:
            return await test(*args, **kwargs)
        except (UpstreamUnreachableError, httpx.TimeoutException, httpx.NetworkError) as exc:
            pytest.skip(f"{QUELLE_AUS_MARKE} {type(exc).__name__}: {exc}")

    return lauf


class TestOhneAntwortKeinBefund:
    """Der Waechter fuer `TestLiveAPI` — wie der erste ohne `live`-Marke.

    Er entscheidet mit, ob ein roter Live-Lauf ein Issue erzeugt; die CI muss
    ihn deshalb fahren, nicht erst der naechtliche Lauf.
    """

    @staticmethod
    def _test_der(fehler: Exception):
        @_ohne_antwort_kein_befund
        async def probe() -> str:
            raise fehler

        return probe

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "fehler",
        [
            UpstreamUnreachableError("package_show nach 4 Versuch(en) nicht erreichbar"),
            httpx.ReadTimeout(""),
            httpx.ConnectError(""),
        ],
        ids=["alle-versuche-verbraucht", "read-timeout", "connect-error"],
    )
    async def test_keine_antwort_wird_uebersprungen(self, fehler):
        with pytest.raises(pytest.skip.Exception) as exc:
            await self._test_der(fehler)()
        assert str(exc.value).startswith(QUELLE_AUS_MARKE), (
            "ohne die Marke findet der Reporter den Ausfall nicht und bucht wieder `finding`"
        )

    @pytest.mark.asyncio
    @pytest.mark.parametrize("status", [403, 404])
    async def test_eine_antwort_faellt_durch(self, status):
        """Der wichtige Fall: Hier hat die Quelle geantwortet.

        Der Skip wird abgefangen und in einen Fehlschlag verwandelt — ein
        uebersprungener Test meldet nichts, auch nicht, dass er hier haette
        fallen muessen (dieselbe Lehre wie in `test_unlesbare_antwort_faellt_durch`).
        """
        anfrage = httpx.Request("GET", "https://opendata.swiss/api/3/action/package_show")
        fehler = httpx.HTTPStatusError(
            "Absage", request=anfrage, response=httpx.Response(status, request=anfrage)
        )
        try:
            await self._test_der(fehler)()
        except pytest.skip.Exception as exc:  # noqa: PT017
            pytest.fail(f"uebersprungen statt gefallen — der Befund verschwindet still: {exc}")
        except httpx.HTTPStatusError:
            return
        pytest.fail("weder uebersprungen noch gefallen: der Waechter laesst alles durch")

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "fehler",
        [AssertionError("Kennzahl fehlt"), UpstreamSchemaError("keine CSV mehr")],
        ids=["assertion", "schema"],
    )
    async def test_ein_befund_bleibt_ein_befund(self, fehler):
        try:
            await self._test_der(fehler)()
        except pytest.skip.Exception as exc:  # noqa: PT017
            pytest.fail(f"Befund als Ausfall uebersprungen: {exc}")
        except type(fehler):
            return
        pytest.fail("der Befund kam nicht an")

    @pytest.mark.asyncio
    async def test_ein_erfolg_geht_durch(self):
        @_ohne_antwort_kein_befund
        async def probe() -> str:
            return "gruen"

        try:
            assert await probe() == "gruen"
        except pytest.skip.Exception as exc:  # noqa: PT017
            pytest.fail(f"Erfolg uebersprungen: {exc}")


@pytest.mark.live
class TestLiveAPI:
    """Live API tests – require internet connection. Skipped in CI."""

    @pytest.mark.asyncio
    @_ohne_antwort_kein_befund
    async def test_ckan_search_live(self):
        """Test real CKAN search against opendata.swiss."""
        inp = DatasetSearchInput(query="Arbeitslosigkeit Kantone", limit=3)
        result = await seco_search_datasets(inp)
        assert "Keine Datensätze" not in result, (
            "die Suche liefert portalweit nichts mehr — das war das Symptom des "
            "Organisationsfilters und darf nicht zurückkommen"
        )

    @pytest.mark.asyncio
    @_ohne_antwort_kein_befund
    async def test_die_gepinnte_kennung_existiert_noch(self):
        """Der Mechanismus, der den letzten Ausfall gemeldet hätte.

        Der frühere Organisationsfilter war ein Namensabgleich: verschwand die
        Organisation, wurde nicht ein Test rot, sondern eine Antwort leer.
        `sources.py` pinnt stattdessen eine Kennung, und dieser Test hält sie
        gegen die echte Quelle. Verschwindet der Datensatz, ist das hier ein
        roter Test und kein stiller Ausfall.
        """
        for datensatz in sources.GEPINNTE_DATENSAETZE:
            paket = await _ckan_get_dataset(datensatz.ckan_id)
            assert paket.get("success") is True, (
                f"{datensatz.slug}: CKAN meldet keinen Erfolg — Kennung geprüft?"
            )
            ds = paket["result"]
            assert ds["id"] == datensatz.ckan_id
            formate = {(r.get("format") or "").upper() for r in ds.get("resources", [])}
            assert formate & {"XLS", "XLSX"}, (
                f"{datensatz.slug} führt keine Tabellenressource mehr: {sorted(formate)}"
            )

    @pytest.mark.asyncio
    @_ohne_antwort_kein_befund
    async def test_die_deutsche_mappe_liegt_noch_im_datensatz(self):
        """Der Datensatz fuehrt die Tabelle deutsch und franzoesisch.

        Beide tragen Format `XLS` und beide das Blatt `T3.3.0.1`; uebersetzt
        sind nur die Zeilenbeschriftungen, nach denen `sources.REIHEN` sucht.
        Ueber die Reihenfolge seiner Ressourcen sagt CKAN nichts zu — am 25.
        und 26.8.2026 stand die franzoesische vorn, und die Live-Suite fiel
        beide Male. Verschwindet die deutsche Ausgabe, soll das hier stehen
        und nicht als `Reihen nicht gefunden` aus dem Parser kommen.
        """
        paket = await _ckan_get_dataset(sources.JAHRESREIHE.ckan_id)
        ds = paket["result"]
        gewaehlt = _deutsche_xls_ressource(ds)
        assert "de" in _ressourcensprachen(gewaehlt), gewaehlt.get("url")

    @pytest.mark.asyncio
    @pytest.mark.parametrize("kuerzel", sorted(kantone.KANTONE))
    @_ohne_antwort_kein_befund
    async def test_die_gepinnten_kantone_existieren_noch(self, kuerzel):
        """Vier Kantone, vier Kennungen — jede gegen die echte Quelle.

        Derselbe Mechanismus wie fuer die nationale Reihe: verschwindet ein
        kantonaler Datensatz oder verliert er seine CSV-Ressource, ist das hier
        ein roter Test und nicht eine Antwort, die still auf die Absage
        zurueckfaellt.

        **Ein Fall je Kanton, nicht eine Schleife.** Bis 2026-12 lief hier eine
        `for`-Schleife ueber `sorted(kantone.KANTONE)`. Faellt ein Kanton,
        bricht sie ab, und ueber die danach sagt der Lauf nichts. Genau so
        standen die Live-Laeufe vom 11., 12. und 13.12.2026 da: zwei rote
        Tests, waehrend Abrufe derselben API fuer andere Kantone gruen
        durchliefen.

        **Und das Erschliessen traf den falschen Kanton.** Aus der Liste der
        bestandenen Tests war auf Freiburg geschlossen worden, weil die
        Schleife alphabetisch dort beginnt. Sie bricht aber beim ersten
        Kanton ab, der faellt, und das war ZH — der letzte. Genannt hat ihn
        erst der erste Lauf mit einem Fall je Kanton.
        """
        reihe = kantone.KANTONE[kuerzel]
        paket = await _ckan_get_dataset(reihe.ckan_id)
        assert paket.get("success") is True, f"{kuerzel}: CKAN meldet keinen Erfolg"
        ds = paket["result"]
        assert ds["id"] == reihe.ckan_id
        formate = {(r.get("format") or "").upper() for r in ds.get("resources", [])}
        assert "CSV" in formate, f"{kuerzel} fuehrt keine CSV mehr: {sorted(formate)}"

    @pytest.mark.asyncio
    @_ohne_antwort_kein_befund
    async def test_der_slug_ist_fuer_zh_ein_weg_zurueck(self):
        """Gemessen am 13.12.2026: Er ist keiner — und der Test wacht weiter.

        Seit dem 11.12.2026 antwortet opendata.swiss auf `package_show` fuer
        `f2b15a2d-8d3d-413d-8d0d-e21553e997e4` (ZH) mit HTTP 200 und der
        CKAN-Weboberflaeche statt mit JSON (#108). Offen war, ob der Datensatz
        weg ist oder nur unter dieser Kennung nicht mehr auffindbar. CKAN nimmt
        unter `id` beides, UUID **und** Namen, also war der hinterlegte Slug
        der naheliegende zweite Weg.

        Im Lauf 49137677649 standen beide Wege nebeneinander, und beide gaben
        dieselbe Art Antwort: die UUID mit HTTP 200, `text/html` und 10'830
        Byte, der Slug `arbeitslose-anz` mit HTTP 200, `text/html` und 10'579
        Byte. Der Slug verhaelt sich also nicht besser als die UUID; umbenannt
        oder umgezogen ist der Datensatz nicht — jedenfalls nicht so, dass sein
        hinterlegter Name ihn wiederfaende.

        **Warum der Test trotzdem bleibt.** Er ist der einzige, der den
        Rueckweg beobachtet. Er wird gruen, sobald der Slug wieder JSON
        liefert, und faellt mit der *neuen* Kennung in der Meldung, falls der
        Datensatz unter dem alten Namen, aber unter neuer UUID wieder
        auftaucht — dann ist das Nachziehen eine Minute Arbeit. Die beiden
        parametrisierten ZH-Faelle sagen demgegenueber nur, dass die gepinnte
        Kennung nicht antwortet.

        **Was die Messung nicht hergibt: welche Seite da kommt.** Die beiden
        Koerper sind 251 Byte verschieden lang; das Portal liefert also keine
        statische Sperrseite, sondern etwas, das von der Kennung abhaengt. Ob
        das die Datensatzseite selbst ist oder eine Fehlerseite mit
        eingebetteter Kennung, ist offen — der Auszug in der Meldung ist
        begrenzt und zeigt bei beiden nur den identischen Seitenkopf.

        Die Gegenkontrolle steht im selben Lauf: FR, TG und ZG laufen gruen,
        25 von 28 Tests bestanden. Ein gleichzeitiger Treffer ist das, was ein
        «nicht gefunden» erst zur Messung macht. Aus dem Container, in dem
        diese Probe entstand, war sie nicht zu bekommen: Dort antwortet der
        Rand des Portals auf jede Anfrage mit einem nginx-403, bei
        unbeschraenktem Netzzugang, ohne `[agent-proxy]`-Zeilen und mit
        gruener Positivkontrolle. Der Runner ist der einzige Standpunkt, der
        eine Antwort bekommt.
        """
        reihe = kantone.KANTONE["ZH"]
        assert reihe.slug, "ZH fuehrt keinen Slug"
        paket = await _ckan_get_dataset(reihe.slug)
        assert paket.get("success") is True, f"CKAN meldet keinen Erfolg: {paket!r}"
        ds = paket["result"]
        assert ds.get("name") == reihe.slug, f"Name weicht ab: {ds.get('name')!r}"
        assert ds["id"] == reihe.ckan_id, (
            f"Der Slug `{reihe.slug}` fuehrt auf die Kennung {ds['id']} und "
            f"nicht auf die gepinnte {reihe.ckan_id} — der Datensatz ist "
            "umgezogen, und das hier ist die neue Kennung."
        )
        formate = {(r.get("format") or "").upper() for r in ds.get("resources", [])}
        assert "CSV" in formate, f"ZH fuehrt ueber den Slug keine CSV: {sorted(formate)}"

    @pytest.mark.asyncio
    @pytest.mark.parametrize("kuerzel", sorted(kantone.KANTONE))
    @_ohne_antwort_kein_befund
    async def test_jeder_kantonsadapter_liest_die_echte_antwort(self, kuerzel):
        """Die Aufzeichnung belegt die Form von einem Tag; nur live faellt ein Wechsel auf.

        Ein Kanton, der eine Spalte umbenennt, laesst hier
        `KantonsReiheNichtLesbarError` fliegen — die Fehlermeldung nennt die
        vorhandenen Spalten, was das Nachziehen zu einer Minute Arbeit macht.

        Ein Fall je Kanton, aus demselben Grund wie beim Test darueber: Eine
        Schleife endet beim ersten Kanton, der faellt.
        """
        daten = await _kantonsreihe(kuerzel)
        assert daten["kanton"] == kuerzel
        inhalt = next(v for k, v in daten.items() if k.startswith("nach_"))
        assert inhalt, f"{kuerzel}: keine Datenpunkte"

    @pytest.mark.asyncio
    @_ohne_antwort_kein_befund
    async def test_zug_liefert_die_quoten_und_nicht_nur_die_anzahlen(self):
        """Zug liest aus zwei Datensätzen, und einer davon kann still ausfallen.

        Die Anzahlen stehen in `arbeitsmarktstatistik`, die Quoten in
        `arbeitslosenquote`. Fällt der zweite Abruf aus oder benennt die Quelle
        dort eine Spalte um, bleibt die Antwort nicht leer — die Anzahlen sind
        ja da. Verloren geht nur die **Jugendarbeitslosenquote**, und die gibt
        es bei Zug auf keinem anderen Weg; `hinweis` sagt das ausdrücklich.

        Geprüft werden deshalb die im Register deklarierten Kennzahlen, nicht
        bloss «irgendwelche Datenpunkte». Am 2026-08-29 trug jede der letzten
        zwölf Perioden alle drei.
        """
        daten = await _kantonsreihe("ZG")
        juengste = sorted(daten["nach_periode"])[-1]
        vorhanden = daten["nach_periode"][juengste]
        fehlend = [k for k in kantone.KANTONE["ZG"].kennzahlen if k not in vorhanden]
        assert not fehlend, f"{juengste}: {fehlend} fehlen — zweiter Datensatz ausgefallen?"

    @pytest.mark.asyncio
    @_ohne_antwort_kein_befund
    async def test_die_jahresreihe_stimmt_noch_mit_der_quelle_ueberein(self):
        """Beschriftungen, Jahre und der Abstand der Reihen — in einem Abruf.

        Bewusst ein Test und nicht drei: die Mappe liegt hinter einem Host, der
        die TLS-Verhandlung sporadisch abbricht (beim Aufzeichnen zweimal in
        Folge, einmal auch im Live-Lauf). Drei Tests holten dieselben 17 kB
        dreimal und verdreifachten damit die Angriffsfläche für einen Aussetzer,
        ohne eine einzige Zusicherung mehr zu tragen.

        Die aufgezeichnete Fixture belegt die Form von einem Tag; nur der
        Live-Lauf merkt, wenn die Quelle sie danach ändert.
        """
        daten = await _bfs_jahresreihe()

        # 1. Die Beschriftungen stehen wörtlich, nicht über Zeilenpositionen.
        assert set(daten["series"]) == set(sources.REIHEN)
        for schluessel, praefix in sources.REIHEN.items():
            assert daten["labels"][schluessel].startswith(praefix)
            assert daten["series"][schluessel], f"Reihe {schluessel} ist leer"

        # 2. Die Reihe wächst weiter.
        jahre = daten["years"]
        assert jahre[-1] >= 2024, f"jüngstes Jahr {jahre[-1]} — Reihe eingefroren?"

        # 3. Die Verwechslung, die dieser Server nicht machen darf: die
        #    ILO-Erwerbslosigkeit liegt deutlich über den registrierten
        #    Arbeitslosen, und die Stellensuchenden über beiden.
        registriert = daten["series"]["registrierte_arbeitslose"]
        ilo = daten["series"]["erwerbslose_ilo"]
        suchende = daten["series"]["registrierte_stellensuchende"]
        gemeinsam = sorted(set(registriert) & set(ilo) & set(suchende))
        assert max(ilo[j] / registriert[j] for j in gemeinsam if registriert[j]) > 1.3
        assert all(suchende[j] > registriert[j] for j in gemeinsam)

    @pytest.mark.asyncio
    @pytest.mark.parametrize("kanton", JUGEND_KANTONE)
    @_ohne_antwort_kein_befund
    async def test_das_jugendwerkzeug_liefert_echte_werte(self, kanton):
        """Die beiden Kantone, fuer die das Werkzeug wirklich abruft.

        Hier stand bis 2026-11 ein Test mit `canton="ZH"`. Zuerich fuehrt keine
        Jugendreihe; das Werkzeug antwortet dort mit einer festen Absage, ohne
        die Quelle zu fragen. Der Test bestand deshalb auch mit totem Proxy
        (gemessen am 13.11.2026) — ein Live-Test, der nichts misst. Die Absage
        fuer ZH pruefen die Unit-Tests.

        Was nur live auffaellt: TG liest die Altersklasse ueber
        `.get("15-24 Jahre", {})`. Benennt der Kanton sie um, kommen still
        leere Werte heraus statt eines Fehlers. ZG muss die Quote liefern, die
        es als einziger Kanton fuehrt.
        """
        antwort = await seco_get_youth_unemployment(
            YouthUnemploymentInput(canton=kanton, response_format=ResponseFormat.JSON)
        )
        assert not antwort.startswith("Error"), antwort
        daten = json.loads(antwort)
        assert daten["canton"] == kanton
        assert daten["data_url"].startswith("https://"), "der Wert nennt seine Datei"
        if kanton == "TG":
            assert daten["measure"] == "count"
            for kennzahl, wert in daten["youth_15_24"].items():
                assert wert is not None, (
                    f"{kennzahl}: keine Altersklasse «15-24 Jahre» in {daten['period']} "
                    "— umbenannt?"
                )
                assert 0 < wert < daten["canton_total"][kennzahl], (
                    f"{kennzahl}: {wert} Junge bei {daten['canton_total'][kennzahl]} gesamt"
                )
        else:
            assert daten["measure"] == "rate_pct"
            quote = daten["youth_unemployment_rate_pct"]
            assert quote is not None, f"keine Jugendarbeitslosenquote in {daten['period']}"
            assert 0 < quote < 100, f"{quote} ist keine Quote in Prozent"

    @pytest.mark.asyncio
    async def test_cantons_list_live(self):
        """Canton list requires no external calls."""
        result = await seco_list_cantons()
        assert "ZH" in result
        assert "26" in result or len(CANTON_CODES) == 26


@pytest.mark.live
class TestLiveUvg:
    """Unfallstatistik UVG (SSUV) gegen die echte Quelle.

    Diese Klasse trägt die einzige Testart, die eine falsche Grundannahme
    fangen kann. Die Offline-Tests in `test_uvg.py` prüfen den Parser gegen
    Fixturen — also gegen genau das, was beim Schreiben erwartet wurde. Wenn
    die Quelle ihr Layout ändert, sind die Fixturen weiter grün und trotzdem
    falsch. Nur die Summenprobe unten merkt das.
    """

    @pytest.fixture(autouse=True)
    def _clear_cache(self):
        uvg.uvg_cache_clear()
        yield
        uvg.uvg_cache_clear()

    @pytest.mark.asyncio
    async def test_overview_live(self):
        envelope = _quelle_muss_geantwortet_haben(await uvg.uvg_overview_impl())
        labels = [row["label"] for row in envelope["rows"]]
        assert "BUV" in labels
        assert any("Berufskrankheiten" in label for label in labels)

    @pytest.mark.asyncio
    async def test_attribution_names_the_real_publisher(self):
        """Herausgeber ist KSUV/SSUV c/o Suva, nicht das SECO. Das Präfix der
        Tools adressiert diesen Server, die Quellenangabe die Quelle."""
        envelope = _quelle_muss_geantwortet_haben(await uvg.uvg_overview_impl())
        assert "KSUV" in envelope["source"]
        assert "kommerzielle Nutzung" in envelope["source"]

    @pytest.mark.parametrize("table", ["1.2", "2.4_BUV", "2.4_NBUV"])
    @pytest.mark.asyncio
    async def test_totals_canary(self, table):
        """Canary: Die geparsten Zeilen müssen sich auf das in derselben
        Publikation gedruckte Total addieren.

        Die Toleranz ist Absicht. Die Quelle rundet selbst — in der Ausgabe
        2025 ergeben die gedruckten Sektorzeilen der Tabelle 1.2 zusammen
        4 469 213 bei einem gedruckten Total von 4 469 212. Geprüft wird
        deshalb nicht auf exakte Gleichheit, sondern auf «kein Kollaps»: ein
        gebrochenes Layout verfehlt das Total um Grössenordnungen, nicht um 1.
        """
        envelope = _quelle_muss_geantwortet_haben(await uvg.uvg_by_branch_impl(table=table))
        check = envelope["totals_check"]
        assert check["available"] is True, "Total-Zeile nicht mehr auffindbar"
        assert check["within_tolerance"] is True, (
            f"Summenprobe {table}: Zeilen {check['sum_rows']} vs. gedrucktes Total "
            f"{check['printed_total']} (Delta {check['delta']}) — Layout gebrochen?"
        )

    @pytest.mark.asyncio
    async def test_branch_grid_is_complete(self):
        """Ohne `noga` muss das vollständige Raster kommen: Sektorzeilen,
        Branchenzeilen und die Kategorie «Unbekannt». Untergrenzen grosszügig
        unter dem Ist-Stand (53 Zeilen), damit Bestandspflege den Test nicht
        rot färbt, ein Einbruch aber schon."""
        envelope = _quelle_muss_geantwortet_haben(await uvg.uvg_by_branch_impl())
        rows = envelope["rows"]
        assert len(rows) >= 40, f"nur {len(rows)} Zeilen — Raster geschrumpft?"
        types = {row["row_type"] for row in rows}
        assert {"sector", "branch", "unknown"} <= types, f"fehlende Zeilentypen: {types}"

    @pytest.mark.asyncio
    async def test_range_code_is_findable(self):
        """Die Publikation fasst 41 und 42 zu einer Zeile zusammen; eine
        Abfrage nach 42 muss sie trotzdem finden."""
        envelope = _quelle_muss_geantwortet_haben(await uvg.uvg_by_branch_impl(noga="42"))
        assert envelope["returned"] >= 1
        assert "hint" not in envelope

    @pytest.mark.asyncio
    async def test_freshness_comes_from_the_file(self):
        """Die Indexseite branchen_d.htm nennt ein veraltetes Datum. Der
        ausgewiesene Stand muss aus dem PDF stammen, nicht aus dem HTML."""
        envelope = _quelle_muss_geantwortet_haben(await uvg.uvg_trends_impl(noga="43"))
        freshness = envelope["source_freshness"]
        assert freshness["version"], "Versionsstring fehlt"
        assert freshness["published"] >= "2024-01-01", freshness

    @pytest.mark.asyncio
    async def test_trends_indicator_floor(self):
        """Recall-Untergrenze: Die Quelle führt zwölf Kennzahlen je Branche.
        Fällt das auf wenige, hat der Parser Zeilen verloren."""
        for noga in ("43", "86"):
            envelope = _quelle_muss_geantwortet_haben(await uvg.uvg_trends_impl(noga=noga))
            assert envelope["returned"] >= 10, (
                f"NOGA {noga}: nur {envelope['returned']} Kennzahlen "
                f"(übersprungen: {envelope.get('skipped_rows')})"
            )

    @pytest.mark.asyncio
    async def test_significance_flag_is_present(self):
        """Der Stern der Quelle muss als Flag ankommen und nicht verloren
        gehen — sonst liest sich jede Veränderung als bedeutsam."""
        envelope = _quelle_muss_geantwortet_haben(await uvg.uvg_trends_impl(noga="43"))
        points = [p for ind in envelope["indicators"] for p in ind["series"]]
        assert any(p["significant"] for p in points), "kein einziger Signifikanz-Marker"

    @pytest.mark.asyncio
    async def test_unknown_branch_returns_hint(self):
        """Leermenge muss den nächsten Schritt nennen, nicht bloss leer sein."""
        envelope = _quelle_muss_geantwortet_haben(await uvg.uvg_trends_impl(noga="04"))
        assert envelope["returned"] == 0
        assert "hint" in envelope
