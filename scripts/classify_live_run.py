#!/usr/bin/env python3
"""Was hat der geplante Live-Lauf festgestellt?

WARUM DAS EIN SKRIPT IST UND KEIN YAML-BLOCK
--------------------------------------------
`if: failure()` kennt zwei Antworten: rot und nicht rot. Ein Live-Lauf hat
vier, und die beiden letzten sind die, die zaehlen:

  clear       Die Suite ist gelaufen und war gruen.
  finding     Die Suite ist gelaufen und etwas ist gefallen.
  quelle-aus  Die Suite ist gelaufen, aber mindestens ein Test hat seine
              Quelle nicht erreicht und sich selbst uebersprungen.
  unknown     Die Suite ist NICHT gelaufen — und niemand weiss, ob der Vertrag
              mit der Quelle noch haelt.

Ein gescheitertes `pip install`, ein Timeout, eine umbenannte Marke: alles
`unknown`, alles sieht unter `if: failure()` aus wie ein gebrochener Vertrag.
Und ein Lauf, in dem jeder Test uebersprungen wurde, sieht unter jedem
Exit-Code-Check aus wie Erfolg.

Diese Einordnung entscheidet, ob ein Issue aufgeht oder zugeht. Sie in einen
`run:`-Block zu schreiben hiesse, den einzigen Teil des Workflows, der etwas
behauptet, an die einzige Stelle zu legen, an der ihn niemand testen kann.
Deshalb steht sie hier, neben ihrem Test.

DER UEBERSPRUNGENE LAUF
-----------------------
Gemessen am 7.8.2026 an `swiss-transport-mcp`: Ohne `TRANSPORT_API_KEY`
ueberspringt die Live-Suite alle sechs Tests, und pytest endet mit 0. Ein
woechentlicher Job haette gemeldet: gruen. Geprueft haette er nichts — und ein
offenes Issue haette er zugemacht, mit einem Vergleich, den es nie gab.

`tests - skipped == 0` ist deshalb `unknown` und nicht `clear`. Ein Secret, das
niemand gesetzt hat, ist kein gruener Vertrag mit der Quelle; es ist gar keiner.

DIE STUMME QUELLE
-----------------
Gemessen am 5.9.2026 an diesem Repo (Lauf 33953313377): unfallstatistik.ch
antwortete auf keine einzige Anfrage — `ConnectError: All connection attempts
failed`. Zehn Live-Tests fielen, dieser Reporter buchte `finding`, und der
Workflow eroeffnete Issue #72: «Der Vertrag mit der Quelle ist betroffen.» Am
naechsten Morgen war die Suite gruen und das Issue schloss sich selbst. Dasselbe
am 16.8.2026, Issue #34, mit derselben Ursache und demselben Verlauf.

Festgestellt hat so ein Lauf ueber den Vertrag gar nichts. Wer aus einer Stoerung
einen Befund macht, misst die eigene Erreichbarkeit — und wer zweimal ein Issue
sieht, das sich von selbst schliesst, sieht beim dritten Mal nicht mehr hin.

Die Live-Tests markieren diesen Fall jetzt selbst: Erreicht ein Test die Quelle
nicht, ueberspringt er sich mit `QUELLE_AUS_MARKE` als Praefix statt zu fallen.
Ein solcher Skip ist `unknown`, nie `clear` — auch dann nicht, wenn der Rest der
Suite gruen war. Sonst schliesst ein halber Ausfall ein echtes offenes Issue.

Die Marke ist unsere eigene und wird hier gesetzt, nicht aus fremdem Text
geraten. Ein Skip ohne sie bleibt, was er war: eine Entscheidung im Test.

Bis 2026-11 galt das nur fuer unfallstatistik.ch. Die Arbeitsmarkt-Tests
buchten einen `httpx.ReadTimeout` von opendata.swiss weiter als `finding` —
viermal, jedes Mal in einem Issue gemeldet und in der Nacht darauf gruen. Sie
setzen die Marke jetzt ebenfalls (`_ohne_antwort_kein_befund`).

WARUM `quelle-aus` EINEN EIGENEN NAMEN HAT
------------------------------------------
Bis zum 21.12.2026 hiess dieser Fall `unknown`, und der Workflow faerbte jedes
`unknown` rot. Gemessen am Lauf 50783257480 desselben Tages (10:44 UTC):

    16 passed, 11 skipped, 437 deselected      state=unknown

Kein einziger Fehlschlag. Rot war der Job allein, weil unfallstatistik.ch vom
Runner aus nicht antwortete und sich elf UVG-Tests planmaessig mit der Marke
uebersprangen. Der Reporter hat also richtig eingeordnet — und die Farbe des
Laufs behauptete das Gegenteil.

Das ist dieselbe Verpackung wie die, vor der diese Datei warnt, nur in die
andere Richtung: Dort wird eine Stoerung als Befund ausgegeben, hier ein
planmaessiger Skip als Fehlschlag. Wer eine Liste roter Laeufe durchsieht,
zaehlt ihn mit, und beim naechsten echten Befund sieht er nicht mehr hin.

`unknown` bleibt rot, und zwar genau deshalb, weil es die vier Faelle
zusammenfasst, in denen gar nichts gelaufen ist: kein Report, unlesbarer
Report, null Tests eingesammelt, alle Tests uebersprungen. Die stumme Quelle
gehoert nicht dazu — dort ist die Suite gelaufen, und was sie erreicht hat, war
gruen. Beides unter einem Namen zu fuehren hiesse, sie auch unter einer Farbe
zu fuehren, und eine der beiden Farben waere falsch.

DIE QUELLE IST DAS JUNIT-XML, NICHT DER EXIT-CODE
-------------------------------------------------
Der Exit-Code von pytest sagt 0 fuer «alles gruen» und fuer «alles
uebersprungen» dasselbe. Das XML zaehlt Tests, Fehler, Fehlschlaege und
Uebersprungene getrennt, also wird es gelesen. Fehlt es, ist pytest gar nicht
bis zum Schreiben gekommen — auch das ist `unknown`, und zwar mit Grund.

Aufruf:
    python scripts/classify_live_run.py live-report.xml
    python scripts/classify_live_run.py live-report.xml --pytest-exit 1

Gibt `state=...` und `reason=...` auf stdout aus und haengt beides an
`$GITHUB_OUTPUT` an, wenn die Variable gesetzt ist. Der Exit-Code ist immer 0:
Ueber rot oder gruen entscheidet der Workflow, nicht dieser Reporter.
"""

from __future__ import annotations

import argparse
import os
import xml.etree.ElementTree as ET
from pathlib import Path

CLEAR = "clear"
FINDING = "finding"
UNKNOWN = "unknown"
#: Die Suite lief, aber eine Quelle schwieg. Eigener Name, weil dieser Fall als
#: einziger nichts feststellt und trotzdem gruen gehoert — siehe Kopf.
QUELLE_AUS = "quelle-aus"

#: Welche Zustaende den Job rot faerben. Steht hier und nicht im Workflow,
#: damit ein Test sie halten kann; `tests/test_classify_live_run.py` prueft,
#: dass die Bedingung in `live.yml` dieselbe Menge beschreibt.
ROTE_ZUSTAENDE = frozenset({FINDING, UNKNOWN})

# Praefix, mit dem ein Live-Test sich selbst ueberspringt, wenn die Quelle nicht
# geantwortet hat. `tests/test_live.py` importiert die Marke von hier — eine
# Kopie auf beiden Seiten wuerde beim naechsten Umformulieren auseinanderlaufen,
# und zwar still: Der Reporter faende die Marke nicht mehr und buchte wieder
# `finding`, ohne dass irgendetwas rot wird.
QUELLE_AUS_MARKE = "QUELLE-AUS:"

# Welche Quelle ein Live-Test misst, steht an seiner Klasse in
# `tests/test_live.py`. Bis 2026-11 nannte der Workflow in jedem Issue-Titel
# unfallstatistik.ch — auch fuer die sechs Issues, deren Ursache bei
# opendata.swiss oder beim BFS lag (#43, #50, #60, #78, #89, #90).
# Wer den Titel las, suchte am falschen Ort.
QUELLEN = {
    "TestLiveUvg": "unfallstatistik.ch",
    "TestLiveAPI": "Arbeitsmarktdaten (opendata.swiss, BFS, Kantone)",
}


def _quelle_aus(suites: list[ET.Element]) -> int:
    """Wie viele Tests haben sich uebersprungen, weil die Quelle stumm blieb?

    Gelesen wird das `message`-Attribut von `<skipped>`; dort steht der Grund
    von `pytest.skip(...)` woertlich, ohne Praefix (gemessen mit pytest 8 im
    JUnit-XML). Der Elementtext traegt zusaetzlich Datei und Zeile — er wird
    bewusst nicht gelesen, damit ein Testname, der die Marke zufaellig enthaelt,
    hier nichts ausloest.
    """
    return sum(
        1
        for suite in suites
        for skipped in suite.iter("skipped")
        if (skipped.get("message") or "").lstrip().startswith(QUELLE_AUS_MARKE)
    )


def betroffene_quellen(report: Path) -> str:
    """Die Quellen der gefallenen Tests, fuer Titel und Text des Issues.

    Leer, wenn nichts gefallen ist oder der Report fehlt — dann gibt es kein
    Issue, das einen Titel braeuchte. Eine Klasse ohne Eintrag in `QUELLEN`
    erscheint unter ihrem eigenen Namen statt unter einer geratenen Quelle.
    """
    try:
        root = ET.parse(report).getroot()
    except (ET.ParseError, OSError):
        return ""
    namen: list[str] = []
    for fall in root.iter("testcase"):
        if fall.find("failure") is None and fall.find("error") is None:
            continue
        klasse = (fall.get("classname") or "").rsplit(".", 1)[-1]
        name = QUELLEN.get(klasse, klasse or "unbekannte Quelle")
        if name not in namen:
            namen.append(name)
    return ", ".join(namen)


def classify(report: Path, pytest_exit: int | None = None) -> tuple[str, str]:
    """(state, reason) aus einem JUnit-XML und optional dem pytest-Exit-Code."""
    if not report.is_file():
        return (
            UNKNOWN,
            f"kein Report unter {report} — pytest ist nicht bis zum Schreiben "
            "gekommen" + (f" (Exit {pytest_exit})" if pytest_exit is not None else ""),
        )
    try:
        root = ET.parse(report).getroot()
    except (ET.ParseError, OSError) as exc:
        return UNKNOWN, f"{report} ist nicht lesbar: {exc}"

    suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))
    if not suites:
        return UNKNOWN, f"{report} enthaelt keine testsuite"

    def total(attr: str) -> int:
        return sum(int(s.get(attr) or 0) for s in suites)

    tests, failures, errors, skipped = (
        total("tests"),
        total("failures"),
        total("errors"),
        total("skipped"),
    )

    if failures or errors:
        return (
            FINDING,
            f"{failures} Fehlschlag/Fehlschlaege und {errors} Fehler von {tests} Test(s)",
        )
    if tests == 0:
        return (
            UNKNOWN,
            "null Tests eingesammelt — die Marke oder die Dateien haben sich "
            "bewegt, und ein Erfolg ohne Test ist kein Erfolg",
        )

    # Vor dem allgemeinen Uebersprungen-Zweig, weil diese Auskunft die genauere
    # ist: «alle uebersprungen» raet auf ein fehlendes Secret, hier steht die
    # Ursache fest. Seit dem 21.12.2026 trennt sie auch die Farbe des Laufs —
    # `quelle-aus` ist gruen, `unknown` rot. Kein Issue oeffnet oder schliesst
    # sich in beiden Faellen.
    stumm = _quelle_aus(suites)
    if stumm:
        return (
            QUELLE_AUS,
            f"{stumm} von {tests} Test(s) haben ihre Quelle nicht erreicht — "
            "ueber den Vertrag mit der Quelle ist damit nichts festgestellt, "
            "weder im Guten noch im Schlechten",
        )

    if tests - skipped == 0:
        return (
            UNKNOWN,
            f"alle {tests} Test(s) uebersprungen — meist ein fehlendes Secret oder "
            "eine nicht erfuellte Vorbedingung. Geprueft wurde nichts",
        )
    return CLEAR, f"{tests - skipped} von {tests} Test(s) ausgefuehrt, alle gruen"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="classify_live_run")
    ap.add_argument("report", type=Path, help="Pfad zum JUnit-XML von pytest")
    ap.add_argument("--pytest-exit", type=int, default=None)
    args = ap.parse_args(argv)

    state, reason = classify(args.report, args.pytest_exit)
    quellen = betroffene_quellen(args.report)
    print(f"state={state}")
    print(f"reason={reason}")
    if quellen:
        print(f"quellen={quellen}")

    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        # Zeilenumbruch raus, bevor der Grund in `$GITHUB_OUTPUT` geht: Die
        # `key=value`-Form endet an der ersten neuen Zeile, und was danach
        # steht, liest der Runner als naechstes Output. Ein Grund koennte so
        # ein `state=clear` nachschieben und den roten Lauf gruen faerben.
        flat = " ".join(reason.split())
        with open(out, "a", encoding="utf-8") as fh:
            fh.write(f"state={state}\n")
            fh.write(f"reason={flat}\n")
            # Nur wenn etwas gefallen ist: ohne Befund kein Issue, also auch
            # kein Titel. Ebenfalls auf eine Zeile gebracht, aus demselben Grund.
            if quellen:
                fh.write(f"quellen={' '.join(quellen.split())}\n")
    # Immer 0: Ueber rot oder gruen entscheidet der Workflow.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
