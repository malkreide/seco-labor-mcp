"""Die dritte Art, auf die eine Gegenprobe taeuscht — am eigenen Text gemessen.

CLAUDE.md haelt in Teil 1 fest, dass eine Probe greifen kann, ohne die
Zusicherung zu entschaerfen: Die geprueften Zeichen stehen noch an einer
zweiten Stelle desselben Textes. Das ist keine Erinnerung, sondern an diesem
Repo nachzurechnen — die zweite Stelle steht in CLAUDE.md und laesst sich
zaehlen.

WARUM DAS NOETIG IST
--------------------
Die Gegenprobe ist das Werkzeug, das einen blinden Test aufdecken soll. Faellt
sie selbst aus, sieht das in der Bilanz aus wie ein blinder Test — und die
naechste Handlung waere, eine funktionierende Zusicherung umzubauen. Zwei Wege
dahin waren schon gemessen (die Probe greift nicht; der Parser liest ihr
Ergebnis falsch); dieser dritte sieht in der Bilanz genauso aus und hat eine
andere Ursache.

WAS HIER NICHT GEPRUEFT WIRD
----------------------------
Die Erhebung, wie viele Zusicherungen dieser Bauart im Repo stehen. Sie ist der
Stand des 21.12.2026 und waere morgen eine andere Zahl; ein Gate darueber
verlangte, einen datierten Satz umzuschreiben — genau die Falle, die derselbe
Teil der Datei beschreibt. Geprueft wird die *Eigenschaft* an der Stelle, an
der sie gebissen hat, und die Erhebung nur gegen sich selbst.

Hier stand zuerst ein fuenfter Test, der die Mechanik an einem selbstgebauten
Text vorfuehrte: zwei Vorkommen, eines entfernt, die lose Pruefung haelt und
die gebundene faellt. Er ist entfernt, weil die Gegenprobe keinen Weg fand,
ihn zu widerlegen — und zwar grundsaetzlich nicht: Sein Gegenstand ist das
Verhalten von `in` und `re.search`, also der Sprache, und nicht etwas in
diesem Repo. Damit faellt er unter denselben Satz wie jeder Test, der gruen
bleibt, wenn man die Implementierung entfernt. Die Mechanik misst
`test_die_marke_steht_wirklich_zweimal_im_filterabsatz` ohnehin, und zwar am
wirklichen Text.
"""

from __future__ import annotations

import pathlib
import re

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_CLAUDE_MD = _ROOT / "CLAUDE.md"

# Der Satz, der die Marke als Unterscheidungsmerkmal benennt — und damit die
# Stelle, die die Probe von damals getroffen hat.
_BENENNENDER_SATZ = re.compile(
    r"Unterschieden sind sie an zwei Stellen: am Präfix `(?P<marke>[^`]+)` und "
    r"daran, dass im Quelltext `[^`]+` uneingesetzt steht"
)

_ZAHLWORT = {
    2: "Zwei",
    5: "Fünf",
    9: "Neun",
    11: "Elf",
    12: "Zwölf",
}


def _flach() -> str:
    return " ".join(_CLAUDE_MD.read_text(encoding="utf-8").split())


def _rumpf(anfang: str, ende: str) -> str:
    """Einen Absatz zwischen zwei woertlichen Marken holen, mit Kontrolle."""
    text = _flach()
    treffer = re.search(re.escape(anfang) + r"(?P<rumpf>.*?)" + re.escape(ende), text)
    assert treffer, f"Absatz nicht gefunden: «{anfang[:60]}…»"
    return treffer["rumpf"]


def _filterabsatz() -> str:
    return _rumpf(
        "**Und am 21.12.2026 traf ein Filter den Quelltext statt der Ausgabe.**",
        "Der Fund hängt an `tests/test_log_filter_doku.py`.",
    )


def _bauartabsatz() -> str:
    return _rumpf(
        "**Und am selben Tag hat eine Probe gegriffen und trotzdem nichts gemessen.**",
        "Der Fund hängt an `tests/test_gegenprobe_bauart_doku.py`.",
    )


def test_der_erkenner_findet_beide_absaetze() -> None:
    """Kontrolle vor der Messung: Ein Erkenner, der nichts findet, prueft nichts."""
    assert len(_filterabsatz()) > 500, "Der Filter-Absatz ist unerwartet kurz."
    assert len(_bauartabsatz()) > 500, "Der Bauart-Absatz ist unerwartet kurz."


def test_die_marke_steht_wirklich_zweimal_im_filterabsatz() -> None:
    """Der Kern des Befunds, am Text selbst.

    Steht die Marke nur noch einmal, ist der Absatz falsch — dann war die
    Zusicherung sehr wohl zu widerlegen, und der Befund gehoert berichtigt,
    nicht dieser Test.
    """
    rumpf = _filterabsatz()
    satz = _BENENNENDER_SATZ.search(rumpf)
    assert satz, "Der benennende Satz steht nicht mehr im Filter-Absatz."
    marke = satz["marke"]

    assert rumpf.count(marke) == 2, (
        f"«{marke}» steht {rumpf.count(marke)}x im Filter-Absatz, erwartet 2 — "
        "einmal im benennenden Satz und einmal im zitierten Ausgabeblock. Bei "
        "einem einzigen Vorkommen trifft der Befund nicht mehr zu."
    )

    # Und die zweite Stelle liegt wirklich ausserhalb des benennenden Satzes:
    # Ohne diesen Satz bleibt noch genau eine uebrig.
    ohne = rumpf.replace(satz.group(0), "")
    assert ohne.count(marke) == 1, (
        f"Nach Entfernen des benennenden Satzes stehen {ohne.count(marke)} "
        "Vorkommen da, erwartet eines — sonst sitzen beide im selben Satz und "
        "die Probe haette sehr wohl gegriffen."
    )


def test_der_absatz_nennt_die_drei_arten_mit_ihren_daten() -> None:
    """Die Querverweise duerfen nicht ins Leere zeigen.

    Der Absatz beruft sich auf zwei fruehere Faelle. Verschwinden die, steht
    hier eine Begruendung ohne Beleg — dieselbe Pruefung wie beim genannten
    Live-Waechter in `tests/test_ckan_basis.py`.
    """
    text = _flach()
    rumpf = _bauartabsatz()

    verweise = re.search(
        r"Die Probe greift nicht \((?P<erst>[\d.]+), maskierte Backticks\), oder "
        r"der Parser liest ihr Ergebnis falsch \((?P<zweit>[\d.]+), `SUBFAILED`\)",
        rumpf,
    )
    assert verweise, "Der Absatz nennt die beiden frueheren Arten nicht mehr."

    assert f"Am {verweise['erst']} sollten sieben Verfälschungen" in text, (
        f"Zum {verweise['erst']} steht kein Absatz über die Probe, die nicht griff."
    )
    assert f"**Und am {verweise['zweit']} traf es das Gerüst der Gegenprobe selbst.**" in text, (
        f"Zum {verweise['zweit']} steht kein Absatz über den `SUBFAILED`-Parser."
    )
    assert "`SUBFAILED`" in text, "Die Marke `SUBFAILED` steht nicht mehr in der Datei."


def test_die_erhebung_geht_gegen_sich_selbst_auf() -> None:
    """Die Tabelle gegen die Zahl, die der Satz darueber nennt.

    Gerechnet wird NICHT gegen das heutige Repo: Die Erhebung ist datiert, und
    ein Gate gegen die Gegenwart verlangte, einen Satz über einen vergangenen
    Tag umzuschreiben. Geprueft wird deshalb nur, dass die Zeilen die genannte
    Summe ergeben.
    """
    rumpf = _bauartabsatz()

    kopf = re.search(
        r"ist am (?P<datum>[\d.]+) erhoben, nach der Berichtigung\.\*\* "
        r"(?P<wort>\w+) Zusicherungen dieser Form",
        rumpf,
    )
    assert kopf, "Der Satz über die Erhebung steht nicht mehr in der gelesenen Form."

    zeilen = re.findall(r"\| [^|]+ \| (\d+) \| ([^|]+) \|", rumpf)
    assert len(zeilen) == 3, f"{len(zeilen)} Tabellenzeilen gefunden, erwartet drei."
    summe = sum(int(zahl) for zahl, _ in zeilen)

    erwartet = _ZAHLWORT.get(summe)
    assert erwartet is not None, f"Für die Summe {summe} fehlt das Zahlwort."
    assert kopf["wort"] == erwartet, (
        f"Die Tabelle ergibt {summe} ({erwartet}), der Satz nennt «{kopf['wort']}»."
    )

    # Und keine Zeile darf als verwundbar ausgewiesen sein — der Absatz
    # behauptet ausdruecklich, die eine verwundbare sei die berichtigte. Das
    # Urteil kommt aus derselben Zerlegung wie die Zahl, damit es nicht an einem
    # eigenen Muster haengt, das ins Leere greifen koennte.
    urteile = [urteil.strip() for _, urteil in zeilen]
    assert all(u.startswith("nein") for u in urteile), (
        f"Eine Zeile weist Verwundbarkeit aus ({urteile}) — dann stimmt der "
        "Satz darunter nicht, der genau eine verwundbare nennt, die berichtigte."
    )
