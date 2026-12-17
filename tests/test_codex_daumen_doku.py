"""Der 👍-Befund aus CLAUDE.md, gegen sich selbst und gegen den Abschnitt.

Am 16.12.2026 stellte sich heraus, dass die «abwesende Befundlos-Meldung»
nie abwesend war: Codex setzt eine 👍-Reaktion an den Koerper des PR, sobald
ein Lauf ohne Befund endet, und beschreibt das im selben Statuskommentar, der
zehn Wochen lang als Beleg fuer ihr Fehlen gelesen wurde.

WARUM DAS NOETIG IST
--------------------
Der Absatz traegt drei Zahlen (20 geprueft, 18 mit Reaktion, 2 ohne) und zwei
PR-Nummern, und alle fuenf haengen aneinander. Faellt eine Zeile weg oder
kommt ein Lauf dazu, bleiben die Zahlwoerter stehen — dieselbe stille Drift,
die `tests/test_codex_tabellen_doku.py` fuer die Tabellen faengt.

Gehalten wird ausserdem das englische Zitat. Es ist die ganze Grundlage des
Befunds; wird es beim Umformulieren verkuerzt, behauptet der Absatz etwas
ueber ein Verhalten, das so nicht dasteht.

WAS HIER NICHT GEPRUEFT WIRD
----------------------------
Ob die Reaktion heute noch gesetzt wird, und ob der Abstand von zwei bis drei
Sekunden stimmt. Beides steht hinter der GitHub-API und ist offline nicht
nachstellbar. Geprueft wird die innere Stimmigkeit des Absatzes und seine
Uebereinstimmung mit dem, was der Abschnitt anderswo ueber dieselben Laeufe
sagt.
"""

from __future__ import annotations

import pathlib
import re

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_CLAUDE_MD = _ROOT / "CLAUDE.md"

# Aufgezeichnet am 16.12.2026 aus dem Statuskommentar von PR #117
# (chatgpt-codex-connector[bot], Abschnitt «About Codex in GitHub»).
# Wortgleich auch im aeltesten gemessenen Kommentar, PR #73 vom 9.9.2026.
_ABOUT_SATZ = (
    "Codex reacts with 👀 while any review is running, comments if it has "
    "suggestions, and reacts with 👍 once all reviews finish with no findings."
)

_ZAHLWORT = {
    2: "zwei",
    3: "drei",
    10: "zehn",
    18: "achtzehn",
    20: "zwanzig",
}

_BEFUND = re.compile(
    r"\*\*Und die Befundlos-Meldung war nie weg: sie ist eine Reaktion\.\*\* .*?"
    r"Der Satz steht dort wortgleich seit (?P<erster>#\d+) vom (?P<datum>[\d.]+), "
    r"also seit dem ersten gemessenen Lauf\. Nachgemessen über alle "
    r"(?P<geprueft>\w+) PRs dieses Repos mit Statuskommentar "
    r"\(Positivkontrolle ausgegeben: (?P<kontrolle_a>\d+) von (?P<kontrolle_b>\d+) "
    r"ergaben eine Statuszeile, (?P<mit>\d+) von (?P<von>\d+) tragen die "
    r"Reaktion\)"
)

_TABELLE = re.compile(
    r"\| die (?P<mit>\d+) befundlosen Läufe \| ja, (?P<von_s>\d+)–(?P<bis_s>\d+) s "
    r"nach dem Urteil \| leer \| \| (?P<a>#\d+) und (?P<b>#\d+), die Läufe mit "
    r"Befund \| \*\*keine\*\* \| je ein Review \|"
)

_LUECKEN = re.compile(r"die (?P<treffer>\w+) Treffer sind belegt, die (?P<luecken>\w+) Lücken")

# Die beiden Laeufe mit Befund, wie der Abschnitt sie anderswo nennt.
_BEFUNDE_ANDERSWO = re.compile(
    r"Befunde gab es bisher auf (?P<a>#\d+) und (?P<b>#\d+), und beide kamen "
    r"nach dem Merge\."
)

# Die beiden Absagen, wie der Abschnitt sie anderswo nennt.
_ABSAGE_ERSTE = re.compile(r"Am [\d.]+ um \d\d:\d\d:\d\d UTC stand auf PR (?P<pr>#\d+) statt des")
_ABSAGE_ZWEITE = re.compile(r"Am [\d.]+ stand auf (?P<pr>#\d+) wortgleich dieselbe Meldung")
_ABSAGEN_HIER = re.compile(r"Die\s+Absagen auf (?P<a>#\d+) und (?P<b>#\d+) sähen hier aus")

_DREIERLEI = re.compile(r"Ihre Abwesenheit heisst dreierlei: (?P<faelle>.*?)\. Die\s+Absagen auf")


def _roh() -> str:
    """Die Datei auf einfache Leerzeichen normalisiert — die Saetze brechen um."""
    return " ".join(_CLAUDE_MD.read_text(encoding="utf-8").split())


def _genau_einer(regex: re.Pattern[str], was: str) -> dict[str, str]:
    treffer = regex.search(_roh())
    assert treffer, f"{was} steht nicht mehr in der Form, die dieser Test liest."
    return treffer.groupdict()


def test_der_erkenner_findet_den_absatz() -> None:
    """Kontrolle vor der Messung: Ein Erkenner, der nichts findet, prueft nichts."""
    fall = _genau_einer(_BEFUND, "Der Absatz zur 👍-Reaktion")
    assert fall["erster"].startswith("#"), fall
    tabelle = _genau_einer(_TABELLE, "Die Tabelle zur 👍-Reaktion")
    assert tabelle["a"] != tabelle["b"], "Die Tabelle nennt zweimal denselben PR."


def test_das_zitat_steht_wortgleich_da() -> None:
    """Das englische Zitat gegen die Aufzeichnung.

    Es traegt den ganzen Befund: dass der Bot sein Verhalten selbst nennt.
    Gekuerzt oder uebersetzt sagt der Absatz etwas ueber ein Verhalten, das so
    nicht belegt ist.
    """
    assert _ABOUT_SATZ in _roh(), (
        "Der aufgezeichnete Satz aus dem Statuskommentar steht nicht mehr "
        f"wortgleich in CLAUDE.md. Erwartet: «{_ABOUT_SATZ}»"
    )


def test_die_drei_zahlen_gehen_auf() -> None:
    """18 mit Reaktion und 2 ohne muessen die 20 geprueften ergeben.

    Alle drei Zahlen stehen mehrfach im Absatz, teils als Ziffer, teils als
    Zahlwort. Genau so faellt eine beim Nachtragen hinten herunter.
    """
    fall = _genau_einer(_BEFUND, "Der Absatz zur 👍-Reaktion")
    tabelle = _genau_einer(_TABELLE, "Die Tabelle zur 👍-Reaktion")
    luecken = _genau_einer(_LUECKEN, "Der Satz zu Treffern und Lücken")

    geprueft = int(fall["von"])
    mit = int(fall["mit"])
    ohne = geprueft - mit

    assert int(fall["kontrolle_a"]) == int(fall["kontrolle_b"]) == geprueft, (
        f"Die Positivkontrolle nennt {fall['kontrolle_a']} von "
        f"{fall['kontrolle_b']}, geprueft wurden {geprueft} PRs."
    )
    assert _ZAHLWORT[geprueft] == fall["geprueft"], (
        f"Der Satz sagt «{fall['geprueft']}» PRs, die Zahlen nennen {geprueft}."
    )
    assert int(tabelle["mit"]) == mit, (
        f"Die Tabelle nennt {tabelle['mit']} befundlose Läufe, der Satz davor {mit}."
    )
    assert _ZAHLWORT[mit] == luecken["treffer"], (
        f"Der Schlusssatz nennt «{luecken['treffer']}» Treffer, gemessen sind {mit}."
    )
    assert _ZAHLWORT[ohne] == luecken["luecken"], (
        f"Bei {geprueft} geprueften und {mit} Treffern bleiben {ohne} Lücken, "
        f"der Schlusssatz sagt «{luecken['luecken']}»."
    )
    assert int(tabelle["von_s"]) < int(tabelle["bis_s"]), (
        "Der Abstand in der Tabelle ist keine Spanne."
    )


def test_die_beiden_luecken_sind_die_laeufe_mit_befund() -> None:
    """Die Tabelle nennt zwei PRs ohne Reaktion — es muessen die beiden sein.

    Der Abschnitt fuehrt anderswo genau zwei Laeufe mit Befund. Nennt die
    Tabelle andere, ist der Befund ein anderer, als der Absatz behauptet: dann
    haette ein sauberer Lauf keine Reaktion bekommen, und die ganze
    Unterscheidung traegt nicht mehr.
    """
    tabelle = _genau_einer(_TABELLE, "Die Tabelle zur 👍-Reaktion")
    anderswo = _genau_einer(_BEFUNDE_ANDERSWO, "Der Satz zu den beiden Befunden")
    assert {tabelle["a"], tabelle["b"]} == {anderswo["a"], anderswo["b"]}, (
        f"Die Tabelle nennt {tabelle['a']} und {tabelle['b']}, der Abschnitt "
        f"nennt {anderswo['a']} und {anderswo['b']} als die Läufe mit Befund."
    )


def test_die_abwesenheit_nennt_drei_faelle_und_beide_absagen() -> None:
    """«Dreierlei» muss drei Faelle sein, und die Absagen die gemessenen.

    Die Zusicherung des Absatzes steht auf dieser Aufzaehlung: Ist einer der
    drei Faelle verschwunden, liest sich die fehlende Reaktion wieder
    eindeutiger, als sie ist — und das ist genau der Fehler, um den der ganze
    Abschnitt geht.
    """
    dreierlei = _genau_einer(_DREIERLEI, "Der Satz zur Abwesenheit der Reaktion")
    faelle = [t.strip() for t in re.split(r",| oder ", dreierlei["faelle"]) if t.strip()]
    assert len(faelle) == 3, f"«Dreierlei» zaehlt {len(faelle)} Fälle auf: {faelle}"

    hier = _genau_einer(_ABSAGEN_HIER, "Der Satz zu den beiden Absagen")
    erste = _genau_einer(_ABSAGE_ERSTE, "Der Absatz zur ersten Absage")
    zweite = _genau_einer(_ABSAGE_ZWEITE, "Der Absatz zur zweiten Absage")
    assert {hier["a"], hier["b"]} == {erste["pr"], zweite["pr"]}, (
        f"Hier stehen {hier['a']} und {hier['b']}, gemessen sind die Absagen "
        f"auf {erste['pr']} und {zweite['pr']}."
    )
