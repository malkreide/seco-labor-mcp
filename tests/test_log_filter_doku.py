"""Der Log-Filter-Befund vom 21.12.2026, an den beiden Laeufen gemessen.

CLAUDE.md behauptet in Teil 1, ein Stichwortfilter ueber ein ganzes
GitHub-Job-Log treffe den Quelltext eines Schritts und nicht dessen Ausgabe,
weil der Runner den `script:`-Koerper in den Gruppenblock schreibt. Das ist
keine Erinnerung: Die beiden Formen derselben Zeile liegen hier nebeneinander,
einmal als Programmtext und einmal als Ausgabe, und der Unterschied ist
messbar.

WARUM DAS NOETIG IST
--------------------
Der Filter meldete zwei Treffer in einem Schritt, der null Zeilen gedruckt
hat. Einer davon liest sich wie dessen Auskunft («Am Issue wurde nichts
geaendert») und stammt aus einem Zweig, der in jenem Lauf gar nicht laufen
konnte. Ein Muster, das nichts trifft, faellt irgendwann auf; eines, das den
eigenen Quelltext trifft, bestaetigt jeden Zweig, den das Skript ueberhaupt
enthaelt.

WAS HIER NICHT GEPRUEFT WIRD
----------------------------
Ob jeder Schritttyp seinen Koerper so ausschreibt. Belegt sind
`actions/github-script` und `run:`; ein dritter Fall waere ein anderer Fall
und kein Gegenbeweis. Ebenso wenig geprueft ist, ob GitHub die Marken
`##[group]` und `##[warning]` auf Dauer so schreibt — faellt dieser Test, weil
sie sich geaendert haben, gehoert der Absatz berichtigt und nicht der Test.
"""

from __future__ import annotations

import pathlib
import re

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_CLAUDE_MD = _ROOT / "CLAUDE.md"
_LIVE_YML = _ROOT / ".github" / "workflows" / "live.yml"

# Die Zeile, auf die es ankommt — Quelltext, mit uneingesetztem `${reason}`.
# Wortgetreu aus beiden Logs; sie steht dort zeichengleich.
_QUELLZEILE = (
    "  core.warning(`Live-Suite nicht ausgewertet: ${reason}. Am Issue wurde nichts geaendert.`);"
)

# Lauf 50803204448 vom 21.12.2026, 12:43 UTC, Zustand `clear`: Der Schritt lief
# und druckte nichts. Wortgetreu, nur in der Mitte gekuerzt — jede behaltene
# Zeile steht so im Log (471, 472, 473, 491-493, 510-512, 633, 634).
_LAUF_CLEAR = [
    "##[group]Run actions/github-script@v9",
    "with:",
    "  script: const state = process.env.LIVE_STATE;",
    "// eigenes, knappes Rate-Limit und indexiert verzoegert — ein frisch",
    "// geoeffnetes Issue findet sie unter Umstaenden nicht, und dann",
    "// legt der naechste rote Lauf ein zweites an.",
    "  // ein gruener Lauf ohne erreichte Quelle ist kein Freispruch.",
    _QUELLZEILE,
    "  return;",
    "##[endgroup]",
    "Post job cleanup.",
]

# Lauf 50783257480 desselben Tages, 10:44 UTC, Zustand `unknown`: Derselbe
# Zweig ist wirklich gelaufen. Zeilen 538-540, 572-574, 695-697.
_LAUF_UNKNOWN = [
    "##[group]Run actions/github-script@v9",
    "with:",
    "  script: const state = process.env.LIVE_STATE;",
    "  // gab. Sichtbar wird es ueber den roten Job.",
    _QUELLZEILE,
    "  return;",
    "##[endgroup]",
    "##[warning]Live-Suite nicht ausgewertet: 11 von 27 Test(s) haben ihre"
    " Quelle nicht erreicht — ueber den Vertrag mit der Quelle ist damit nichts"
    " festgestellt, weder im Guten noch im Schlechten. Am Issue wurde nichts"
    " geaendert.",
    '##[group]Run echo "Live-Suite: $LIVE_STATE"',
]

# Genau die Stichwoerter des Aufrufs, der danebengriff.
_STICHWOERTER = ("geoeffnet", "geschlossen", "aktualisiert", "nichts geaendert")

# Die Stuecke, die der Absatz nennen muss. Jedes davon wird mit einem blossen
# `in rumpf` geprueft, und das traegt nur, solange es dort GENAU EINMAL steht —
# sonst haelt die Zusicherung weiter, wenn eine Stelle wegfaellt. Gehalten wird
# das von `test_jedes_genannte_stueck_steht_genau_einmal_im_absatz`.
_GENANNT = ("50803204448", "50783257480", "null", "zwei Treffer")


def _naiv(zeilen: list[str]) -> list[str]:
    """Der Filter von damals: Stichwort, ganzes Log, keine Grenze."""
    return [z for z in zeilen if any(s in z for s in _STICHWOERTER)]


def _schritt(zeilen: list[str]) -> tuple[list[str], list[str]]:
    """Den `github-script`-Schritt in Quelltext und Ausgabe trennen.

    Gibt (Block, Ausgabe) zurueck. Der Block ist alles zwischen `##[group]` und
    dem zugehoerigen `##[endgroup]`, die Ausgabe alles danach bis zum naechsten
    Schritt. Findet der Erkenner den Anfang nicht, wirft er — sein Schweigen
    soll nicht wie ein leerer Block aussehen.
    """
    anfang = next(
        (i for i, z in enumerate(zeilen) if z.startswith("##[group]Run actions/github-script")),
        None,
    )
    assert anfang is not None, (
        "Kein `##[group]Run actions/github-script` im Auszug — dann misst der "
        "Test darunter nichts, sondern bloss einen leeren Block."
    )
    ende = next(i for i, z in enumerate(zeilen) if i > anfang and z.startswith("##[endgroup]"))
    block = zeilen[anfang + 1 : ende]
    rest = zeilen[ende + 1 :]
    grenze = next(
        (i for i, z in enumerate(rest) if z.startswith("##[group]") or z == "Post job cleanup."),
        len(rest),
    )
    return block, [z for z in rest[:grenze] if z.strip()]


def test_der_erkenner_findet_den_schritt() -> None:
    """Kontrolle vor der Messung, in beiden Auszuegen."""
    for name, zeilen in (("clear", _LAUF_CLEAR), ("unknown", _LAUF_UNKNOWN)):
        block, _ = _schritt(zeilen)
        assert _QUELLZEILE in block, f"Im Auszug «{name}» liegt die Quellzeile nicht im Block."


def test_der_naive_filter_trifft_in_beiden_laeufen() -> None:
    """Das Stichwort allein unterscheidet die beiden Formen nicht.

    Genau das ist der Fund: Der Filter sieht in beiden Laeufen dasselbe, obwohl
    der Zweig nur in einem gelaufen ist.
    """
    assert _naiv(_LAUF_CLEAR), (
        "Der Filter trifft den gruenen Auszug gar nicht — dann bildet dieser "
        "Test nicht nach, was der Absatz beschreibt."
    )
    assert _naiv(_LAUF_UNKNOWN), "Der Filter trifft den roten Auszug gar nicht."


def test_im_gruenen_lauf_stammt_kein_treffer_vom_schritt() -> None:
    """Zwei Belege in einem Schritt, der schwieg — die Messung des Absatzes."""
    block, ausgabe = _schritt(_LAUF_CLEAR)
    assert ausgabe == [], f"Der Schritt hat doch etwas gedruckt: {ausgabe}"

    treffer = _naiv(_LAUF_CLEAR)
    assert len(treffer) == 2, f"{len(treffer)} Treffer statt zwei: {treffer}"
    assert all(z in block for z in treffer), (
        "Nicht jeder Treffer liegt im Quelltext-Block — dann ist der Absatz "
        "falsch und gehoert berichtigt, nicht dieser Test."
    )


def test_im_roten_lauf_unterscheiden_zwei_marken_die_formen() -> None:
    """Quelltext und Ausgabe stehen nebeneinander, und beide tragen das Stichwort.

    Unterschieden sind sie am Praefix und am uneingesetzten `${reason}` — genau
    die zwei Merkmale, die der Absatz nennt.
    """
    block, ausgabe = _schritt(_LAUF_UNKNOWN)
    assert len(ausgabe) == 1, f"Erwartet war eine Ausgabezeile, gefunden: {ausgabe}"
    gedruckt = ausgabe[0]

    assert gedruckt.startswith("##[warning]"), gedruckt
    assert not _QUELLZEILE.startswith("##[warning]")

    assert "${reason}" in _QUELLZEILE
    assert "${reason}" not in gedruckt, (
        "In der Ausgabe steht die Vorlage statt der Begruendung — dann trennt "
        "dieses Merkmal die beiden Formen nicht."
    )
    assert "11 von 27 Test(s)" in gedruckt

    gemeinsam = "Am Issue wurde nichts geaendert"
    assert gemeinsam in gedruckt and gemeinsam in _QUELLZEILE, (
        "Das Stichwort steht nicht in beiden — dann koennte der naive Filter "
        "sie sehr wohl trennen, und der Fund entfiele."
    )


def test_der_zweig_konnte_im_gruenen_lauf_nicht_laufen() -> None:
    """Die Behauptung gegen den Workflow, nicht gegen die Erinnerung.

    Der getroffene Quelltext sitzt im Zweig fuer `unknown` und `quelle-aus`.
    Wird er je anders gegatet, faellt dieser Test — und der Absatz, der sagt,
    die Zeile koenne bei `clear` nicht gedruckt worden sein, gehoert dann
    berichtigt.
    """
    yml = _LIVE_YML.read_text(encoding="utf-8")
    kern = "core.warning(`Live-Suite nicht ausgewertet:"
    assert yml.count(kern) == 1, (
        f"{yml.count(kern)} Vorkommen des Aufrufs in live.yml — erwartet genau eines."
    )

    davor = yml[: yml.index(kern)]
    bedingung = re.findall(r"if \(state === '([a-z-]+)'(?: \|\| state === '([a-z-]+)')?\)", davor)
    assert bedingung, "Vor dem Aufruf steht keine lesbare Zustands-Bedingung."
    zustaende = {z for z in bedingung[-1] if z}
    assert zustaende == {"unknown", "quelle-aus"}, (
        f"Der Aufruf haengt an {sorted(zustaende)} statt an unknown/quelle-aus."
    )
    assert "clear" not in zustaende


def _absatz_rumpf() -> str:
    """Den Rumpf des Absatzes aus CLAUDE.md holen — mit Kontrolle, dass er da ist."""
    text = " ".join(_CLAUDE_MD.read_text(encoding="utf-8").split())
    absatz = re.search(
        r"\*\*Und am 21\.12\.2026 traf ein Filter den Quelltext statt der "
        r"Ausgabe\.\*\*(?P<rumpf>.*?)Der Fund hängt an "
        r"`tests/test_log_filter_doku\.py`\.",
        text,
    )
    assert absatz, "Der Absatz steht nicht mehr in der gelesenen Form."
    return absatz["rumpf"]


def test_der_absatz_nennt_beide_laeufe_und_beide_marken() -> None:
    """Die Zahlen und Merkmale des Absatzes gegen das, was hier gemessen ist."""
    rumpf = _absatz_rumpf()

    for stueck in _GENANNT:
        assert stueck in rumpf, f"Der Absatz nennt «{stueck}» nicht mehr."

    # «zwei Treffer» steht als Wort da und muss zu der gemessenen Zahl passen.
    assert len(_naiv(_LAUF_CLEAR)) == 2

    # Die beiden Marken nicht bloss irgendwo im Absatz suchen: Das Praefix
    # steht auch im zitierten Ausgabeblock, und ein `in rumpf` haelt dann noch,
    # wenn der Satz, der es als Unterscheidung benennt, verschwunden ist.
    # Genau daran ist die erste Fassung dieses Tests vorbeigelaufen.
    marken = re.search(
        r"Unterschieden sind sie an zwei Stellen: am Präfix `(?P<praefix>[^`]+)` "
        r"und daran, dass im Quelltext `(?P<vorlage>[^`]+)` uneingesetzt steht",
        rumpf,
    )
    assert marken, "Der Absatz benennt die zwei unterscheidenden Marken nicht mehr."

    # Und die genannten Marken muessen die beiden Formen wirklich trennen.
    _, ausgabe = _schritt(_LAUF_UNKNOWN)
    assert ausgabe[0].startswith(marken["praefix"]), (
        f"Der Absatz nennt «{marken['praefix']}» als Praefix der Ausgabe; "
        f"die gemessene Zeile beginnt anders."
    )
    assert marken["vorlage"] in _QUELLZEILE, (
        f"«{marken['vorlage']}» steht nicht im Quelltext — dann trennt dieses "
        "Merkmal die Formen nicht."
    )
    assert marken["vorlage"] not in ausgabe[0]


def test_jedes_genannte_stueck_steht_genau_einmal_im_absatz() -> None:
    """Eine Nadel, die zweimal im Heuhaufen liegt, ist nicht zu widerlegen.

    Genau daran ist die erste Fassung des Tests darueber vorbeigelaufen: Das
    Praefix `##[warning]` steht auch im zitierten Ausgabeblock, und deshalb
    hielt `"##[warning]" in rumpf` noch, nachdem der Satz entfernt war, der es
    als Unterscheidungsmerkmal benennt. Dieser Test haelt fuer die verbliebenen
    Stuecke, was dort gefehlt hat.
    """
    rumpf = _absatz_rumpf()
    for stueck in _GENANNT:
        anzahl = rumpf.count(stueck)
        assert anzahl == 1, (
            f"«{stueck}» steht {anzahl}x im Absatz. Bei 0 nennt der Absatz es "
            "nicht mehr; ab 2 ist die Zusicherung darueber nicht mehr zu "
            "widerlegen — dann gehoert sie an die Stelle gebunden, die gemeint "
            "ist, so wie es bei den Marken geschehen ist."
        )
