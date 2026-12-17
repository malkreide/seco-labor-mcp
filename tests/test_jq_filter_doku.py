"""Der Escape-Befund vom 15.12.2026, an der Sache gemessen.

CLAUDE.md behauptet in Teil 1, ein `grep` nach `"status":"[a-z]*"` treffe die
Ausgabe von `jq` nicht, weil der Marker darin escaped steht. Das ist keine
Erinnerung, sondern nachstellbar: Die beiden Formen desselben Kommentars
liegen hier nebeneinander, und der Unterschied ist messbar.

WARUM DAS NOETIG IST
--------------------
Die Schleife, die den Fund ausgeloest hat, lief 24 Durchgaenge lang ins Leere
und meldete danach einen Zustand, den sie nie geprueft hatte. Haette sie
gestimmt, waere es die groesste Abweichung der ganzen Codex-Reihe gewesen —
240 s gegen 3 min 11 s als bisherigen Hoechstwert. Der Absatz lebt also von
zwei Dingen: dass der Filter wirklich blind ist, und dass seine Zahlen
aufgehen.

WAS HIER NICHT GEPRUEFT WIRD
----------------------------
Ob `gh --jq` in jeder Version so ausgibt. Gemessen ist die Kodierung, nicht
das Werkzeug: Die escapete Form entsteht hier durch `json.dumps`, so wie jeder
JSON-Erzeuger sie erzeugt. Eine Version, die den Koerper unescaped ausgaebe,
waere kein Gegenbeweis, sondern ein anderer Fall.
"""

from __future__ import annotations

import json
import pathlib
import re

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_CLAUDE_MD = _ROOT / "CLAUDE.md"

# Der Statuskommentar von PR #114, abgefragt am 15.12.2026 um 05:30:57 UTC.
# Wortgetreu aus der GitHub-API, nur um die Darstellung darunter gekuerzt;
# nachgebildet ist nichts. Eine erfundene Fassung koennte genau die Annahme
# bestaetigen, gegen die dieser Test gebaut ist.
_KOERPER = (
    "<!-- codex-pull-request-review-summary -->\n"
    '<!-- codex-review-state:v1 {"code_review":{"commit_sha":'
    '"a0b12db612499d85bc100986b41787a373c2f4d6","has_any_findings":false,'
    '"has_unresolved_findings":false,"status":"completed"},'
    '"security_review":{"commit_sha":null,"has_any_findings":null,'
    '"has_unresolved_findings":null,"status":null}} -->\n'
)

# Genau das Muster aus dem Aufruf, der blind blieb.
_NAIV = re.compile(r'"status":"[a-z]*"')


def _wie_jq(koerper: str) -> str:
    """Den Koerper so einpacken, wie `jq` ihn als Feld eines Objekts ausgibt."""
    return json.dumps({"created_at": "2026-12-15T05:26:02Z", "body": koerper})


def _parsend(ausgabe: str) -> str | None:
    """Der Handgriff aus dem Absatz: erst parsen, dann im Inhalt suchen."""
    koerper = json.loads(ausgabe)["body"]
    treffer = re.search(r'"code_review":\{[^}]*"status":"(?P<s>[a-z]+)"', koerper)
    return treffer.group("s") if treffer else None


def test_der_naive_filter_trifft_den_escapeten_marker_nicht() -> None:
    """Die Messung — mit der Positivkontrolle, die damals gefehlt hat.

    Ohne die Kontrolle am rohen Koerper waere nicht zu unterscheiden, ob das
    Muster an der Kodierung scheitert oder von vornherein falsch ist. Genau
    diese Unterscheidung ist der Fund.
    """
    roh = _NAIV.findall(_KOERPER)
    assert roh, (
        "Das Muster trifft schon den rohen Koerper nicht — dann misst dieser "
        "Test nicht die Kodierung, sondern einen Tippfehler im Muster."
    )
    assert '"status":"completed"' in roh, (
        f"Im rohen Koerper steht {roh}, erwartet war der abgeschlossene Zustand."
    )

    escaped = _wie_jq(_KOERPER)
    assert not _NAIV.findall(escaped), (
        "Der naive Filter trifft die jq-Ausgabe doch — dann ist der Absatz in "
        "CLAUDE.md falsch und gehoert gestrichen, nicht dieser Test."
    )
    assert '\\"status\\":\\"completed\\"' in escaped, (
        "Die eingepackte Form enthaelt den escapeten Marker nicht — dann bildet "
        "`_wie_jq` nicht nach, was der Absatz beschreibt."
    )


def test_der_parsende_extraktor_trifft_in_beiden_formen() -> None:
    """Der Handgriff selbst: erst parsen, dann suchen — und zwar den richtigen Zustand.

    Mitgeprueft ist, dass `security_review` nicht gewinnt. Dessen `status` ist
    `null`; ein Muster, das bloss das erste `"status"` nimmt, kaeme je nach
    Reihenfolge der Felder auf das falsche Feld.
    """
    assert _parsend(_wie_jq(_KOERPER)) == "completed"
    assert _parsend(_wie_jq(_KOERPER.replace('"completed"', '"running"'))) == "running"


def test_die_zahlen_des_absatzes_gehen_auf() -> None:
    """Die Zahlen im Absatz gegen sich selbst und gegen die Laufzeit-Tabelle.

    Drei Behauptungen: ein Abstand und eine Zahl von Durchgaengen ergeben die
    gemeldete Gesamtzeit; die wirkliche Laufzeit steht so in der Tabelle; und
    die gemeldete Gesamtzeit haette den bisherigen Hoechstwert ueberboten —
    ohne das Letzte waere der Satz ueber die Gefaehrlichkeit gegenstandslos.
    """
    text = " ".join(_CLAUDE_MD.read_text(encoding="utf-8").split())

    fall = re.search(
        r"\*\*Am (?P<datum>[\d.]+) dieselbe Zitierebene, in der Gegenrichtung\.\*\*"
        r".*?Statuskommentar alle (?P<wort>\w+) Sekunden ab und prüfte ihn auf "
        r"«completed».*?vollen (?P<runden>\d+) Durchgänge und meldete «NACH "
        r"(?P<gesamt>\d+) s IMMER NOCH NICHT COMPLETED»\. Der Lauf war nach "
        r"\*\*(?P<echt>\d+) Sekunden\*\* fertig",
        text,
    )
    assert fall, "Der Absatz zum blinden Filter steht nicht mehr in der gelesenen Form."

    assert {"zehn": 10, "fünf": 5, "zwanzig": 20}[fall["wort"]] * int(fall["runden"]) == int(
        fall["gesamt"]
    ), f"{fall['runden']} Durchgänge à {fall['wort']} Sekunden ergeben nicht {fall['gesamt']} s."

    # Gerechnet wird gegen die Tabelle am Tag des Absatzes. Vorher stand hier
    # die ganze Tabelle, und der Lauf vom 17.12.2026 (4 min 43 s) machte den
    # datierten Satz rot, obwohl er stimmt — der vierte Fall dieser Bauart.
    grenze = _datum(fall["datum"])
    dauern = [
        _dauer_sek(zelle)
        for tag, zelle in re.findall(
            r"\| #\d+ \| (\d+\.\d+\.\d+) \| [\d:]+ \| [\d:]+ \| ([^|]+?) \|", text
        )
        if _datum(tag) <= grenze
    ]
    assert dauern, f"Keine Zeile der Laufzeit-Tabelle vom {fall['datum']} oder davor."
    assert int(fall["echt"]) in dauern, (
        f"Der Absatz nennt {fall['echt']} s als wirkliche Laufzeit; die "
        "Laufzeit-Tabelle führt diesen Wert nicht."
    )
    assert int(fall["gesamt"]) > max(dauern), (
        f"Die gemeldeten {fall['gesamt']} s liegen nicht über dem Höchstwert "
        f"vom {fall['datum']} ({max(dauern)} s) — dann hätte der blinde Filter "
        "keine Abweichung vorgetäuscht, und der Absatz verliert seinen Grund."
    )


def _datum(roh: str) -> tuple[int, int, int]:
    """«15.12.2026» als vergleichbares Tripel."""
    tag, monat, jahr = (int(x) for x in roh.split("."))
    return (jahr, monat, tag)


def _dauer_sek(zelle: str) -> int:
    treffer = re.fullmatch(r"(?:(\d+) min )?(\d+) s", zelle.strip())
    assert treffer, f"Dauerangabe «{zelle}» nicht lesbar."
    minuten, sekunden = treffer.group(1), treffer.group(2)
    return (int(minuten) if minuten else 0) * 60 + int(sekunden)
