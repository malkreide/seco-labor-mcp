"""Die Reihe der roten Live-Läufe bleibt an die Suite und an den Workflow gebunden.

Der Abschnitt «Sechs Tage später ist der Befund isoliert» in `CLAUDE.md` nennt
eine Tabelle mit sechs Läufen, zwei Gruppen von Testnamen und die Zahl der
UVG-Live-Tests. Der Abschnitt «Der cron ist eine Absichtserklärung» in Teil 2
zitiert die Kadenz aus `.github/workflows/live.yml`.

Beides sind Behauptungen über Dinge, die im Repo stehen: über Testfunktionen in
`tests/test_live.py` und über eine Zeile in einem Workflow. Benannt werden sie
in Prosa, und Prosa veraltet still — dieselbe Klasse wie
`tests/test_zweihundert_ohne_json_doku.py`, nur eine Ebene weiter: Dort gehen
zwei Prosastellen gegeneinander, hier geht Prosa gegen Code.

WAS HIER NICHT GEPRUEFT WIRD
----------------------------
Ob die Quelle heute noch so antwortet, und ob die Läufe wirklich diese Zahlen
hatten. Das sind Aufzeichnungen vom 11. bis 16.12.2026; sie sollen sich nicht
mehr ändern. Geprüft wird, dass die Tabelle sich nicht selbst widerspricht und
dass die genannten Tests und die zitierte Kadenz noch existieren.

WARUM DIE UEBERSPRUNGENEN GERECHNET WERDEN
------------------------------------------
Die 11 und die 14 sind die einzigen Zahlen der Tabelle, die aus etwas anderem
folgen: aus der Zahl der UVG-Live-Tests und aus den drei zusaetzlich
uebersprungenen CKAN-Tests. Genau diese Rechnung war der Befund — zwei Naechte
sahen gleich rot aus und massen weniger.
"""

from __future__ import annotations

import pathlib
import re

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_CLAUDE_MD = _ROOT / "CLAUDE.md"
_LIVE = _ROOT / "tests" / "test_live.py"
_WORKFLOW = _ROOT / ".github" / "workflows" / "live.yml"

_ZEILE = re.compile(
    r"^\| (?P<tag>\d\d\.\d\d) \| (?P<failed>\d+) \| (?P<passed>\d+) \| (?P<skipped>\d+) \|",
    re.M,
)
_UVG_GRUEN = re.compile(r"`TestLiveUvg` stand (?P<n>\d+) von (?P<m>\d+) grün")
_CRON = re.compile(r"Stunden nach `(?P<cron>[\d*/, ]+)`")
_SPANNE = re.compile(r"zwischen\s+(?P<min>\d+,\d+) und (?P<max>\d+,\d+) Stunden")
_ANSTIEG = re.compile(r"\((?P<von>\d+,\d+) → (?P<bis>\d+,\d+) h\)")

# Tests, die der Abschnitt nennt und die es nicht mehr gibt.
#
# Prosa ueber einen vergangenen Tag laesst sich nicht nachziehen, ohne falsch
# zu werden: «Gefallen sind genau die drei Zuercher Tests» beschreibt den
# 16.12.2026, und an diesem Tag hiess einer von ihnen so. Ein Gate, das solche
# Namen gegen die *heutige* Suite rechnet, verlangt genau die Aenderung, vor
# der der Absatz «zwei Arten von Zahl» in `CLAUDE.md` warnt — es meldet sich
# als roter Test, also dort, wo man am ehesten den Text nachzieht statt die
# Messung. Genau das ist am 2026-12-21 passiert.
#
# Ein Eintrag ist deshalb kein Freibrief, sondern eine datierte Abmeldung mit
# Nachfolger, und `test_jeder_abgemeldete_test_hat_einen_nachfolger` prueft
# beide Haelften. Eine blosse *Umbenennung* kommt hier nicht durch: Der alte
# Name fehlte dann ebenso, aber es gaebe keinen Nachfolger zu nennen, der die
# Zusicherung des alten weiterfuehrt.
_ABGEMELDET = {
    "test_der_slug_ist_fuer_zh_ein_weg_zurueck": (
        "2026-12-21",
        "test_zuerich_ist_weiterhin_zurueckgezogen",
    ),
}


def _md() -> str:
    return _CLAUDE_MD.read_text(encoding="utf-8")


def _einzeilig() -> str:
    return " ".join(_md().split())


def _tabelle() -> list[dict[str, int | str]]:
    zeilen = [m.groupdict() for m in _ZEILE.finditer(_md())]
    return [
        {"tag": z["tag"], **{k: int(z[k]) for k in ("failed", "passed", "skipped")}} for z in zeilen
    ]


def _genannte_tests(nach: str) -> list[str]:
    """Die `test_…`-Namen, die ein bestimmter Satz des Abschnitts nennt."""
    text = _einzeilig()
    i = text.find(nach)
    assert i != -1, f"Satz nicht gefunden: {nach!r}"
    # Bis zum Satzende, damit nicht die Namen des naechsten Absatzes mitkommen.
    ende = text.find(". ", i + len(nach))
    assert ende != -1, "kein Satzende gefunden"
    return re.findall(r"`(test_\w+)`", text[i:ende])


def _uvg_live_faelle() -> int:
    """Die Zahl der UVG-Live-Testfaelle, Parametrisierung mitgezaehlt.

    Gezaehlt wird aus `tests/test_live.py` und nicht hier aufgelistet: Eine
    Liste an dieser Stelle waere eine zweite Quelle fuer dieselbe Zahl.
    """
    text = _LIVE.read_text(encoding="utf-8")
    i = text.find("class TestLiveUvg")
    assert i != -1, "class TestLiveUvg nicht gefunden"
    klasse = text[i:]
    anzahl = 0
    for m in re.finditer(r"\n    (?:async )?def (test_\w+)\(", klasse):
        # Der Dekorator-Block haengt ohne Leerzeile an der Funktion; alles
        # davor gehoert zur vorherigen.
        block = klasse[: m.start()].split("\n\n")[-1]
        faelle = re.findall(r"parametrize\(\s*\"[^\"]+\",\s*\[([^\]]*)\]", block)
        anzahl += len([x for x in faelle[-1].split(",") if x.strip()]) if faelle else 1
    assert anzahl > 0, "keine UVG-Live-Tests gefunden — Erkenner pruefen"
    return anzahl


def test_die_tabelle_hat_sechs_laeufe_in_der_reihenfolge() -> None:
    """Kontrolle vor der Messung: Ein Erkenner ohne Treffer prueft nichts."""
    tabelle = _tabelle()
    assert len(tabelle) == 6, f"erwartet sind sechs Lauf-Zeilen, gefunden {len(tabelle)}"
    tage = [z["tag"] for z in tabelle]
    assert tage == sorted(tage), f"die Laeufe stehen nicht in zeitlicher Folge: {tage}"


def test_der_isolierende_lauf_misst_alles() -> None:
    """Die Aussage des Abschnitts haengt daran, dass am 16.12. nichts fehlte."""
    letzte = _tabelle()[-1]
    assert letzte["skipped"] == 0, (
        f"der Lauf vom {letzte['tag']} hat {letzte['skipped']} uebersprungene Tests — "
        "dann isoliert er den Befund nicht, und der Abschnitt behauptet zu viel"
    )
    zh = _genannte_tests("Gefallen sind genau die drei Zürcher Tests")
    assert len(zh) == letzte["failed"], (
        f"die Tabelle nennt {letzte['failed']} Fehlschlaege, der Satz daneben {len(zh)} Tests"
    )


def test_die_genannten_tests_gibt_es_noch() -> None:
    """Prosa gegen Code: Jeder benannte Test muss in der Live-Suite stehen."""
    vorhanden = set(re.findall(r"def (test_\w+)\(", _LIVE.read_text(encoding="utf-8")))
    genannt = _genannte_tests("Gefallen sind genau die drei Zürcher Tests") + _genannte_tests(
        "traf es auch drei Tests, die am 14.12. noch bestanden hatten"
    )
    assert genannt, "keine Testnamen im Abschnitt gefunden — Erkenner pruefen"
    fehlend = [n for n in genannt if n not in vorhanden and n not in _ABGEMELDET]
    assert not fehlend, (
        f"der Abschnitt nennt Tests, die es in tests/test_live.py nicht mehr gibt: "
        f"{fehlend}. Ist der Test umbenannt, gehoert der Abschnitt nachgezogen; "
        f"ist er entfallen, weil sein Befund erledigt ist, gehoert er mit "
        f"Nachfolger in `_ABGEMELDET` — und der Abschnitt bleibt, wie er ist."
    )


def test_jeder_abgemeldete_test_hat_einen_nachfolger() -> None:
    """Die Abmeldung ist eine Zusicherung und keine Ausnahme.

    Zwei Haelften: Der abgemeldete Name darf wirklich nicht mehr dastehen —
    sonst ist der Eintrag Altlast und das Gate um einen Namen schwaecher —,
    und der benannte Nachfolger muss dastehen. Ohne die zweite Haelfte waere
    `_ABGEMELDET` eine Liste, auf die man schreibt, was gerade stoert.
    """
    vorhanden = set(re.findall(r"def (test_\w+)\(", _LIVE.read_text(encoding="utf-8")))
    assert vorhanden, "keine Tests in tests/test_live.py gefunden — Erkenner pruefen"
    for name, (tag, nachfolger) in _ABGEMELDET.items():
        assert name not in vorhanden, (
            f"{name} steht wieder in tests/test_live.py — die Abmeldung vom {tag} "
            "ist gegenstandslos und gehoert aus `_ABGEMELDET` entfernt"
        )
        assert nachfolger in vorhanden, (
            f"{name} ist am {tag} abgemeldet worden, aber sein Nachfolger "
            f"{nachfolger} steht nicht in tests/test_live.py — dann ist die "
            "Zusicherung ersatzlos weg"
        )


def test_die_uvg_zahl_stimmt_mit_der_suite_ueberein() -> None:
    """«11 von 11» ist eine Behauptung ueber die Zahl der UVG-Live-Faelle."""
    treffer = _UVG_GRUEN.search(_einzeilig())
    assert treffer, "der Satz zu «TestLiveUvg stand … von … grün» steht nicht mehr da"
    assert treffer["n"] == treffer["m"], (
        f"der Abschnitt sagt {treffer['n']} von {treffer['m']} — das ist nicht «alle gruen»"
    )
    faelle = _uvg_live_faelle()
    assert int(treffer["m"]) == faelle, (
        f"der Abschnitt nennt {treffer['m']} UVG-Live-Tests, tests/test_live.py hat {faelle}"
    )


def test_die_uebersprungenen_der_beiden_naechte_rechnen_sich_auf() -> None:
    """Der eigentliche Befund: 14 = 11 + die drei zusaetzlich ausgefallenen."""
    nach_tag = {z["tag"]: z for z in _tabelle()}
    vierzehnter, fuenfzehnter = nach_tag["14.12"], nach_tag["15.12"]
    assert vierzehnter["skipped"] == _uvg_live_faelle(), (
        f"am 14.12. stehen {vierzehnter['skipped']} uebersprungene Tests, die UVG-Suite hat "
        f"{_uvg_live_faelle()} Faelle — dann war nicht genau sie es"
    )
    zusaetzlich = _genannte_tests("traf es auch drei Tests, die am 14.12. noch bestanden hatten")
    assert fuenfzehnter["skipped"] == vierzehnter["skipped"] + len(zusaetzlich), (
        f"am 15.12. stehen {fuenfzehnter['skipped']} uebersprungene Tests; aus "
        f"{vierzehnter['skipped']} plus {len(zusaetzlich)} benannten folgt etwas anderes"
    )


def test_die_zitierte_kadenz_steht_so_im_workflow() -> None:
    """Teil 2 zitiert den cron — ein geaenderter Plan macht das Zitat falsch."""
    treffer = _CRON.search(_einzeilig())
    assert treffer, "der Abschnitt zur Kadenz zitiert keinen cron mehr"
    workflow = _WORKFLOW.read_text(encoding="utf-8")
    crons = re.findall(r'- cron: "([^"]+)"', workflow)
    assert len(crons) == 1, f"live.yml fuehrt {len(crons)} cron-Zeilen: {crons}"
    assert treffer["cron"] == crons[0], (
        f"CLAUDE.md zitiert `{treffer['cron']}`, live.yml faehrt `{crons[0]}`"
    )


def test_der_verzug_liegt_innerhalb_der_genannten_spanne() -> None:
    """Der genannte Anstieg muss in die genannte Spanne passen."""
    einzeilig = _einzeilig()
    spanne = _SPANNE.search(einzeilig)
    anstieg = _ANSTIEG.search(einzeilig)
    assert spanne and anstieg, "Spanne oder Anstieg stehen nicht mehr im Abschnitt"
    komma = lambda s: float(s.replace(",", "."))  # noqa: E731
    unten, oben = komma(spanne["min"]), komma(spanne["max"])
    assert unten < oben, f"die Spanne {unten}–{oben} ist verkehrt herum"
    for wert in (komma(anstieg["von"]), komma(anstieg["bis"])):
        assert unten <= wert <= oben, (
            f"der genannte Verzug {wert} h liegt ausserhalb der Spanne {unten}–{oben} h"
        )
    assert komma(anstieg["von"]) < komma(anstieg["bis"]), (
        "der «Anstieg» faellt — dann ist es keiner"
    )
