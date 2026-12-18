"""Die drei Codex-Tabellen aus CLAUDE.md, gegen sich selbst gerechnet.

Die Zahlen darin stammen aus der GitHub-API und sind nicht offline
nachstellbar — ein Test kann sie also nicht gegen die Quelle halten. Was er
kann, ist die Arithmetik: Jede Tabelle fuehrt Anfang, Ende und Abstand
nebeneinander, und drei der fuenf Spalten sind aus den anderen zwei
ausgerechnet.

WARUM DAS NOETIG IST
--------------------
Am 13.11. und am 22.11.2026 wurde je ein Merge-Zeitpunkt aus dem Zeitstempel
einer Benachrichtigung gelesen statt aus `merged_at`; beide Male lag die Zahl
um wenige Sekunden daneben, und beide Male fiel es erst beim zweiten Hinsehen
auf. Eine falsche Sekunde macht die Tabelle nicht unbrauchbar, aber sie macht
sie unpruefbar — und der Absatz darueber behauptet Spannen, die auf genau
diesen Sekunden stehen.

Gehalten werden ausserdem die Zahlwoerter im Fliesstext. Wer eine Zeile
anfuegt und «acht» stehen laesst, wo neun Zeilen stehen, hinterlaesst denselben
stillen Fehler wie eine falsche Sekunde.

WAS HIER NICHT GEPRUEFT WIRD
----------------------------
Ob die Zahlen stimmen. Dieser Test kann eine in sich konsistente, aber
durchgehend falsch abgeschriebene Tabelle nicht erkennen. Dagegen hilft nur
die Regel aus dem Abschnitt selbst: Zeiten aus `merged_at`, `created_at` und
`updated_at`, nicht aus einer Benachrichtigung.
"""

from __future__ import annotations

import ast
import json
import pathlib
import re

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_CLAUDE_MD = _ROOT / "CLAUDE.md"

_LAUFZEIT = ("PR", "Datum", "Start (UTC)", "Ende (UTC)", "Dauer")
_MERGE = ("PR", "Merge", "Kommentar erscheint", "Urteil steht", "Merge vor dem Urteil um")
_BEFUNDLOS = ("PR", "Datum", "Commit", "`get_reviews`", "Befundlos-Kommentar")

# Der eine Lauf, der die Spanne aufmacht. Steht hier als Wert, weil der Text
# ihn namentlich nennt; gemessen wird, dass er wirklich der Ausreisser ist.
_AUSREISSER = "#118"
_ENG_VON, _ENG_BIS = 47, 61

_ZAHLWORT = {
    2: "zwei",
    3: "drei",
    4: "vier",
    5: "fünf",
    6: "sechs",
    7: "sieben",
    8: "acht",
    9: "neun",
    10: "zehn",
    11: "elf",
    12: "zwölf",
    13: "dreizehn",
    14: "vierzehn",
    15: "fünfzehn",
    16: "sechzehn",
    19: "neunzehn",
    35: "fünfunddreissig",
}


def _tabelle(kopf: tuple[str, ...], praefix: str = "#") -> list[dict[str, str]]:
    """Die Zeilen der Tabelle mit genau diesem Kopf, als Liste von Abbildungen.

    Gesucht wird ueber die Spaltenkoepfe, nicht ueber Zeilennummern: Der
    Abschnitt darf sich verschieben. Mehrdeutigkeit ist ein Fehlschlag mit
    Hinweis, kein stilles Nehmen der ersten Tabelle.

    `praefix` ist das Zeichen, mit dem die erste Spalte jeder Datenzeile
    beginnt — bei den drei Codex-Tabellen die PR-Raute. Daran endet das
    Lesen, damit es nicht in die naechste Tabelle laeuft; die Gate-Tabelle
    vom 17.12.2026 fuehrt dort Testnamen und braucht deshalb den Backtick.
    """
    zeilen = [
        [z.strip() for z in roh.strip().strip("|").split("|")]
        for roh in _CLAUDE_MD.read_text(encoding="utf-8").splitlines()
        if roh.lstrip().startswith("|")
    ]
    treffer = [i for i, z in enumerate(zeilen) if tuple(z) == kopf]
    assert len(treffer) == 1, (
        f"Tabellenkopf {kopf} nicht eindeutig gefunden ({len(treffer)} Treffer) "
        "— Abschnitt in CLAUDE.md umgebaut?"
    )

    gelesen: list[dict[str, str]] = []
    for z in zeilen[treffer[0] + 1 :]:
        if len(z) != len(kopf) or set("".join(z)) <= set("-: "):
            if gelesen:
                break
            continue
        if not z[0].startswith(praefix):
            break
        gelesen.append(dict(zip(kopf, z)))
    assert gelesen, f"Tabelle {kopf} hat keine Datenzeilen."
    return gelesen


def _datum(roh: str) -> tuple[int, int, int]:
    """«15.12.2026» als vergleichbares Tripel."""
    tag, monat, jahr = (int(x) for x in roh.split("."))
    return (jahr, monat, tag)


def _bis(kopf: tuple[str, ...], tag: str) -> list[dict[str, str]]:
    """Die Zeilen, die am Stichtag `tag` schon dastanden.

    Ein datierter Satz gehoert gegen die Tabelle seines Tages gerechnet und
    nicht gegen die heutige. Rechnet ein Gate gegen die Gegenwart, verlangt
    es beim naechsten Lauf, das Zitat umzuschreiben — genau der Mechanismus,
    vor dem der Absatz zu den zwei Arten von Zahl warnt. Am 17.12.2026 ist er
    mit der sechzehnten Zeile dreimal zugleich eingetreten.
    """
    grenze = _datum(tag)
    zeilen = [z for z in _tabelle(kopf) if _datum(z["Datum"]) <= grenze]
    assert zeilen, f"Keine Zeile vom {tag} oder davor — Stichtag falsch?"
    return zeilen


def _sek(uhrzeit: str) -> int:
    stunde, minute, sekunde = (int(teil) for teil in uhrzeit.split(":"))
    return stunde * 3600 + minute * 60 + sekunde


def _dauer_sek(text: str) -> int:
    """«3 min 11 s», «47 s» und «1 min 01 s» in Sekunden.

    Ein unbekanntes Format ist ein Fehlschlag: Ein Erkenner, der daraus still
    eine 0 macht, liesse jede Abweichung als Null-Differenz durchgehen.
    """
    treffer = re.fullmatch(r"(?:(\d+) min )?(\d+) s", text.strip())
    assert treffer, f"Dauerangabe «{text}» nicht lesbar."
    minuten, sekunden = treffer.group(1), treffer.group(2)
    return (int(minuten) if minuten else 0) * 60 + int(sekunden)


def _dauer_text(sekunden: int) -> str:
    """Sekunden zurueck in die Schreibweise der Tabelle.

    Gebraucht, um die im Fliesstext genannten Ausreisser samt Dauer gegen die
    Tabelle zu halten. Unter einer Minute schreibt die Tabelle nur Sekunden.
    """
    if sekunden < 60:
        return f"{sekunden} s"
    return f"{sekunden // 60} min {sekunden % 60:02d} s"


def test_der_erkenner_liest_beide_dauerformen() -> None:
    """Gegenprobe zum Erkenner, bevor er etwas behauptet."""
    assert _dauer_sek("47 s") == 47
    assert _dauer_sek("1 min 01 s") == 61
    assert _dauer_sek("3 min 11 s") == 191
    for kaputt in ("47", "1 min", "eine Minute", ""):
        try:
            _dauer_sek(kaputt)
        except AssertionError:
            continue
        raise AssertionError(f"«{kaputt}» haette nicht gelesen werden duerfen.")

    # Und zurueck, in beiden Formen. Ohne diese Kontrolle koennte der
    # Rueckwandler unten jede Dauer als nicht-genannt melden.
    for text in ("47 s", "1 min 01 s", "1 min 20 s", "3 min 11 s"):
        assert _dauer_text(_dauer_sek(text)) == text, (
            f"Hin und zurueck ergibt nicht «{text}», sondern «{_dauer_text(_dauer_sek(text))}»."
        )


def test_die_laufzeiten_rechnen_sich_aus_start_und_ende() -> None:
    """Spalte «Dauer» gegen «Ende» minus «Start», Zeile fuer Zeile."""
    abweichungen = []
    for zeile in _tabelle(_LAUFZEIT):
        gerechnet = _sek(zeile["Ende (UTC)"]) - _sek(zeile["Start (UTC)"])
        if gerechnet != _dauer_sek(zeile["Dauer"]):
            abweichungen.append(
                f"{zeile['PR']}: {zeile['Start (UTC)']} bis {zeile['Ende (UTC)']} "
                f"sind {gerechnet} s, die Tabelle sagt «{zeile['Dauer']}»"
            )
    assert not abweichungen, "Laufzeit-Tabelle rechnet nicht auf:\n  " + "\n  ".join(abweichungen)


def test_der_abstand_zum_merge_rechnet_sich_auf() -> None:
    """Spalte «Merge vor dem Urteil um» gegen «Urteil steht» minus «Merge».

    Mitgeprueft ist damit die Behauptung des Absatzes: In jeder Zeile liegt
    der Merge *vor* dem Urteil. Ein negativer Abstand waere kein Rechenfehler,
    sondern das Ende des Befunds.
    """
    abweichungen = []
    for zeile in _tabelle(_MERGE):
        gerechnet = _sek(zeile["Urteil steht"]) - _sek(zeile["Merge"])
        if gerechnet <= 0:
            abweichungen.append(f"{zeile['PR']}: Urteil liegt nicht nach dem Merge")
        elif gerechnet != _dauer_sek(zeile["Merge vor dem Urteil um"]):
            abweichungen.append(
                f"{zeile['PR']}: {zeile['Merge']} bis {zeile['Urteil steht']} sind "
                f"{gerechnet} s, die Tabelle sagt «{zeile['Merge vor dem Urteil um']}»"
            )
    assert not abweichungen, "Merge-Tabelle rechnet nicht auf:\n  " + "\n  ".join(abweichungen)


def test_die_beiden_tabellen_nennen_dieselben_zeiten() -> None:
    """Wo beide Tabellen denselben PR fuehren, muss der Lauf derselbe sein.

    Die Laufzeit-Tabelle nennt Start und Ende des Statuskommentars, die
    Merge-Tabelle dieselben zwei Zeitpunkte unter anderen Namen. Driften sie
    auseinander, stammt eine der beiden aus einer anderen Abfrage.
    """
    laufzeit = {z["PR"]: (z["Start (UTC)"], z["Ende (UTC)"]) for z in _tabelle(_LAUFZEIT)}
    gemeinsam = 0
    abweichungen = []
    for zeile in _tabelle(_MERGE):
        if zeile["PR"] not in laufzeit:
            continue
        gemeinsam += 1
        erwartet = (zeile["Kommentar erscheint"], zeile["Urteil steht"])
        if laufzeit[zeile["PR"]] != erwartet:
            abweichungen.append(
                f"{zeile['PR']}: Laufzeit-Tabelle {laufzeit[zeile['PR']]}, Merge-Tabelle {erwartet}"
            )
    assert not abweichungen, "Die Tabellen gehen auseinander:\n  " + "\n  ".join(abweichungen)
    assert gemeinsam >= 2, (
        f"Nur {gemeinsam} PR in beiden Tabellen — dann vergleicht dieser Test praktisch nichts."
    )


def test_der_fliesstext_nennt_so_viele_laeufe_wie_die_tabellen_fuehren() -> None:
    """Die Zahlwoerter im Text gegen die Zeilenzahl.

    Das ist der Fehler, der beim Anfuegen einer Zeile am naechsten liegt: Die
    Tabelle waechst, der Satz darueber bleibt stehen, und der Abschnitt
    behauptet eine Stichprobe, die er nicht mehr hat.
    """
    text = _CLAUDE_MD.read_text(encoding="utf-8")
    befundlos = len(_tabelle(_BEFUNDLOS))
    nach_dem_merge = len(_tabelle(_MERGE))

    fehlend = [
        satz
        for satz in (
            f"Auf den {_ZAHLWORT[befundlos]} befundlosen Läufen dieses Repos",
            f"Was die {_ZAHLWORT[befundlos]} Messungen **nicht** hergeben",
            f"{_ZAHLWORT[befundlos].capitalize()} Läufe aus einem Repo sind kein Produktentscheid",
            f"Und {_ZAHLWORT[nach_dem_merge]}mal urteilte Codex erst nach dem Merge",
        )
        if satz not in text
    ]
    assert not fehlend, (
        f"Die Tabellen fuehren {befundlos} befundlose Laeufe und {nach_dem_merge} "
        "Faelle nach dem Merge, der Fliesstext sagt etwas anderes. Nicht "
        "gefunden:\n  " + "\n  ".join(fehlend)
    )


def test_die_haeufung_und_der_ausreisser_stimmen() -> None:
    """Die Behauptungen zur Spanne, aus der Tabelle gerechnet.

    Der Absatz sagt: ein Faktor zwischen dem laengsten und dem kuerzesten Lauf,
    eine Gruppe eng beieinander, und einzeln genannt, was darueber und darunter
    liegt. Jedes davon haengt an einzelnen Zeilen — faellt eine weg oder kommt
    eine hinzu, ist der Satz zu schreiben, nicht der Test zu lockern.

    Gelesen wird gegen den auf einfache Leerzeichen normalisierten Text. Am
    14.12.2026 ist in diesem Repo eine Doku-Zusicherung schon einmal an einem
    Zeilenumbruch gescheitert statt an der Sache; der Umbruch gehoert nicht zu
    dem, was hier geprueft werden soll.
    """
    dauern = {z["PR"]: _dauer_sek(z["Dauer"]) for z in _tabelle(_LAUFZEIT)}
    text = " ".join(_CLAUDE_MD.read_text(encoding="utf-8").split())

    laengster = max(dauern, key=lambda pr: dauern[pr])
    assert laengster == _AUSREISSER, (
        f"Laengster Lauf ist {laengster}, der Text nennt {_AUSREISSER}."
    )

    # Der Faktor wird gegen das Zahlwort im Text geprueft und nicht gegen eine
    # Konstante hier. Eine Konstante liesse genau den Fall durch, um den es
    # geht: Tabelle gewachsen, Satz darueber stehen geblieben.
    #
    # Gerechnet wird NUR der lebende Satz. Die «statt»-Zahlen in den datierten
    # Absaetzen («Faktor fuenf statt vier» bei #110) sind Zitate des damaligen
    # Standes; sie hier mitzuverlangen hiesse, bei jeder neuen Zeile eine
    # Behauptung ueber einen vergangenen Tag umzuschreiben. Am 15.12.2026 war
    # genau das die Folge: Die fuenfzehnte Zeile haette «Faktor sechs statt
    # vier» erzwungen, was ueber den 14.12. nie zutraf.
    verhaeltnis = dauern[laengster] / min(dauern.values())
    satz = f"Faktor {_ZAHLWORT[int(verhaeltnis)]} zwischen dem längsten und dem kürzesten"
    assert satz in text, (
        f"Verhaeltnis zwischen laengstem und kuerzestem Lauf ist "
        f"{verhaeltnis:.2f}. In CLAUDE.md nicht gefunden: «{satz}»"
    )

    # Die Gruppe wird aus dem Band gerechnet, nicht aus «alle ausser dem
    # Ausreisser»: Seit #101 (1 min 20 s) liegt mehr als ein Lauf darueber, und
    # eine Zusicherung, die genau einen annimmt, waere beim naechsten Nachtrag
    # wieder die Behauptung, die sie pruefen soll.
    eng = {pr: s for pr, s in dauern.items() if _ENG_VON <= s <= _ENG_BIS}
    ausserhalb = sorted(
        ((pr, s) for pr, s in dauern.items() if not _ENG_VON <= s <= _ENG_BIS),
        key=lambda paar: paar[1],
    )
    assert eng, f"Kein Lauf liegt zwischen {_ENG_VON} s und {_ENG_BIS} s."

    satz = (
        f"{_ZAHLWORT[len(eng)].capitalize()} der {_ZAHLWORT[len(dauern)]} "
        "Läufe liegen dabei zwischen"
    )
    assert satz in text, (
        f"Der Text nennt nicht {_ZAHLWORT[len(eng)]} eng liegende Laeufe von "
        f"{_ZAHLWORT[len(dauern)]}. Erwartet war: «{satz} …»"
    )

    fehlend = [
        f"{pr} mit {_dauer_text(s)}"
        for pr, s in ausserhalb
        if f"{pr} mit {_dauer_text(s)}" not in text
    ]
    assert not fehlend, (
        "Der Text nennt die Laeufe ausserhalb des Bandes nicht so, wie die "
        f"Tabelle sie fuehrt. Nicht gefunden: {fehlend}"
    )

    # Die Kante des Bandes — und dass sie kein Boden war. Zwei Laeufe liegen
    # genau auf ihr; das allein war die Versuchung. Der Absatz steht und faellt
    # damit, dass ein dritter Lauf darunter liegt.
    auf_kante = sorted(
        (pr for pr, s in dauern.items() if s == _ENG_VON),
        key=lambda pr: int(pr.lstrip("#")),
    )
    assert len(auf_kante) == 2, (
        f"Die Kante bei {_ENG_VON} s treffen jetzt {len(auf_kante)} Laeufe "
        f"({auf_kante}) — dann ist der Satz dazu in CLAUDE.md umzuschreiben, "
        "nicht diese Zusicherung zu lockern."
    )
    kante = f"— {auf_kante[0]} und {auf_kante[1]} liegen beide bei {_dauer_text(_ENG_VON)} —"
    assert kante in text, f"In CLAUDE.md nicht gefunden: «{kante}»"

    # Die Unterbietung wird gegen den NAMENTLICH genannten Lauf gerechnet und
    # nicht gegen das jeweilige Minimum der Tabelle. Der Satz sagt, wer die
    # Kante zuerst unterbot; das bleibt wahr, auch wenn spaeter ein kuerzerer
    # Lauf dazukommt. Gegen das Minimum gerechnet verlangte der Test, einen
    # wahren Satz umzuschreiben — am 15.12.2026 mit #114 eingetreten.
    boden = re.search(
        r"machte sie nicht zum Boden: (?P<pr>#\d+) unterbot sie um (?P<wort>\w+) Sekunden",
        text,
    )
    assert boden, "Der Satz zur unterbotenen Kante steht nicht mehr in der gelesenen Form."
    assert dauern[boden["pr"]] < _ENG_VON, (
        f"{boden['pr']} liegt mit {dauern[boden['pr']]} s nicht unter der "
        f"Kante ({_ENG_VON} s) — dann behauptet der Absatz eine Unterbietung, "
        "die die Tabelle nicht hergibt."
    )
    assert _ZAHLWORT[_ENG_VON - dauern[boden["pr"]]] == boden["wort"], (
        f"{boden['pr']} unterbietet die Kante um "
        f"{_ENG_VON - dauern[boden['pr']]} s, der Satz sagt «{boden['wort']}»."
    )


# ----------------------------------------------------------------------------
# Der Fund vom 22.11.2026: ein Lauf, der nicht stattfand
#
# Die drei Kommentartexte unten sind wortgetreu aus der GitHub-API geholt, mit
# Datum und Herkunft. Nachgebildet ist keiner — eine erfundene Fassung koennte
# genau die Annahme bestaetigen, gegen die der Erkenner gebaut ist.
#
# Sie liegen bewusst NICHT unter `tests/fixtures/`: `fixture_data.recorded_names`
# zaehlt alles direkt in diesem Verzeichnis, Unterordner eingeschlossen, und
# `test_jede_fixture_steht_in_der_provenance` verlangt fuer jeden Namen einen
# Block in der von `scripts/record_fixtures.py` geschriebenen PROVENANCE.md.
# Ein Ordner dort machte also zwei fremde Tests rot, und der Recorder kann
# GitHub-Kommentare nicht nachziehen.
# ----------------------------------------------------------------------------

# PR #99, abgefragt am 22.11.2026 um 18:34:42 UTC (Lauf gestartet, kein Urteil).
_KOMMENTAR_LAEUFT = """<!-- codex-pull-request-review-summary -->
<!-- codex-review-state:v1 {"code_review":{"commit_sha":"d87669ed9231aa83dade\
2240b4b57db816a0f46d","has_any_findings":null,"has_unresolved_findings":null,\
"status":"running"},"security_review":{"commit_sha":null,"has_any_findings":\
null,"has_unresolved_findings":null,"status":null}} -->

<details>
<summary><strong>Codex Review Summary</strong>: \U0001f504 Running</summary>

| Review | Status | Commit | Review trigger |
| --- | --- | --- | --- |
| \U0001f4dd **Code Review** | \U0001f504 **Running** since 2026-11-22T18:34:40.847626Z \
| `d87669e` | Draft marked ready |

</details>"""

# Derselbe Kommentar, abgefragt um 18:35:41 UTC — in place aktualisiert.
_KOMMENTAR_BEFUNDLOS = """<!-- codex-pull-request-review-summary -->
<!-- codex-review-state:v1 {"code_review":{"commit_sha":"d87669ed9231aa83dade\
2240b4b57db816a0f46d","has_any_findings":false,"has_unresolved_findings":false,\
"status":"completed"},"security_review":{"commit_sha":null,"has_any_findings":\
null,"has_unresolved_findings":null,"status":null}} -->

<details>
<summary><strong>Codex Review Summary</strong>: ✅ Completed</summary>

| Review | Status | Commit | Review trigger |
| --- | --- | --- | --- |
| \U0001f4dd **Code Review** | ✅ **Completed** 2026-11-22T18:35:13.668776Z \
| `d87669e` | Draft marked ready |

</details>"""

# PR #100, 22.11.2026 um 18:42:35 UTC — acht Sekunden nach dem Eroeffnen des
# Entwurfs. Der ganze Kommentar, nicht ein Ausschnitt.
_KOMMENTAR_KEIN_LAUF = (
    "To use Codex here, [create an environment for this repo]"
    "(https://chatgpt.com/codex/cloud/settings/environments)."
)

# PR #100, abgefragt am 22.11.2026 um 19:03 UTC. Derselbe Head wie der
# Nicht-Lauf darueber — siebzehn Minuten spaeter, Ausloeser «Draft marked
# ready». Diese Aufzeichnung ist der Grund, warum die zweite Lesart im Absatz
# von CLAUDE.md gestrichen ist: An der Codex-Einrichtung war nichts kaputt.
_KOMMENTAR_NACHGEHOLT = """<!-- codex-pull-request-review-summary -->
<!-- codex-review-state:v1 {"code_review":{"commit_sha":"f279973d4e657e2aeef1\
d018e4aee840079436d5","has_any_findings":false,"has_unresolved_findings":false,\
"status":"completed"},"security_review":{"commit_sha":null,"has_any_findings":\
null,"has_unresolved_findings":null,"status":null}} -->

<details>
<summary><strong>Codex Review Summary</strong>: \u2705 Completed</summary>

| Review | Status | Commit | Review trigger |
| --- | --- | --- | --- |
| \U0001f4dd **Code Review** | \u2705 **Completed** 2026-11-22T19:00:37.765915Z \
| `f279973` | Draft marked ready |

</details>"""

_MARKER_TABELLE = "<!-- codex-pull-request-review-summary -->"
_MARKER_ZUSTAND = "<!-- codex-review-state:v1"


def _codex_zustand(kommentare: list[str], reviews: list[object]) -> str:
    """Die Regel aus CLAUDE.md als Kode: «kein Lauf», «laeuft», «befundlos», «Befund».

    Erste Pruefung ist, ob ueberhaupt ein Statuskommentar da ist. Fehlt er, ist
    das die Auskunft — und nicht, wie das leere `get_reviews` daneben
    nahelegt, ein sauberer Lauf.

    Der Rueckfall ohne `codex-review-state:v1` liest die Statustabelle, weil der
    Marker nicht rueckwirkend gesetzt wird.
    """
    statusk = [k for k in kommentare if _MARKER_TABELLE in k]
    if not statusk:
        return "kein Lauf"
    assert len(statusk) == 1, f"Mehr als ein Statuskommentar ({len(statusk)})."
    k = statusk[0]

    if _MARKER_ZUSTAND in k:
        roh = k.split(_MARKER_ZUSTAND, 1)[1].split("-->", 1)[0].strip()
        zustand = json.loads(roh)["code_review"]
        if zustand["status"] != "completed":
            return "laeuft"
        return "Befund" if (zustand["has_any_findings"] or reviews) else "befundlos"

    if "**Completed**" not in k:
        return "laeuft"
    return "Befund" if reviews else "befundlos"


def _nur_reviews(reviews: list[object]) -> str:
    """Die falsche Regel, als Kode: «sauber, weil `get_reviews` leer ist».

    Steht hier, damit die Zusicherung darunter den Unterschied messen kann
    statt ihn zu behaupten.
    """
    return "Befund" if reviews else "befundlos"


def test_der_erkenner_liest_die_aufgezeichneten_kommentare() -> None:
    """Drei echte Kommentare, drei verschiedene Zustaende — bei leerem `get_reviews`.

    Das ist der Kern des Funds in einer Zusicherung: Dasselbe leere
    `get_reviews` begleitet einen laufenden, einen befundlosen und einen gar
    nicht stattgefundenen Lauf.
    """
    assert _codex_zustand([_KOMMENTAR_LAEUFT], []) == "laeuft"
    assert _codex_zustand([_KOMMENTAR_BEFUNDLOS], []) == "befundlos"
    assert _codex_zustand([_KOMMENTAR_KEIN_LAUF], []) == "kein Lauf"


def test_kein_statuskommentar_ist_nicht_befundlos() -> None:
    """Der Fund von PR #100, und was die falsche Regel daraus gemacht haette.

    Gemessen wird nicht nur, dass der Erkenner «kein Lauf» sagt, sondern dass
    die naheliegende Regel auf derselben Eingabe «befundlos» sagt. Ohne diesen
    Vergleich waere der Satz in CLAUDE.md eine Behauptung ueber einen Fehler,
    den niemand nachgerechnet hat.
    """
    richtig = _codex_zustand([_KOMMENTAR_KEIN_LAUF], [])
    falsch = _nur_reviews([])
    assert richtig == "kein Lauf"
    assert falsch == "befundlos"
    assert richtig != falsch, (
        "Die beiden Regeln kommen auf derselben Eingabe zum selben Ergebnis — "
        "dann belegt diese Zusicherung die Kosten der falschen Regel nicht."
    )

    # Positivkontrolle: Auf einem echten befundlosen Lauf sind beide einig.
    # Ohne sie liesse sich der Erkenner auch so lesen, als sage er immer
    # «kein Lauf».
    assert _codex_zustand([_KOMMENTAR_BEFUNDLOS], []) == _nur_reviews([]) == "befundlos"


def test_ein_befund_schlaegt_den_marker() -> None:
    """Nicht-leeres `get_reviews` bleibt ein Befund, auch bei «completed».

    CLAUDE.md nennt den Fall von PR #73: «Completed» stand zur selben Minute
    wie ein P2-Befund im Review-Objekt. Ein Erkenner, der nur den Marker liest,
    wuerde ihn durchwinken.
    """
    assert _codex_zustand([_KOMMENTAR_BEFUNDLOS], [object()]) == "Befund"


def test_die_anweisung_nennt_das_fehlen_als_auskunft() -> None:
    """Der Satz muss in CLAUDE.md stehen — sonst gatet dieser Test nichts.

    Hier stand zuerst eine zweite Zusicherung, der Tabellen-Marker duerfe nicht
    wortgetreu im Dokument vorkommen. Sie fiel sofort, und zu Recht: CLAUDE.md
    zitiert den Marker als Inline-Kode, weil der Abschnitt ihn erklaert. Die
    Sorge dahinter war gegenstandslos — `_codex_zustand` bekommt nur
    Kommentartexte, nie das Dokument. Die Gegenprobe zum Erkenner leistet der
    Vergleich mit `_nur_reviews` darueber.
    """
    text = _CLAUDE_MD.read_text(encoding="utf-8")
    assert "Kein Statuskommentar\nheisst nicht befundlos, sondern ungeprüft." in text, (
        "CLAUDE.md nennt nicht mehr, dass ein fehlender Statuskommentar die "
        "Auskunft ist. Ohne diesen Satz bleibt nur das Paar von oben, und das "
        "sieht auf PR #100 wie ein sauberer Lauf aus."
    )


def test_der_nicht_lauf_stoert_den_spaeteren_lauf_nicht() -> None:
    """Beide Kommentare von PR #100 zusammen, wie sie dort wirklich stehen.

    Der Zustand ist eine Eigenschaft des Statuskommentars, nicht des PR: Auf
    demselben Head stand erst die Absage und siebzehn Minuten spaeter ein
    regulaerer, befundloser Lauf. Ein Erkenner, der den ersten Kommentar
    nimmt oder sich an ihm verschluckt, laese den PR fuer immer als ungeprueft.

    Das ist zugleich die Aufzeichnung, die die zweite Lesart im Absatz
    widerlegt hat — gaebe es sie nicht, stuende dort noch eine Vermutung ueber
    die Codex-Einrichtung.
    """
    beide = [_KOMMENTAR_KEIN_LAUF, _KOMMENTAR_NACHGEHOLT]
    assert _codex_zustand(beide, []) == "befundlos"

    # Und in der anderen Reihenfolge ebenso: Die Liste der Kommentare ist
    # nach Alter sortiert, aber darauf soll sich der Erkenner nicht stuetzen.
    assert _codex_zustand(list(reversed(beide)), []) == "befundlos"

    # Positivkontrolle: Ohne den nachgeholten Lauf bleibt es «kein Lauf».
    assert _codex_zustand([_KOMMENTAR_KEIN_LAUF], []) == "kein Lauf"


# ----------------------------------------------------------------------------
# Der Abschluss der Reihe (24.11.2026)
#
# Ab #103 nimmt der Abschnitt nur noch Abweichungen auf. Die Regel selbst ist
# ein Urteil und nicht pruefbar; pruefbar ist die eine Behauptung, auf der sie
# zuerst angewendet wurde: dass #103 keine Abweichung war. Genau die wird hier
# gegen die Tabellen gerechnet, die der Abschnitt fuehrt.
# ----------------------------------------------------------------------------

_ABSCHLUSS = re.compile(
    r"\*\*#(?P<pr>\d+) nicht eingetragen\*\*, obwohl gemessen: "
    r"Merge (?P<merge>\d\d:\d\d:\d\d), "
    r"Kommentar (?P<kommentar>\d\d:\d\d:\d\d), "
    r"Urteil (?P<urteil>\d\d:\d\d:\d\d), "
    r"Laufzeit (?P<dauer>[^,]+), "
    r"befundlos\."
)


def _abschlussfall() -> dict[str, str]:
    """Den nicht eingetragenen Lauf aus dem Fliesstext lesen.

    Der Text wird vor dem Suchen auf einfache Leerzeichen normalisiert, weil
    der Satz ueber mehrere Zeilen umgebrochen ist. Findet der Erkenner nichts,
    ist das ein Fehlschlag und kein leeres Ergebnis — sonst liefe die
    Zusicherung darunter leer durch.
    """
    roh = " ".join(_CLAUDE_MD.read_text(encoding="utf-8").split())
    treffer = _ABSCHLUSS.search(roh)
    assert treffer, (
        "Der Satz zum nicht eingetragenen Lauf steht nicht mehr in der Form, "
        "die dieser Test liest. Erwartet wird: «**#N nicht eingetragen**, "
        "obwohl gemessen: Merge hh:mm:ss, Kommentar hh:mm:ss, Urteil "
        "hh:mm:ss, Laufzeit … , befundlos.»"
    )
    return treffer.groupdict()


def _spanne_merge_bis_kommentar() -> tuple[int, int]:
    """Kleinster und groesster Abstand Merge -> Erscheinen, aus der Tabelle.

    Negative Abstaende bleiben draussen: Auf #73 war der Kommentar schon da,
    als gemergt wurde, und dieser Fall ist im Text eigens als andere Form
    beschrieben.
    """
    abstaende = [
        _sek(z["Kommentar erscheint"]) - _sek(z["Merge"])
        for z in _tabelle(_MERGE)
        if _sek(z["Kommentar erscheint"]) > _sek(z["Merge"])
    ]
    assert abstaende, "Kein positiver Abstand in der Merge-Tabelle."
    return min(abstaende), max(abstaende)


def test_der_erkenner_findet_den_abschlussfall() -> None:
    """Kontrolle vor der Messung — und die Zahlen muessen aufgehen.

    Die Laufzeit im Satz ist aus Kommentar und Urteil ausgerechnet, genau wie
    die Spalten der Tabellen. Stimmt sie nicht, ist der Satz falsch, bevor er
    ueberhaupt eingeordnet wird.
    """
    fall = _abschlussfall()
    gerechnet = _sek(fall["urteil"]) - _sek(fall["kommentar"])
    assert gerechnet == _dauer_sek(fall["dauer"]), (
        f"#{fall['pr']}: {fall['kommentar']} bis {fall['urteil']} sind "
        f"{gerechnet} s, der Satz sagt «{fall['dauer']}»"
    )
    assert _sek(fall["urteil"]) > _sek(fall["merge"]), (
        f"#{fall['pr']}: Das Urteil liegt nicht nach dem Merge — dann ist der "
        "Lauf sehr wohl eine Abweichung und gehoert in die Tabellen."
    )


def test_der_abschlussfall_ist_wirklich_keine_abweichung() -> None:
    """Die eigentliche Zusicherung: «Alles im Band, alles in der Spanne».

    Gemessen gegen die Tabellen, nicht gegen eine Wiederholung des Satzes.
    Faellt dieser Test, dann war der Lauf eine Abweichung und haette nach der
    eigenen Regel des Abschnitts eingetragen werden muessen — der Satz ist
    dann zu streichen, nicht die Zusicherung zu lockern.
    """
    fall = _abschlussfall()
    dauer = _dauer_sek(fall["dauer"])
    assert _ENG_VON <= dauer <= _ENG_BIS, (
        f"#{fall['pr']} liegt mit {dauer} s ausserhalb des Bandes "
        f"({_ENG_VON}–{_ENG_BIS} s) — das ist eine Abweichung."
    )

    dauern = [_dauer_sek(z["Dauer"]) for z in _tabelle(_LAUFZEIT)]
    assert dauer > min(dauern), (
        f"#{fall['pr']} liegt mit {dauer} s auf oder unter der unteren Kante "
        f"({min(dauern)} s) — dann verschiebt der Lauf eine Grenze und der "
        "Satz zur Kante stimmt nicht mehr."
    )

    abstand = _sek(fall["kommentar"]) - _sek(fall["merge"])
    von, bis = _spanne_merge_bis_kommentar()
    assert von <= abstand <= bis, (
        f"#{fall['pr']}: Der Abstand Merge bis Kommentar ({abstand} s) liegt "
        f"ausserhalb der Spanne der Tabelle ({von}–{bis} s) — eine Abweichung."
    )


# ----------------------------------------------------------------------------
# Die erste Abweichung nach dem Abschluss (14.12.2026)
#
# #103 war die Probe darauf, dass ein unauffaelliger Lauf draussen bleibt.
# #110 ist die Gegenrichtung: ein Lauf, der eine Grenze verschiebt, steht in
# der Laufzeit-Tabelle — und NICHT in der Merge-Tabelle, weil er dort nur
# bestaetigt. Beide Haelften dieser Entscheidung sind hier gegen die Tabellen
# gerechnet. Ohne sie waere der Absatz eine Einordnung, die sich auf sich
# selbst beruft.
# ----------------------------------------------------------------------------

_ABWEICHUNG = re.compile(
    r"\*\*Und die erste Abweichung steht: (?P<pr>#\d+)\.\*\* "
    r"Am [\d.]+ lief Codex in (?P<sek>\d+) Sekunden durch — "
    r"Kommentar (?P<kommentar>\d\d:\d\d:\d\d), "
    r"Urteil (?P<urteil>\d\d:\d\d:\d\d), befundlos — und unterbot damit die "
    r"untere Kante, die (?P<kante_a>#\d+) und (?P<kante_b>#\d+) zweimal "
    r"getroffen hatten, um (?P<unterboten>\S+) Sekunden\."
)

_ABWEICHUNG_MERGE = re.compile(
    r"(?P<abstand>\S+) Sekunden zwischen Merge \((?P<merge>\d\d:\d\d:\d\d)\) "
    r"und Kommentar liegen innerhalb der Spanne"
)


def _abweichung() -> dict[str, str]:
    """Den eingetragenen Abweichungs-Lauf aus dem Fliesstext lesen.

    Findet der Erkenner nichts, ist das ein Fehlschlag und kein leeres
    Ergebnis — sonst liefen die Zusicherungen darunter leer durch.
    """
    roh = " ".join(_CLAUDE_MD.read_text(encoding="utf-8").split())
    treffer = _ABWEICHUNG.search(roh)
    assert treffer, (
        "Der Satz zur ersten Abweichung steht nicht mehr in der Form, die "
        "dieser Test liest. Erwartet wird: «**Und die erste Abweichung steht: "
        "#N.** Am T lief Codex in S Sekunden durch — Kommentar hh:mm:ss, "
        "Urteil hh:mm:ss, befundlos — und unterbot damit die untere Kante, "
        "die #A und #B zweimal getroffen hatten, um W Sekunden.»"
    )
    return treffer.groupdict()


def test_der_erkenner_findet_die_abweichung() -> None:
    """Kontrolle vor der Messung — und der Satz gegen seine Tabellenzeile.

    Der Absatz nennt dieselben zwei Zeitpunkte wie die Tabelle. Gehen sie
    auseinander, stammt einer aus einer anderen Abfrage, und die Einordnung
    darunter rechnet mit der falschen Zahl.
    """
    fall = _abweichung()
    sek = int(fall["sek"])
    gerechnet = _sek(fall["urteil"]) - _sek(fall["kommentar"])
    assert gerechnet == sek, (
        f"{fall['pr']}: {fall['kommentar']} bis {fall['urteil']} sind "
        f"{gerechnet} s, der Satz sagt {sek} s"
    )

    zeile = [z for z in _tabelle(_LAUFZEIT) if z["PR"] == fall["pr"]]
    assert len(zeile) == 1, (
        f"{fall['pr']} steht {len(zeile)}x in der Laufzeit-Tabelle. Eine "
        "eingetragene Abweichung gehoert genau einmal hinein."
    )
    assert (zeile[0]["Start (UTC)"], zeile[0]["Ende (UTC)"]) == (
        fall["kommentar"],
        fall["urteil"],
    ), f"{fall['pr']}: Absatz und Tabellenzeile nennen verschiedene Zeiten."
    assert _dauer_sek(zeile[0]["Dauer"]) == sek, (
        f"{fall['pr']}: Tabelle sagt «{zeile[0]['Dauer']}», der Absatz {sek} s."
    )


def test_die_abweichung_verschiebt_wirklich_eine_grenze() -> None:
    """Die Zusicherung zur einen Haelfte: Der Lauf gehoerte eingetragen.

    Faellt dieser Test, war er keine Abweichung und haette nach der Regel des
    Abschnitts draussen bleiben muessen — wie #103.
    """
    fall = _abweichung()
    sek = int(fall["sek"])
    dauern = {z["PR"]: _dauer_sek(z["Dauer"]) for z in _tabelle(_LAUFZEIT)}

    assert sek < _ENG_VON, (
        f"{fall['pr']} liegt mit {sek} s nicht unter der Kante ({_ENG_VON} s) "
        "— dann verschiebt der Lauf keine Grenze."
    )
    # Frueher stand hier, der Lauf sei der kuerzeste der Tabelle. Das war am
    # 14.12.2026 wahr und ist seit #114 falsch, ohne dass der Absatz unwahr
    # geworden waere: Er sagt, #110 habe die Kante ZUERST unterboten. Geprueft
    # wird deshalb die Zeile, nicht der Rang.
    assert dauern[fall["pr"]] == sek, (
        f"{fall['pr']}: Der Absatz nennt {sek} s, die Tabelle fuehrt {dauern[fall['pr']]} s."
    )
    assert _ZAHLWORT[_ENG_VON - sek] == fall["unterboten"], (
        f"Unterboten um {_ENG_VON - sek} s, der Satz sagt «{fall['unterboten']}»."
    )

    auf_kante = sorted(
        (pr for pr, s in dauern.items() if s == _ENG_VON),
        key=lambda pr: int(pr.lstrip("#")),
    )
    assert [fall["kante_a"], fall["kante_b"]] == auf_kante, (
        f"Der Satz nennt {[fall['kante_a'], fall['kante_b']]} auf der Kante, "
        f"die Tabelle fuehrt dort {auf_kante}."
    )


def test_die_abweichung_steht_zu_recht_nicht_in_der_merge_tabelle() -> None:
    """Die andere Haelfte: Derselbe Lauf bestaetigt die Merge-Tabelle nur.

    Der Absatz begruendet das mit dem Abstand Merge bis Kommentar. Gemessen
    wird gegen die Spanne, die die Tabelle selbst aufspannt — und dagegen, dass
    der Lauf dort wirklich fehlt. Ohne die zweite Zusicherung bliebe offen, ob
    er nicht doch eingetragen wurde.
    """
    fall = _abweichung()
    roh = " ".join(_CLAUDE_MD.read_text(encoding="utf-8").split())
    treffer = _ABWEICHUNG_MERGE.search(roh)
    assert treffer, (
        "Der Satz zum Abstand Merge bis Kommentar steht nicht mehr in der "
        "Form «W Sekunden zwischen Merge (hh:mm:ss) und Kommentar liegen "
        "innerhalb der Spanne»."
    )

    abstand = _sek(fall["kommentar"]) - _sek(treffer["merge"])
    assert abstand > 0, (
        f"{fall['pr']}: Der Kommentar erschien nicht nach dem Merge — das "
        "waere eine neue Form und keine Bestaetigung."
    )
    assert _ZAHLWORT[abstand].capitalize() == treffer["abstand"], (
        f"Abstand ist {abstand} s, der Satz sagt «{treffer['abstand']}»."
    )

    von, bis = _spanne_merge_bis_kommentar()
    assert von <= abstand <= bis, (
        f"{fall['pr']}: Der Abstand ({abstand} s) liegt ausserhalb der Spanne "
        f"der Tabelle ({von}–{bis} s) — dann ist der Lauf auch dort eine "
        "Abweichung und gehoert eingetragen."
    )
    assert fall["pr"] not in {z["PR"] for z in _tabelle(_MERGE)}, (
        f"{fall['pr']} steht in der Merge-Tabelle, obwohl der Absatz sagt, er stehe dort nicht."
    )


# ----------------------------------------------------------------------------
# Die Schwelle unter der Kante (14.12.2026)
#
# #111 lief drei Sekunden unter #110 und ist nicht eingetragen: nach dem
# Wortlaut eine Abweichung, nach der Sache eine Bestaetigung. Der Absatz
# ersetzt fuer die Laufzeit die blosse Kante durch zwei benannte Ausloeser.
# Pruefbar daran ist dreierlei — dass die Zahlen des Satzes aufgehen, dass der
# Lauf wirklich in keiner Tabelle steht, und dass die Schwelle dieselbe Zahl
# nennt wie der Lauf, der sie gesetzt hat. Driften die beiden auseinander,
# steht in CLAUDE.md eine Grenze, die zu nichts gemessen ist.
# ----------------------------------------------------------------------------

_SCHWELLE = re.compile(
    r"\*\*Und die Kante bekommt eine Schwelle: (?P<pr>#\d+) ist nicht "
    r"eingetragen\.\*\*[^—]*lief Codex in (?P<sek>\d+) Sekunden durch — "
    r"Merge (?P<merge>\d\d:\d\d:\d\d), "
    r"Kommentar (?P<kommentar>\d\d:\d\d:\d\d), "
    r"Urteil (?P<urteil>\d\d:\d\d:\d\d), befundlos\."
)

_SCHWELLE_REGEL = re.compile(
    r"was die Verschiebung beendete — ein Lauf \*\*wieder im Band oder "
    r"darüber\*\* — oder ein Lauf \*\*unter (?P<grenze>\d+) s\*\*"
)

# Nur die Zahlen, die ein naechster tiefer Lauf ueberhaupt erreichen kann.
# Ein fehlender Schluessel ist ein Fehlschlag mit KeyError und kein stilles
# Durchgehen: Wer die zwoelfte Zeile unter dem Band eintraegt, soll hier
# anstossen.
_ORDNUNGSZAHL = {2: "zweite", 3: "dritte", 4: "vierte", 5: "fünfte", 6: "sechste"}


def _schwelle() -> tuple[dict[str, str], dict[str, str]]:
    """Den nicht eingetragenen Lauf und die Schwelle aus dem Fliesstext lesen.

    Beide muessen da sein. Fehlt einer, ist das ein Fehlschlag und kein leeres
    Ergebnis — sonst liefen die Zusicherungen darunter leer durch.
    """
    roh = " ".join(_CLAUDE_MD.read_text(encoding="utf-8").split())
    lauf = _SCHWELLE.search(roh)
    assert lauf, (
        "Der Satz zum nicht eingetragenen Lauf steht nicht mehr in der Form, "
        "die dieser Test liest. Erwartet wird: «**Und die Kante bekommt eine "
        "Schwelle: #N ist nicht eingetragen.** … lief Codex in S Sekunden "
        "durch — Merge hh:mm:ss, Kommentar hh:mm:ss, Urteil hh:mm:ss, "
        "befundlos.»"
    )
    regel = _SCHWELLE_REGEL.search(roh)
    assert regel, (
        "Die Schwelle selbst steht nicht mehr in der Form «was die "
        "Verschiebung beendete — ein Lauf **wieder im Band oder darüber** — "
        "oder ein Lauf **unter N s**»."
    )
    return lauf.groupdict(), regel.groupdict()


def test_der_erkenner_findet_die_schwelle() -> None:
    """Kontrolle vor der Messung — und die Zahlen des Satzes gegen sich selbst."""
    lauf, _ = _schwelle()
    gerechnet = _sek(lauf["urteil"]) - _sek(lauf["kommentar"])
    assert gerechnet == int(lauf["sek"]), (
        f"{lauf['pr']}: {lauf['kommentar']} bis {lauf['urteil']} sind "
        f"{gerechnet} s, der Satz sagt {lauf['sek']} s"
    )
    assert _sek(lauf["urteil"]) > _sek(lauf["merge"]), (
        f"{lauf['pr']}: Das Urteil liegt nicht nach dem Merge — dann ist der "
        "Lauf eine neue Form und keine blosse Bestaetigung."
    )


def test_der_lauf_unter_der_schwelle_steht_in_keiner_tabelle() -> None:
    """«Nicht eingetragen» gegen die Tabellen gemessen, nicht gegen den Satz.

    Mitgeprueft ist die Begruendung: Auf der Merge-Seite bleibt der Lauf
    innerhalb der Spanne, die die Tabelle aufspannt. Waere er es nicht, muesste
    er dort eingetragen werden, gleichgueltig wie kurz er lief.
    """
    lauf, _ = _schwelle()
    gefuehrt = [
        name
        for name, kopf in (("Laufzeit-Tabelle", _LAUFZEIT), ("Merge-Tabelle", _MERGE))
        if lauf["pr"] in {z["PR"] for z in _tabelle(kopf)}
    ]
    assert not gefuehrt, (
        f"{lauf['pr']} steht in {gefuehrt}, obwohl der Absatz sagt, der Lauf sei nicht eingetragen."
    )

    abstand = _sek(lauf["kommentar"]) - _sek(lauf["merge"])
    von, bis = _spanne_merge_bis_kommentar()
    assert von <= abstand <= bis, (
        f"{lauf['pr']}: Der Abstand Merge bis Kommentar ({abstand} s) liegt "
        f"ausserhalb der Spanne der Tabelle ({von}–{bis} s) — dann ist der "
        "Lauf auf dieser Seite sehr wohl eine Abweichung."
    )


def test_die_schwelle_nennt_die_zahlen_der_reihe() -> None:
    """Die eigentliche Zusicherung: Die Grenze ist an Gemessenem verankert.

    Die Sekundenzahl der Schwelle ist die kleinste, die der Abschnitt ueberhaupt
    kennt — die Zeilen der Tabelle und der nicht eingetragene Lauf zusammen.
    Ohne diese Rechnung waere sie eine Zahl, die der Absatz ueber sich selbst
    behauptet.

    Die zaehlende Haelfte der Schwelle ist weg, weil sie gefallen ist; was an
    ihre Stelle trat, pruefen die Zusicherungen zur Verschiebung weiter unten.
    """
    # Verankert an dem Lauf, aus dem die Grenze gewonnen wurde, und nicht am
    # jeweiligen Minimum: Die Grenze gehoert zum 14.12.2026. Seit #114 liegt
    # das Minimum darunter — das ist der Grund, warum sie zurueckgezogen wurde,
    # und kein Fehler in diesem Satz.
    lauf, regel = _schwelle()
    assert int(regel["grenze"]) == int(lauf["sek"]), (
        f"Die Schwelle nennt {regel['grenze']} s, der nicht eingetragene Lauf "
        f"{lauf['pr']} lief {lauf['sek']} s."
    )


# ----------------------------------------------------------------------------
# Die beiden Funde von #112 (14.12.2026)
#
# Erstens ist die Schwelle von oben sofort gefallen, auf dem PR, der sie
# eingeführt hat: 45 s, der dritte Lauf unter dem Band. Zweitens stand zum
# ersten Mal der ganzen Reihe das Urteil VOR dem Merge — nicht zufaellig,
# sondern weil gewartet wurde.
#
# Beides laesst sich gegen die Tabellen rechnen, und das dritte Stueck,
# der Vorbehalt zu den zwei Massstaeben, gegen sich selbst: Die zitierten
# Zeitstempel der Statustabelle muessen die Zahl ergeben, die daneben steht.
# ----------------------------------------------------------------------------

_VOR_DEM_MERGE = re.compile(
    r"Auf (?P<pr>#\d+) wurde der Entwurf um (?P<ready>\d\d:\d\d:\d\d) auf "
    r"«ready» gesetzt, der Statuskommentar erschien um "
    r"(?P<kommentar>\d\d:\d\d:\d\d), das Urteil stand um "
    r"(?P<urteil>\d\d:\d\d:\d\d), und gemergt wurde um "
    r"(?P<merge>\d\d:\d\d:\d\d) — (?P<abstand>\d+) Sekunden später"
)

_VERSCHIEBUNG = re.compile(
    r"sein eigener Lauf dauerte (?P<sek>\d+) Sekunden: der "
    r"(?P<ordnungszahl>\w+) unter dem Band, nach (?P<a>\d+) s und (?P<b>\d+) s"
)

_MASSSTAEBE = re.compile(
    r"«Running since (?P<start>[\d:.]+)», «Completed (?P<ende>[\d:.]+)» — das "
    r"sind (?P<tabelle>\d+) s, während `created_at` bis `updated_at` "
    r"(?P<api>\d+) s ergibt\. Die (?P<diff>\w+) Sekunden"
)


def _genau_einer(regex: re.Pattern[str], was: str) -> dict[str, str]:
    """Einen Absatz lesen, oder laut scheitern — nie leer durchgehen."""
    roh = " ".join(_CLAUDE_MD.read_text(encoding="utf-8").split())
    treffer = regex.search(roh)
    assert treffer, f"{was} steht nicht mehr in der Form, die dieser Test liest."
    return treffer.groupdict()


def _sek_genau(uhrzeit: str) -> float:
    """Wie `_sek`, aber mit Bruchteilen — die Statustabelle schreibt sie."""
    stunde, minute, sekunde = uhrzeit.split(":")
    return int(stunde) * 3600 + int(minute) * 60 + float(sekunde)


def test_das_urteil_stand_wirklich_vor_dem_merge() -> None:
    """Die neue Form, gegen die Zeiten des Satzes und gegen beide Tabellen.

    Kippt die Reihenfolge, ist es keine neue Form mehr, sondern die zwoelfte
    Instanz der alten — dann gehoert der Lauf in die Merge-Tabelle und der
    Absatz gestrichen.
    """
    fall = _genau_einer(_VOR_DEM_MERGE, "Der Satz zum Urteil vor dem Merge")
    assert _sek(fall["urteil"]) < _sek(fall["merge"]), (
        f"{fall['pr']}: Das Urteil liegt nicht vor dem Merge."
    )
    gerechnet = _sek(fall["merge"]) - _sek(fall["urteil"])
    assert gerechnet == int(fall["abstand"]), (
        f"{fall['pr']}: {fall['urteil']} bis {fall['merge']} sind {gerechnet} s, "
        f"der Satz sagt {fall['abstand']} s"
    )

    # Der Lauf steht in der Laufzeit-Tabelle und darf nicht in der
    # Merge-Tabelle stehen: Deren letzte Spalte misst, wie weit der Merge dem
    # Urteil vorausging, und das waere hier negativ.
    zeile = [z for z in _tabelle(_LAUFZEIT) if z["PR"] == fall["pr"]]
    assert len(zeile) == 1, f"{fall['pr']} steht {len(zeile)}x in der Laufzeit-Tabelle."
    assert (zeile[0]["Start (UTC)"], zeile[0]["Ende (UTC)"]) == (
        fall["kommentar"],
        fall["urteil"],
    ), f"{fall['pr']}: Absatz und Tabellenzeile nennen verschiedene Zeiten."
    assert fall["pr"] not in {z["PR"] for z in _tabelle(_MERGE)}, (
        f"{fall['pr']} steht in der Merge-Tabelle, obwohl der Merge dem Urteil "
        "nachging — die Spalte «Merge vor dem Urteil um» waere negativ."
    )

    # Und die Zahl, auf der die halbe Antwort steht: so lange dauerte es, bis
    # ueberhaupt etwas dastand, worauf man sehen konnte.
    wartezeit = _sek(fall["kommentar"]) - _sek(fall["ready"])
    satz = f"nach **{_ZAHLWORT[wartezeit]} Sekunden** stand der Kommentar da"
    assert satz in " ".join(_CLAUDE_MD.read_text(encoding="utf-8").split()), (
        f"Zwischen «ready» und Kommentar lagen {wartezeit} s. In CLAUDE.md nicht gefunden: «{satz}»"
    )


def test_die_verschiebung_zaehlt_die_laeufe_unter_dem_band() -> None:
    """«Der dritte unter dem Band», aus Tabelle und Fliesstext zusammengezaehlt.

    Die drei Zahlen im Satz muessen genau die Laeufe sein, die der Abschnitt
    unter dem Band kennt — die Zeilen der Tabelle und den nicht eingetragenen.
    Faellt einer weg oder kommt einer hinzu, ist die Ordnungszahl falsch, und
    mit ihr die Behauptung, das Band beschreibe die Reihe nicht mehr.
    """
    fund = _genau_einer(_VERSCHIEBUNG, "Der Satz zur Verschiebung")
    nicht_eingetragen, _ = _schwelle()

    genannt = sorted(int(fund[s]) for s in ("sek", "a", "b"))
    bekannt = sorted(
        [_dauer_sek(z["Dauer"]) for z in _tabelle(_LAUFZEIT) if _dauer_sek(z["Dauer"]) < _ENG_VON]
        + [int(nicht_eingetragen["sek"])]
    )
    # Teilmenge statt Gleichheit: Der Satz zaehlt den Stand vom 14.12.2026.
    # Jeder genannte Lauf muss ein gemessener unter dem Band sein, und die
    # Ordnungszahl muss zu ihrer Zahl passen — spaetere Laeufe darunter machen
    # ihn nicht falsch. Gleichheit verlangte am 15.12. mit #114 genau das.
    fehlend = [s for s in genannt if s not in bekannt]
    assert not fehlend, f"Der Satz nennt {fehlend} unter dem Band; gemessen sind dort {bekannt}."
    assert _ORDNUNGSZAHL[len(genannt)] == fund["ordnungszahl"], (
        f"Der Satz nennt {len(genannt)} Laeufe unter dem Band, das waere der "
        f"{_ORDNUNGSZAHL[len(genannt)]}. Er sagt «der {fund['ordnungszahl']}»."
    )
    assert int(fund["sek"]) == max(genannt), (
        "Der Lauf, der die Schwelle ausgeloest hat, ist nicht der oberste der "
        "drei — dann ist die Aufzaehlung «nach X und Y» verkehrt herum."
    )


def test_die_beiden_massstaebe_gehen_um_den_versatz_auseinander() -> None:
    """Der Vorbehalt, gegen die zitierten Zeitstempel selbst gerechnet.

    Zwei Quellen nennen dieselbe Laufzeit verschieden. Der Absatz behauptet
    einen Versatz; geprueft wird, dass die zitierten Zeitstempel ihn hergeben
    und dass die API-Zahl die der Tabelle ist.
    """
    fall = _genau_einer(_MASSSTAEBE, "Der Vorbehalt zu den zwei Massstaeben")
    aus_zitat = round(_sek_genau(fall["ende"]) - _sek_genau(fall["start"]))
    assert aus_zitat == int(fall["tabelle"]), (
        f"Die zitierten Zeitstempel ergeben {aus_zitat} s, der Satz sagt {fall['tabelle']} s."
    )

    versatz = int(fall["tabelle"]) - int(fall["api"])
    assert versatz > 0, "Die Statustabelle meldet nicht mehr die laengere Dauer."
    assert _ZAHLWORT[versatz] == fall["diff"], (
        f"Der Versatz ist {versatz} s, der Satz sagt «{fall['diff']}»."
    )

    dauern = {z["PR"]: _dauer_sek(z["Dauer"]) for z in _tabelle(_LAUFZEIT)}
    vor_dem_merge = _genau_einer(_VOR_DEM_MERGE, "Der Satz zum Urteil vor dem Merge")
    assert dauern[vor_dem_merge["pr"]] == int(fall["api"]), (
        f"Die Tabelle fuehrt {vor_dem_merge['pr']} mit "
        f"{dauern[vor_dem_merge['pr']]} s, der Vorbehalt nennt {fall['api']} s "
        "als die Zahl aus `created_at`/`updated_at`."
    )


# ----------------------------------------------------------------------------
# Die beiden Funde von #113 (14.12.2026)
#
# Erstens ist die Absage von #100 wiedergekommen, und das Fenster schloss sich
# diesmal nach 75 statt nach 17 Minuten. Zweitens liegt der Lauf mit 50 s
# wieder im Band — die Bedingung, die #112 selbst formuliert hatte.
#
# Gerechnet wird beides gegen die Tabellen und gegen die Absaetze zum ERSTEN
# Fall: Die Spanne von #100 steht dort als zwei Uhrzeiten, und der Satz hier
# behauptet ihre Differenz. Driftet eine der beiden Seiten, faellt es auf.
# ----------------------------------------------------------------------------

_ABSAGE_WIEDER = re.compile(
    r"Am [\d.]+ stand auf (?P<pr>#\d+) wortgleich dieselbe Meldung: Entwurf "
    r"eröffnet (?P<eroeffnet>\d\d:\d\d:\d\d), Absage (?P<absage>\d\d:\d\d:\d\d), "
    r"«ready» (?P<ready>\d\d:\d\d:\d\d), Statuskommentar "
    r"(?P<kommentar>\d\d:\d\d:\d\d), Urteil (?P<urteil>\d\d:\d\d:\d\d) — "
    r"befundlos, auf demselben Head\. Zwischen Absage und Statuskommentar "
    r"liegen damit \*\*(?P<fenster>\d+) Sekunden\*\*; auf (?P<vergleich>#\d+) "
    r"waren es (?P<alt>\d+ min \d+ s)\."
)

_ABSAGE_MERGE = re.compile(
    r"Gemergt wurde (?P<merge>\d\d:\d\d:\d\d) — (?P<nach_ready>\w+) Sekunden "
    r"nach «ready» und (?P<vor_kommentar>\w+) Sekunden, bevor der "
    r"Statuskommentar überhaupt existierte"
)

# Die zwei Uhrzeiten des ersten Falls, jede aus ihrem eigenen Absatz.
_ABSAGE_ERSTE = re.compile(
    r"Am [\d.]+ um (?P<absage>\d\d:\d\d:\d\d) UTC stand auf PR (?P<pr>#\d+) "
    r"statt des Statuskommentars dies"
)
_ABSAGE_ERSTE_LAUF = re.compile(
    r"(?P<pr>#\d+) wurde um \d\d:\d\d:\d\d auf «ready» gesetzt; der Lauf "
    r"startete um \d\d:\d\d:\d\d, der Statuskommentar erschien um "
    r"(?P<kommentar>\d\d:\d\d:\d\d)"
)

_BAND_ZURUECK = re.compile(
    r"\*\*Und das Band war am selben Tag wieder da: (?P<pr>#\d+)\.\*\* Am "
    r"[\d.]+ lief Codex in (?P<sek>\d+) Sekunden durch — Kommentar "
    r"(?P<kommentar>\d\d:\d\d:\d\d), Urteil (?P<urteil>\d\d:\d\d:\d\d), "
    r"befundlos\."
)

_NEUE_GRENZEN = re.compile(
    r"(?P<zeilen>\w+) Zeilen lagen am (?P<datum>[\d.]+) zwischen "
    r"(?P<tab_min>\d+) s und (?P<tab_max>\d+ min \d+ s), und mit dem nicht "
    r"eingetragenen (?P<nicht>#\d+) reichte das Gemessene bis "
    r"(?P<mess_min>\d+) s hinunter"
)
_NEUE_REGEL = re.compile(
    r"nur noch ein Lauf \*\*unter (?P<unten>\d+) s\*\* oder \*\*über "
    r"(?P<oben>\d+ min \d+ s)\*\*"
)


def test_die_zweite_absage_rechnet_sich_auf() -> None:
    """Der zweite Absage-Fall gegen seine eigenen Zeiten und gegen den ersten.

    Drei Dinge haengen daran. Die Fensterbreite ist die Differenz zweier
    Uhrzeiten im selben Satz. Die Reihenfolge ist die Behauptung des Absatzes:
    Absage auf dem Eroeffnen, Lauf auf «ready» — kippt sie, traegt die
    Ausloeser-Lesart nicht mehr. Und die Spanne des ERSTEN Falls wird nicht
    abgeschrieben, sondern aus dessen eigenen Absaetzen nachgerechnet.
    """
    fall = _genau_einer(_ABSAGE_WIEDER, "Der Satz zur zweiten Absage")
    text = " ".join(_CLAUDE_MD.read_text(encoding="utf-8").split())

    fenster = _sek(fall["kommentar"]) - _sek(fall["absage"])
    assert fenster == int(fall["fenster"]), (
        f"{fall['pr']}: {fall['absage']} bis {fall['kommentar']} sind "
        f"{fenster} s, der Satz sagt {fall['fenster']} s"
    )
    ueberschrift = f"schloss sich das Fenster nach {fall['fenster']} Sekunden"
    assert ueberschrift in text, f"In CLAUDE.md nicht gefunden: «{ueberschrift}»"

    folge = ("eroeffnet", "absage", "ready", "kommentar", "urteil")
    zeiten = [_sek(fall[name]) for name in folge]
    assert zeiten == sorted(zeiten), (
        f"{fall['pr']}: Die Zeiten stehen nicht in der Reihenfolge "
        f"{folge} — dann sitzt die Absage nicht auf dem Eroeffnen des "
        "Entwurfs und der Lauf nicht auf «ready», und der Absatz behauptet "
        "eine Paarung, die seine eigenen Zahlen nicht hergeben."
    )

    zeile = [z for z in _tabelle(_LAUFZEIT) if z["PR"] == fall["pr"]]
    assert len(zeile) == 1, f"{fall['pr']} steht {len(zeile)}x in der Laufzeit-Tabelle."
    assert (zeile[0]["Start (UTC)"], zeile[0]["Ende (UTC)"]) == (
        fall["kommentar"],
        fall["urteil"],
    ), f"{fall['pr']}: Absatz und Tabellenzeile nennen verschiedene Zeiten."

    erste = _genau_einer(_ABSAGE_ERSTE, "Der Satz zur ersten Absage")
    erste_lauf = _genau_einer(_ABSAGE_ERSTE_LAUF, "Der Satz zum nachgeholten Lauf")
    assert erste["pr"] == fall["vergleich"] == erste_lauf["pr"], (
        f"Verglichen wird mit {fall['vergleich']}, die Absaetze zum ersten Fall "
        f"handeln von {erste['pr']} und {erste_lauf['pr']}."
    )
    alt = _sek(erste_lauf["kommentar"]) - _sek(erste["absage"])
    assert alt == _dauer_sek(fall["alt"]), (
        f"{erste['pr']}: {erste['absage']} bis {erste_lauf['kommentar']} sind "
        f"{alt} s, der Vergleich nennt {fall['alt']}"
    )
    assert alt > fenster, (
        "Das Fenster des zweiten Falls ist nicht kuerzer als das des ersten — "
        "dann ist der ganze Absatz gegenstandslos."
    )


def test_der_merge_lag_im_fenster_der_zweiten_absage() -> None:
    """Der teure Teil: gemergt, bevor der Statuskommentar existierte.

    Beide Zahlwoerter werden gegen die Uhrzeiten gerechnet. Mitgeprueft ist die
    Begruendung dafuer, dass dieser Lauf NICHT in der Merge-Tabelle steht: Der
    Abstand bleibt in deren Spanne.
    """
    fall = _genau_einer(_ABSAGE_WIEDER, "Der Satz zur zweiten Absage")
    merge = _genau_einer(_ABSAGE_MERGE, "Der Satz zum Merge im Fenster")

    nach_ready = _sek(merge["merge"]) - _sek(fall["ready"])
    assert _ZAHLWORT[nach_ready] == merge["nach_ready"], (
        f"Zwischen «ready» ({fall['ready']}) und Merge ({merge['merge']}) "
        f"liegen {nach_ready} s, der Satz sagt «{merge['nach_ready']}»."
    )
    vor_kommentar = _sek(fall["kommentar"]) - _sek(merge["merge"])
    assert _ZAHLWORT[vor_kommentar] == merge["vor_kommentar"], (
        f"Zwischen Merge ({merge['merge']}) und Kommentar "
        f"({fall['kommentar']}) liegen {vor_kommentar} s, der Satz sagt "
        f"«{merge['vor_kommentar']}»."
    )
    assert vor_kommentar > 0, (
        "Der Statuskommentar stand schon, als gemergt wurde — dann gab es das "
        "Fenster nicht, das der Absatz beschreibt."
    )

    von, bis = _spanne_merge_bis_kommentar()
    assert von <= vor_kommentar <= bis, (
        f"Der Abstand Merge bis Kommentar ({vor_kommentar} s) liegt ausserhalb "
        f"der Spanne der Merge-Tabelle ({von}–{bis} s) — dann ist der Lauf "
        "dort sehr wohl nachzutragen."
    )
    assert fall["pr"] not in {z["PR"] for z in _tabelle(_MERGE)}, (
        f"{fall['pr']} steht in der Merge-Tabelle, obwohl der Absatz sagt, "
        "die Merge-Seite sei nicht nachgetragen."
    )


def test_der_lauf_im_band_beendet_die_verschiebung() -> None:
    """«Wieder im Band» gegen das Band gerechnet, nicht gegen den Satz.

    Der Absatz traegt nur, wenn die Dauer wirklich im Band liegt: Darunter waere
    es der vierte Lauf unter dem Band und damit die Verschiebung, nicht ihr
    Ende. Die Zahl «statt neun von dreizehn» im selben Satz ist ein Zitat des
    vorigen Standes und wird bewusst nicht nachgerechnet — die lebende Haelfte
    prueft `test_die_haeufung_und_der_ausreisser_stimmen`.
    """
    fund = _genau_einer(_BAND_ZURUECK, "Der Satz zum Lauf wieder im Band")
    absage = _genau_einer(_ABSAGE_WIEDER, "Der Satz zur zweiten Absage")
    assert fund["pr"] == absage["pr"], (
        f"Die beiden Funde handeln von {fund['pr']} und {absage['pr']} — erwartet war derselbe PR."
    )

    gerechnet = _sek(fund["urteil"]) - _sek(fund["kommentar"])
    assert gerechnet == int(fund["sek"]), (
        f"{fund['pr']}: {fund['kommentar']} bis {fund['urteil']} sind "
        f"{gerechnet} s, der Satz sagt {fund['sek']} s"
    )
    assert _ENG_VON <= gerechnet <= _ENG_BIS, (
        f"{fund['pr']} liegt mit {gerechnet} s nicht im Band "
        f"({_ENG_VON}–{_ENG_BIS} s) — dann beendet der Lauf die Verschiebung "
        "nicht, sondern setzt sie fort."
    )

    zeile = [z for z in _tabelle(_LAUFZEIT) if z["PR"] == fund["pr"]]
    assert len(zeile) == 1, f"{fund['pr']} steht {len(zeile)}x in der Laufzeit-Tabelle."
    assert _dauer_sek(zeile[0]["Dauer"]) == gerechnet, (
        f"{fund['pr']}: Die Tabelle fuehrt {zeile[0]['Dauer']}, der Absatz {gerechnet} s."
    )

    # Der Recap «zehn von vierzehn statt neun von dreizehn» im selben Absatz
    # wird hier NICHT nachgerechnet: Er haelt den Stand vom 14.12.2026 fest.
    # Die lebende Quote prueft `test_die_haeufung_und_der_ausreisser_stimmen`.


def test_die_neuen_grenzen_umschliessen_alles_gemessene() -> None:
    """Die Grenzen der neuen Regel gegen Tabelle und nicht eingetragenen Lauf.

    Die Regel sagt: eingetragen wird nur noch, was ausserhalb von allem liegt,
    was gemessen ist. Das ist pruefbar — und mit ihm der Satz daneben, der
    Tabelle und Gemessenes auseinanderhaelt. Faellt diese Unterscheidung weg,
    ist die untere Grenze die der Tabelle, und #111 waere eine Abweichung,
    obwohl es als keine eingetragen wurde.
    """
    grenzen = _genau_einer(_NEUE_GRENZEN, "Der Satz zu Tabelle und Gemessenem")
    regel = _genau_einer(_NEUE_REGEL, "Die neue Eintragungsregel")
    nicht_eingetragen, _ = _schwelle()

    tab = [_dauer_sek(z["Dauer"]) for z in _bis(_LAUFZEIT, grenzen["datum"])]
    gemessen = tab + [int(nicht_eingetragen["sek"])]

    # Gerechnet wird gegen die Tabelle des Stichtags, den der Satz selbst
    # nennt. Die 36 s darin sind der tiefste Wert jenes Tages und werden hier
    # nicht gehalten; das tut der Absatz zu #114, der sie ausdruecklich
    # abloest.
    assert _ZAHLWORT[len(tab)] == grenzen["zeilen"].lower(), (
        f"Am {grenzen['datum']} standen {len(tab)} Zeilen, der Satz sagt «{grenzen['zeilen']}»."
    )
    assert _dauer_sek(grenzen["tab_max"]) == max(tab), (
        f"Laengste Zeile am {grenzen['datum']}: {max(tab)} s, der Satz sagt {grenzen['tab_max']}."
    )
    assert grenzen["nicht"] == nicht_eingetragen["pr"], (
        f"Der Satz nennt {grenzen['nicht']} als nicht eingetragen, die Schwelle "
        f"handelt von {nicht_eingetragen['pr']}."
    )
    assert int(grenzen["mess_min"]) == int(nicht_eingetragen["sek"]), (
        f"Der Satz nennt {grenzen['mess_min']} s als tiefsten gemessenen Punkt "
        f"jenes Tages; {nicht_eingetragen['pr']} lief {nicht_eingetragen['sek']} s."
    )

    assert int(regel["unten"]) == int(nicht_eingetragen["sek"]), (
        f"Die Regel nennt {regel['unten']} s als untere Grenze, gewonnen war "
        f"sie aus {nicht_eingetragen['pr']} mit {nicht_eingetragen['sek']} s."
    )
    assert _dauer_sek(regel["oben"]) == max(gemessen), (
        f"Die Regel nennt {regel['oben']} als obere Grenze, gemessen sind "
        f"{_dauer_text(max(gemessen))}."
    )


# ----------------------------------------------------------------------------
# Die Funde vom 15.12.2026 (#114)
#
# Der Lauf unterbot die Untergrenze, die #113 gezogen hatte — zum dritten Mal
# in Folge faellt eine Regel am eigenen PR. Daraus zwei pruefbare Dinge: dass
# die Unterbietung stimmt, und dass dahinter keine neue Grenze mehr steht.
#
# Die Unterscheidung «Gemessenes gegen Tabelle» aus dem Absatz zu #113 ist
# damit verfallen; der Absatz zu #114 nennt beide Zahlen und wird gegen die
# Tabelle und gegen jenen Absatz gerechnet.
# ----------------------------------------------------------------------------

_UNTERGRENZE_GEFALLEN = re.compile(
    r"\*\*Und die neue Untergrenze ist sofort gefallen: (?P<pr>#\d+)\.\*\* Am "
    r"(?P<datum>[\d.]+) lief Codex in (?P<sek>\d+) Sekunden durch — Kommentar "
    r"(?P<kommentar>\d\d:\d\d:\d\d), Urteil (?P<urteil>\d\d:\d\d:\d\d), "
    r"befundlos\. Das sind (?P<unter>\w+) Sekunden unter der Grenze"
)

_MERGE_SEITE = re.compile(
    r"Die Merge-Seite ist unauffällig: (?P<wort>\w+) Sekunden zwischen Merge "
    r"\((?P<merge>\d\d:\d\d:\d\d)\) und Kommentar"
)

_VERFALLEN = re.compile(
    r"nennt (?P<alt>\d+) s als letztere; seit (?P<pr>#\d+) fallen beide auf "
    r"(?P<neu>\d+) s zusammen"
)

_KEINE_GRENZE = re.compile(
    r"Die Tabelle hat ihren Zweck erfüllt: (?P<zeilen>\w+) Läufe, Faktor "
    r"(?P<faktor>\w+), keine Regel\."
)


def test_die_untergrenze_ist_wirklich_unterboten() -> None:
    """Die Unterbietung gegen die Grenze, die galt — und gegen die Tabelle.

    Drei Dinge haengen daran: die Laufzeit aus den beiden Uhrzeiten, der
    Abstand zur Grenze des Absatzes darueber, und dass die Zeile in der
    Tabelle dieselbe Zahl fuehrt. Liegt der Lauf nicht unter jener Grenze,
    haette er nach der damaligen Regel draussen bleiben muessen.
    """
    fund = _genau_einer(_UNTERGRENZE_GEFALLEN, "Der Satz zur gefallenen Untergrenze")
    # Die Grenze, die beim Lauf galt, ist die des #113-Absatzes und nicht die
    # Schwelle davor: Jene war zu diesem Zeitpunkt schon abgeloest.
    regel = _genau_einer(_NEUE_REGEL, "Die Eintragungsregel, die beim Lauf galt")
    dauern = {z["PR"]: _dauer_sek(z["Dauer"]) for z in _bis(_LAUFZEIT, fund["datum"])}

    gerechnet = _sek(fund["urteil"]) - _sek(fund["kommentar"])
    assert gerechnet == int(fund["sek"]), (
        f"{fund['pr']}: {fund['kommentar']} bis {fund['urteil']} sind "
        f"{gerechnet} s, der Satz sagt {fund['sek']} s"
    )
    assert gerechnet < int(regel["unten"]), (
        f"{fund['pr']} liegt mit {gerechnet} s nicht unter der Grenze von "
        f"{regel['unten']} s — dann ist die Untergrenze nicht gefallen."
    )
    assert _ZAHLWORT[int(regel["unten"]) - gerechnet] == fund["unter"], (
        f"Unterboten um {int(regel['unten']) - gerechnet} s, der Satz sagt «{fund['unter']}»."
    )
    assert dauern.get(fund["pr"]) == gerechnet, (
        f"{fund['pr']}: Die Tabelle fuehrt {dauern.get(fund['pr'])} s, der Absatz {gerechnet} s."
    )
    assert gerechnet == min(dauern.values()), (
        f"{fund['pr']} ist mit {gerechnet} s nicht die kuerzeste Zeile der "
        "Tabelle — dann ist «die kuerzeste Laufzeit der Reihe» falsch."
    )


def test_die_merge_seite_von_114_bleibt_in_der_spanne() -> None:
    """Die Begruendung dafuer, die Merge-Seite nicht nachzutragen.

    Geprueft wird beides: dass das Zahlwort die Differenz der Uhrzeiten ist,
    und dass sie in der Spanne der Merge-Tabelle liegt. Laege sie darueber,
    waere der Lauf dort sehr wohl eine Abweichung.
    """
    fund = _genau_einer(_UNTERGRENZE_GEFALLEN, "Der Satz zur gefallenen Untergrenze")
    seite = _genau_einer(_MERGE_SEITE, "Der Satz zur Merge-Seite von #114")

    abstand = _sek(fund["kommentar"]) - _sek(seite["merge"])
    assert _ZAHLWORT[abstand] == seite["wort"], (
        f"Zwischen Merge ({seite['merge']}) und Kommentar ({fund['kommentar']}) "
        f"liegen {abstand} s, der Satz sagt «{seite['wort']}»."
    )
    von, bis = _spanne_merge_bis_kommentar()
    assert von <= abstand <= bis, (
        f"Der Abstand ({abstand} s) liegt ausserhalb der Spanne der "
        f"Merge-Tabelle ({von}–{bis} s) — dann ist er nachzutragen."
    )
    assert fund["pr"] not in {z["PR"] for z in _tabelle(_MERGE)}, (
        f"{fund['pr']} steht in der Merge-Tabelle, obwohl der Absatz sie unauffaellig nennt."
    )


def test_die_verfallene_unterscheidung_nennt_beide_zahlen() -> None:
    """Der Absatz, der die datierte 36 s des #113-Absatzes abloest.

    Er ist die Stelle, an der jene Zahl noch gehalten wird: Sie muss die des
    anderen Absatzes sein, die neue muss das Minimum der Tabelle sein, und die
    neue muss unter der alten liegen. Ohne das Letzte ist nichts verfallen.
    """
    verfallen = _genau_einer(_VERFALLEN, "Der Satz zur verfallenen Unterscheidung")
    grenzen = _genau_einer(_NEUE_GRENZEN, "Der Satz zu Tabelle und Gemessenem")
    fund = _genau_einer(_UNTERGRENZE_GEFALLEN, "Der Satz zur gefallenen Untergrenze")
    dauern = {z["PR"]: _dauer_sek(z["Dauer"]) for z in _bis(_LAUFZEIT, fund["datum"])}

    assert verfallen["pr"] == fund["pr"], (
        f"Verfallen ist die Unterscheidung laut Satz seit {verfallen['pr']}, "
        f"der Lauf dazu ist {fund['pr']}."
    )
    assert int(verfallen["alt"]) == int(grenzen["tab_min"]), (
        f"Der Satz nennt {verfallen['alt']} s als alte Tabellengrenze, der "
        f"Absatz zu #113 nennt {grenzen['tab_min']} s."
    )
    assert int(verfallen["neu"]) == min(dauern.values()), (
        f"Der Satz nennt {verfallen['neu']} s, das Minimum der Tabelle liegt "
        f"bei {min(dauern.values())} s."
    )
    assert int(verfallen["neu"]) < int(verfallen["alt"]), (
        "Die neue Zahl liegt nicht unter der alten — dann sind die beiden "
        "Grenzen nicht zusammengefallen."
    )


def test_die_laufzeit_bekommt_keine_grenze_mehr() -> None:
    """Der Rueckzug der Regel, gegen die Tabelle und gegen den Text dahinter.

    Die beiden Zahlen im Satz begruenden den Rueckzug und beschreiben die
    Tabelle vom Tag des #114-Absatzes; gerechnet wird gegen deren Zeilen.
    Und hinter ihm darf keine neue Eintragungsregel fuer die Laufzeit mehr
    stehen — sonst ist der Rueckzug bloss behauptet.
    """
    fund = _genau_einer(_KEINE_GRENZE, "Der Satz zum Rueckzug der Grenze")
    tag = _genau_einer(_UNTERGRENZE_GEFALLEN, "Der Satz zur gefallenen Untergrenze")
    dauern = {z["PR"]: _dauer_sek(z["Dauer"]) for z in _bis(_LAUFZEIT, tag["datum"])}

    assert _ZAHLWORT[len(dauern)] == fund["zeilen"].lower(), (
        f"Am {tag['datum']} standen {len(dauern)} Zeilen, der Satz sagt «{fund['zeilen']}»."
    )
    verhaeltnis = max(dauern.values()) / min(dauern.values())
    assert _ZAHLWORT[int(verhaeltnis)] == fund["faktor"], (
        f"Das Verhaeltnis ist {verhaeltnis:.2f}, der Satz sagt «{fund['faktor']}»."
    )

    text = " ".join(_CLAUDE_MD.read_text(encoding="utf-8").split())
    _, dahinter = text.split("keine Regel.", 1)
    assert "Eingetragen wird" not in dahinter, (
        "Hinter dem Rueckzug steht wieder eine Eintragungsregel — dann ist die "
        "Figur, vor der der Absatz warnt, zum fuenften Mal gebaut."
    )


# ----------------------------------------------------------------------------
# Die erste Spanne ueber dreizehn Sekunden (16.12.2026)
#
# #117 ist der erste Lauf, der nicht ueber die Laufzeit in den Abschnitt kommt,
# sondern ueber den Abstand zwischen Merge und Erscheinen des Kommentars. Die
# Regel nennt dafuer eine Schwelle; geprueft wird hier, dass der Absatz sie
# wirklich reisst und nicht bloss behauptet, sie zu reissen — und dass die
# Zahl daneben, die 19 Sekunden bis zum Kommentar, gegen #112 aufgeht.
# ----------------------------------------------------------------------------

_SPANNE_ERSTMALS = re.compile(
    r"\*\*Und die Spanne ist erstmals über dreizehn Sekunden: (?P<pr>#\d+)\.\*\* "
    r"Am [\d.]+ wurde der Entwurf um (?P<ready>\d\d:\d\d:\d\d) auf «ready» "
    r"gesetzt, um (?P<merge>\d\d:\d\d:\d\d) gemergt, der Statuskommentar "
    r"erschien um (?P<kommentar>\d\d:\d\d:\d\d), und um "
    r"(?P<urteil>\d\d:\d\d:\d\d) stand das Urteil — befundlos, `get_reviews` "
    r"leer\. Zwischen Merge und Erscheinen liegen \*\*(?P<spanne>\d+) "
    r"Sekunden\*\*; die grösste Spanne der (?P<zeilen>\w+) Zeilen davor lag bei "
    r"(?P<vorher>\d+) s auf (?P<vorher_pr>#\d+)\."
)

_READY_ABSTAND = re.compile(
    r"auf «ready» bis zum Erscheinen des Kommentars waren es \*\*(?P<sek>\d+) "
    r"Sekunden\*\*\."
)

_ZU_FRUEH = re.compile(r"ist hier (?P<wort>\w+) Sekunden zu früh")

_FUENFTE_GRENZE = re.compile(
    r"Sie bei (?P<neu>\d+) s neu anzusetzen wäre die (?P<ordnung>\w+) Grenze am "
    r"gemessenen Rand, und (?P<gefallen>\w+) davon hat der jeweils nächste Lauf "
    r"überschritten\."
)

_VIERMAL = re.compile(
    r"\*\*Die Laufzeit bekommt deshalb keine Grenze mehr\.\*\* (?P<wort>\w+)mal "
    r"ist hier eine am gemessenen Rand gezogen worden"
)

_ZAHL_ZU_WORT = {wort: zahl for zahl, wort in _ZAHLWORT.items()}


def test_der_erkenner_findet_die_erste_lange_spanne() -> None:
    """Kontrolle vor der Messung, und die Zeiten gegen die Tabellenzeile.

    Der Absatz nennt vier Zeitpunkte; zwei davon stehen auch in der
    Merge-Tabelle. Gehen sie auseinander, stammt einer aus einer anderen
    Abfrage — genau der Fehler, den der Kopf dieser Datei beschreibt.
    """
    fall = _genau_einer(_SPANNE_ERSTMALS, "Der Satz zur ersten langen Spanne")
    assert _sek(fall["ready"]) < _sek(fall["merge"]) < _sek(fall["kommentar"]), (
        f"{fall['pr']}: Die drei Zeitpunkte stehen nicht in der Reihenfolge "
        "«ready», Merge, Kommentar — dann beschreibt der Absatz einen anderen "
        "Ablauf, als er behauptet."
    )

    zeile = [z for z in _tabelle(_MERGE) if z["PR"] == fall["pr"]]
    assert len(zeile) == 1, f"{fall['pr']} steht {len(zeile)}x in der Merge-Tabelle."
    assert (zeile[0]["Merge"], zeile[0]["Kommentar erscheint"], zeile[0]["Urteil steht"]) == (
        fall["merge"],
        fall["kommentar"],
        fall["urteil"],
    ), f"{fall['pr']}: Absatz und Tabellenzeile nennen verschiedene Zeiten."

    gerechnet = _sek(fall["kommentar"]) - _sek(fall["merge"])
    assert gerechnet == int(fall["spanne"]), (
        f"{fall['pr']}: {fall['merge']} bis {fall['kommentar']} sind "
        f"{gerechnet} s, der Satz sagt {fall['spanne']} s"
    )


def test_die_lange_spanne_ist_wirklich_die_erste() -> None:
    """Die Zusicherung: Vor #117 war keine Spanne so gross.

    Gerechnet gegen die Merge-Tabelle, nicht gegen eine Wiederholung des
    Satzes. Faellt dieser Test, ist #117 kein Eintragungsgrund — dann gehoert
    der Absatz gestrichen und nicht die Zusicherung gelockert.
    """
    fall = _genau_einer(_SPANNE_ERSTMALS, "Der Satz zur ersten langen Spanne")
    zeilen = _tabelle(_MERGE)
    stelle = [i for i, z in enumerate(zeilen) if z["PR"] == fall["pr"]]
    assert len(stelle) == 1, f"{fall['pr']} steht {len(stelle)}x in der Merge-Tabelle."
    andere = {
        z["PR"]: _sek(z["Kommentar erscheint"]) - _sek(z["Merge"]) for z in zeilen[: stelle[0]]
    }
    assert andere, "Vor diesem Lauf fuehrt die Merge-Tabelle keine Zeile."

    assert _ZAHL_ZU_WORT[fall["zeilen"]] == len(andere), (
        f"Der Satz spricht von {fall['zeilen']} Zeilen davor, die Tabelle "
        f"fuehrt {len(andere)} andere."
    )

    groesster = max(andere, key=lambda pr: andere[pr])
    assert groesster == fall["vorher_pr"], (
        f"Die groesste Spanne davor hat {groesster} mit {andere[groesster]} s, "
        f"der Satz nennt {fall['vorher_pr']}."
    )
    assert andere[groesster] == int(fall["vorher"]), (
        f"{groesster} hat {andere[groesster]} s, der Satz sagt {fall['vorher']} s"
    )
    assert int(fall["spanne"]) > andere[groesster], (
        f"{fall['pr']} liegt mit {fall['spanne']} s nicht ueber der groessten "
        f"Spanne davor ({andere[groesster]} s) — keine Abweichung."
    )


def test_die_ready_zahl_geht_gegen_112_auf() -> None:
    """Die 19 Sekunden und das «zu früh» gegen die beiden Absaetze.

    Beide Zahlen sind aus Zeitpunkten gerechnet, die anderswo in der Datei
    stehen: die 19 aus «ready» und Kommentar dieses Absatzes, das «zu früh»
    aus der Differenz zu den dreizehn Sekunden von #112. Bleibt eine stehen,
    waehrend sich die andere aendert, behauptet der Absatz eine Vorsicht, die
    er nicht mehr rechnet.
    """
    fall = _genau_einer(_SPANNE_ERSTMALS, "Der Satz zur ersten langen Spanne")
    abstand = _genau_einer(_READY_ABSTAND, "Der Satz zum Abstand ab «ready»")
    gerechnet = _sek(fall["kommentar"]) - _sek(fall["ready"])
    assert gerechnet == int(abstand["sek"]), (
        f"{fall['ready']} bis {fall['kommentar']} sind {gerechnet} s, der Satz "
        f"sagt {abstand['sek']} s"
    )

    # #112 ist der Lauf, an dem die dreizehn Sekunden gemessen wurden.
    zwoelf = _genau_einer(_VOR_DEM_MERGE, "Der Satz zum Urteil vor dem Merge")
    wartezeit = _sek(zwoelf["kommentar"]) - _sek(zwoelf["ready"])
    zu_frueh = _genau_einer(_ZU_FRUEH, "Der Satz zum «zu früh»")
    assert _ZAHL_ZU_WORT[zu_frueh["wort"]] == gerechnet - wartezeit, (
        f"{gerechnet} s hier gegen {wartezeit} s auf {zwoelf['pr']} sind "
        f"{gerechnet - wartezeit} s, der Satz sagt «{zu_frueh['wort']}»"
    )


def test_die_nicht_gezogene_grenze_zaehlt_die_gefallenen() -> None:
    """Die «fünfte Grenze» gegen die vier, die der Abschnitt zaehlt.

    Zwei Zahlwoerter in einem Satz, beide abhaengig von einem Absatz weiter
    oben. Waechst dort die Zahl der gefallenen Grenzen, muss sie hier
    mitwachsen — sonst steht die Begruendung auf einer Zahl von gestern.
    """
    grenze = _genau_einer(_FUENFTE_GRENZE, "Der Satz zur nicht gezogenen Schwelle")
    viermal = _genau_einer(_VIERMAL, "Der Satz zu den vier gefallenen Grenzen")
    gefallen = _ZAHL_ZU_WORT[viermal["wort"].lower()]

    assert _ZAHL_ZU_WORT[grenze["gefallen"].lower()] == gefallen, (
        f"Der Abschnitt zaehlt {gefallen} gefallene Grenzen, der Satz sagt «{grenze['gefallen']}»."
    )
    assert _ORDNUNGSZAHL[gefallen + 1] == grenze["ordnung"], (
        f"Nach {gefallen} gefallenen Grenzen waere eine neue die "
        f"{_ORDNUNGSZAHL[gefallen + 1]}, der Satz sagt «{grenze['ordnung']}»."
    )

    fall = _genau_einer(_SPANNE_ERSTMALS, "Der Satz zur ersten langen Spanne")
    assert int(grenze["neu"]) == int(fall["spanne"]), (
        f"Die nicht gezogene Grenze laege bei {grenze['neu']} s, die gemessene "
        f"Spanne ist {fall['spanne']} s — zwei verschiedene Zahlen."
    )


# ----------------------------------------------------------------------------
# Die Falle in den Gates (17.12.2026)
#
# Der Absatz zu den zwei Arten von Zahl sagt voraus, ein Gate, das gegen die
# Gegenwart rechne, koenne ein datiertes Zitat genauso umschreiben wie ein
# Suchen-und-Ersetzen. Mit der sechzehnten Laufzeit-Zeile ist das eingetreten:
# drei Gates fielen, keines wegen eines Fehlers im Text.
#
# Gehalten wird deshalb beides — dass es die drei genannten Tests gibt, und
# dass die Zahl der vorsorglich nachgezogenen stimmt. Ein Name, der sich
# aendert, macht den Absatz sonst still falsch, und ein weiteres Gate mit
# Stichtag bliebe ungezaehlt.
# ----------------------------------------------------------------------------

_STICHTAG = ("Test", "rechnete gegen", "wogegen der Satz steht")

_FALLE = re.compile(
    r"\*\*Und zugeschlagen hat die Falle zum ersten Mal in den Tests\.\*\* "
    r"Derselbe Absatz[^|]*?ausgelöst: (?P<zahl>\w+) Tests fielen"
)
_VORSORGE = re.compile(
    r"(?P<zahl>\w+) weitere Gates derselben Art in derselben Datei standen noch grün"
)


def _ruft_stichtag_auf() -> set[str]:
    """Die Tests dieser Datei, die `_bis` wirklich aufrufen.

    Gelesen wird der Syntaxbaum und nicht der Text: Ein Textvergleich hat
    den zaehlenden Test zweimal mitgezaehlt — erst ueber die Erwaehnung des
    Helfers in seiner Docstring, dann ueber dessen Nennung in Aufrufform.
    Beide Male sah das Ergebnis aus wie ein drittes Gate.
    """
    baum = ast.parse(pathlib.Path(__file__).read_text(encoding="utf-8"))
    return {
        knoten.name
        for knoten in ast.walk(baum)
        if isinstance(knoten, ast.FunctionDef)
        and knoten.name.startswith("test_")
        and any(
            isinstance(ruf, ast.Call) and isinstance(ruf.func, ast.Name) and ruf.func.id == "_bis"
            for ruf in ast.walk(knoten)
        )
    }


def test_die_genannten_gates_gibt_es_wirklich() -> None:
    """Der Absatz nennt vier Tests namentlich — die muessen existieren.

    Gerechnet wird die Zahl im Satz gegen die Zeilen der Tabelle und jeder
    Name gegen die Testdateien. Benennt jemand einen Test um, erzaehlt der
    Absatz sonst weiter von einem Gate, das es nicht mehr gibt.
    """
    fund = _genau_einer(_FALLE, "Der Satz zur Falle in den Tests")
    zeilen = _tabelle(_STICHTAG, praefix="`")
    assert _ZAHLWORT[len(zeilen)] == fund["zahl"].lower(), (
        f"Die Tabelle fuehrt {len(zeilen)} Zeilen, der Satz sagt «{fund['zahl']}»."
    )

    verzeichnis = pathlib.Path(__file__).resolve().parent
    quelle = "\n".join(d.read_text(encoding="utf-8") for d in sorted(verzeichnis.glob("test_*.py")))
    for zeile in zeilen:
        name = zeile["Test"].strip("`")
        assert quelle.count(f"def {name}(") == 1, (
            f"«{name}» steht {quelle.count(f'def {name}(')}x in tests/ — umbenannt oder entfernt?"
        )


def test_die_vorsorglichen_gates_sind_gezaehlt() -> None:
    """Die Zahl der Gates mit Stichtag, die der Absatz nicht namentlich nennt.

    Der Satz behauptet, ausser den drei roten haetten genau zwei weitere
    denselben Stichtag bekommen. Gezaehlt wird am Syntaxbaum dieser Datei.
    Kommt ein Gate dazu oder faellt eines weg, ist die Zahl im Text falsch —
    und das soll auffallen, bevor sie jemand als Messung liest.
    """
    vor = _genau_einer(_VORSORGE, "Der Satz zu den vorsorglich nachgezogenen Gates")
    genannt = {z["Test"].strip("`") for z in _tabelle(_STICHTAG, praefix="`")}

    mit_stichtag = _ruft_stichtag_auf()
    assert mit_stichtag, "Kein Gate ruft `_bis` auf — dann rechnet keines gegen einen Stichtag."

    weitere = mit_stichtag - genannt
    assert _ZAHLWORT[len(weitere)] == vor["zahl"].lower(), (
        f"{len(weitere)} Gates mit Stichtag stehen nicht in der Tabelle "
        f"({sorted(weitere)}), der Satz sagt «{vor['zahl']}»."
    )


# ----------------------------------------------------------------------------
# Der Lauf auf #118 (17.12.2026)
#
# Drei Dinge daran sind pruefbar, und alle drei haengen an Zahlen, die anderswo
# in der Datei schon stehen: die beiden zurueckgenommenen Grenzen, die Liste
# der Laeufe mit Merge vor dem Lauf-Start, und die mitgelesene Abfolge. Die
# Abfolge ist die einzige Tabelle des Abschnitts, deren Zeilen keine PR
# nennen — sie wird mit dem Praefix «0» gelesen.
# ----------------------------------------------------------------------------

_LIVE = ("Zeitpunkt (UTC)", "was")

_ZURUECKGENOMMEN = re.compile(
    r"\*\*Erlaubt hat die Zeile keine Regel, und das ist der Punkt\.\*\* Die obere "
    r"Eintragungsgrenze von (?P<oben>\d+ min \d+ s) stammt vom (?P<datum>[\d.]+), "
    r"und der Absatz vom [\d.]+ hat sie samt der unteren von (?P<unten>\d+) s "
    r"wieder zurückgenommen.*?auf (?P<dauer>\d+ min \d+ s) zu setzen wäre dieselbe "
    r"Figur"
)

_VOR_DEM_START = re.compile(
    r"Auf (?P<prs>#\d+(?:,? (?:und )?#\d+)*) lag der Merge sogar vor dem \*Start\* "
    r"des Laufs — (?P<zahlen>[^:]+?) Sekunden:"
)

_MITGELESEN = re.compile(
    r"Während des Laufs führt die Statustabelle den Start, hier (?P<start>[\d,]+) "
    r"Sekunden nach dem Merge — die (?P<te>\w+) Instanz von «der Merge lag vor dem "
    r"Start des Laufs»\. In der Liste oben steht sie als (?P<wort>\w+) Sekunden"
)


def _live_zeile(zeilen: list[dict[str, str]], anfang: str) -> dict[str, str]:
    """Die eine Zeile der Abfolge, deren Beschreibung so beginnt.

    Ueber den Anfang und nicht ueber ein Vorkommen: Die letzte Zeile nennt
    beide Reaktionen, ein Test auf «enthaelt 👀» traefe zwei.
    """
    treffer = [z for z in zeilen if z["was"].startswith(anfang)]
    assert len(treffer) == 1, (
        f"«{anfang}» beginnt {len(treffer)} Zeilen der Abfolge, erwartet war eine."
    )
    return treffer[0]


def test_die_zurueckgenommenen_grenzen_sind_die_des_absatzes() -> None:
    """Die beiden zitierten Grenzen gegen den Absatz, aus dem sie stammen.

    Der Absatz zu #118 nennt sie, um zu sagen, dass keine von beiden mehr
    gilt. Stimmen sie nicht mit dem #113-Absatz ueberein, behauptet er etwas
    ueber eine Regel, die so nie dastand — dieselbe Falle wie die gewanderte
    ruff-Version in Teil 2.
    """
    fund = _genau_einer(_ZURUECKGENOMMEN, "Der Satz zu den zurueckgenommenen Grenzen")
    regel = _genau_einer(_NEUE_REGEL, "Die Eintragungsregel vom 14.12.")
    grenzen = _genau_einer(_NEUE_GRENZEN, "Der Satz zu Tabelle und Gemessenem")
    dauern = [_dauer_sek(z["Dauer"]) for z in _tabelle(_LAUFZEIT)]

    assert fund["oben"] == regel["oben"], (
        f"Der Absatz nennt {fund['oben']} als obere Grenze, gezogen war {regel['oben']}."
    )
    assert int(fund["unten"]) == int(regel["unten"]), (
        f"Der Absatz nennt {fund['unten']} s als untere Grenze, gezogen waren {regel['unten']} s."
    )
    assert grenzen["datum"].startswith(fund["datum"]), (
        f"Der Absatz datiert die Grenze auf {fund['datum']}, gezogen wurde sie "
        f"am {grenzen['datum']}."
    )
    assert _dauer_sek(fund["dauer"]) == max(dauern), (
        f"Nachgezogen wuerde laut Absatz auf {fund['dauer']}, der laengste Lauf "
        f"der Tabelle dauert {_dauer_text(max(dauern))}."
    )


def test_die_liste_vor_dem_lauf_start_zaehlt_durch() -> None:
    """Jeder genannte Lauf braucht eine Zahl, und jede Zahl einen Lauf.

    Wer eine PR anfuegt und die Sekundenliste stehen laesst, hinterlaesst
    genau den stillen Fehler, gegen den dieser Modul geschrieben ist. Dass
    jede genannte PR auch in der Merge-Tabelle steht, haelt die Behauptung an
    den Zahlen, aus denen sie stammt.
    """
    fund = _genau_einer(_VOR_DEM_START, "Der Satz zu den Laeufen vor dem Lauf-Start")
    prs = re.findall(r"#\d+", fund["prs"])
    zahlen = [w for w in re.split(r",| und ", fund["zahlen"]) if w.strip()]

    assert len(prs) == len(set(prs)), f"Doppelte PR in der Liste: {prs}"
    assert len(prs) == len(zahlen), (
        f"{len(prs)} Laeufe, aber {len(zahlen)} Zahlen: {prs} / {zahlen}"
    )
    in_tabelle = {z["PR"] for z in _tabelle(_MERGE)}
    fehlen = [pr for pr in prs if pr not in in_tabelle]
    assert not fehlen, (
        f"{fehlen} stehen nicht in der Merge-Tabelle, obwohl der Satz ihren "
        "Merge-Zeitpunkt behauptet."
    )


def test_die_mitgelesene_abfolge_haengt_an_den_tabellen() -> None:
    """Die Abfolge gegen die beiden Tabellen und gegen den Absatz daneben.

    Sie ist von Hand aus vier Quellen zusammengetragen — Statustabelle,
    Kommentar, Reaktionen, `merged_at`. Drei ihrer acht Zeilen stehen
    anderswo in der Datei noch einmal, und genau die werden hier gehalten.
    Dazu die Reihenfolge der beiden Reaktionen: Steht das 👍 vor dem Urteil,
    ist die halbe Beobachtung hinfaellig.
    """
    fund = _genau_einer(_MITGELESEN, "Der Satz zur mitgelesenen Abfolge")
    vor_start = _genau_einer(_VOR_DEM_START, "Der Satz zu den Laeufen vor dem Start")
    zeilen = _tabelle(_LIVE, praefix="0")
    pr = re.findall(r"#\d+", vor_start["prs"])[-1]

    laufzeit = [z for z in _tabelle(_LAUFZEIT) if z["PR"] == pr]
    merge = [z for z in _tabelle(_MERGE) if z["PR"] == pr]
    assert laufzeit and merge, f"{pr} fehlt in einer der beiden Tabellen."

    assert _live_zeile(zeilen, "Merge")["Zeitpunkt (UTC)"] == merge[0]["Merge"], (
        "Der Merge-Zeitpunkt der Abfolge weicht von der Merge-Tabelle ab."
    )
    kommentar = _live_zeile(zeilen, "Statuskommentar erscheint")
    assert kommentar["Zeitpunkt (UTC)"] == laufzeit[0]["Start (UTC)"], (
        "Das Erscheinen des Kommentars weicht von der Laufzeit-Tabelle ab."
    )
    ende = _live_zeile(zeilen, "`updated_at`")
    assert ende["Zeitpunkt (UTC)"] == laufzeit[0]["Ende (UTC)"], (
        "Das Ende der Abfolge weicht von der Laufzeit-Tabelle ab."
    )

    start = _live_zeile(zeilen, "Lauf-Start")
    abstand = _sek_genau(start["Zeitpunkt (UTC)"]) - _sek_genau(merge[0]["Merge"])
    assert f"{abstand:.1f}".replace(".", ",") == fund["start"], (
        f"Zwischen Merge und Lauf-Start liegen {abstand:.2f} s, der Satz sagt {fund['start']} s."
    )
    assert _ZAHL_ZU_WORT[fund["wort"]] == round(abstand), (
        f"Gerundet sind das {round(abstand)} s, der Satz sagt «{fund['wort']}»."
    )
    assert _ORDNUNGSZAHL[len(re.findall(r"#\d+", vor_start["prs"]))] == fund["te"], (
        f"Der Satz nennt die «{fund['te']}» Instanz, die Liste fuehrt "
        f"{len(re.findall(r'#..', vor_start['prs']))} Laeufe."
    )

    reihe = [z["was"] for z in zeilen]
    augen = next(i for i, w in enumerate(reihe) if w.startswith("👀"))
    fertig = next(i for i, w in enumerate(reihe) if w.startswith("«Completed»"))
    daumen = next(i for i, w in enumerate(reihe) if w.startswith("👍"))
    assert augen < fertig < daumen, (
        f"Die Abfolge steht in der Reihenfolge 👀 {augen}, Completed {fertig}, "
        f"👍 {daumen} — damit traegt sie den About-Text nicht."
    )


# ----------------------------------------------------------------------------
# Der stumme Lauf auf #119 (17.12.2026)
#
# Der erste Lauf, der auf «Completed» stand und beide Bestaetigungen schuldig
# blieb — Marker auf `null`, kein 👍. Pruefbar ist daran nicht, warum; pruefbar
# ist, dass die Zahlen des Absatzes die der Tabellen sind.
#
# Dazu ein Satz, der bis heute ungehalten war: «zwischen zwei und X Sekunden»
# im Absatz zu den zwei Formen. Er beschreibt Minimum und Maximum der
# Merge-Tabelle, und beide sind mit #119 gewandert.
# ----------------------------------------------------------------------------

_SPANNEN_SATZ = re.compile(
    r"In den anderen (?P<zahl>\w+) Fällen war der Kommentar zum Merge-Zeitpunkt "
    r"noch gar nicht da — (?P<prs>#\d+(?:,? (?:und )?#\d+)*) fehlten ihm zwischen "
    r"(?P<von>\w+) und (?P<bis>\w+) Sekunden\."
)

_STUMM = re.compile(
    r"\*\*Und ein Lauf hat zum ersten Mal gar nichts gesagt: (?P<pr>#\d+)\.\*\* Am "
    r"[\d.]+, gut eine Stunde nach (?P<vorher>#\d+), lief Codex auf demselben Weg — "
    r"«ready» (?P<ready>\d\d:\d\d:\d\d), Merge (?P<merge>\d\d:\d\d:\d\d), "
    r"Statuskommentar (?P<kommentar>\d\d:\d\d:\d\d), Urteil (?P<urteil>\d\d:\d\d:\d\d)"
)

_SPRUNG = re.compile(
    r"\*\*Und die Spanne ist auf (?P<spanne>\d+) Sekunden gesprungen\.\*\* Merge "
    r"(?P<merge>\d\d:\d\d:\d\d), Kommentar (?P<kommentar>\d\d:\d\d:\d\d): mehr als "
    r"das Doppelte des bisherigen Höchstwerts von (?P<alt>\d+) s auf (?P<alt_pr>#\d+)"
    r".*?Von «ready» bis zum Kommentar waren es (?P<ready_ab>\d+) Sekunden"
)

_DRAUSSEN = re.compile(
    r"\*\*Die Laufzeit bleibt draussen\.\*\* (?P<sek>\d+) s, mitten im Gemessenen"
)

_ACHTZEHN = re.compile(r"\| die (?P<zahl>\d+) befundlosen Läufe \| ja, 2–3 s")

_SIGNAL_SPALTE = "auf #119"


def test_die_spanne_im_satz_ist_die_der_tabelle() -> None:
    """«zwischen zwei und X Sekunden» gegen Minimum und Maximum der Tabelle.

    Der Satz zaehlt ausserdem die Laeufe auf, deren Kommentar beim Merge noch
    nicht da war — das sind alle ausser dem einen, der als andere Form
    beschrieben ist. Fehlt dort eine PR, behauptet der Satz eine Spanne ueber
    einer Menge, die er nicht nennt.
    """
    fund = _genau_einer(_SPANNEN_SATZ, "Der Satz zu den zwei Formen")
    prs = re.findall(r"#\d+", fund["prs"])
    von, bis = _spanne_merge_bis_kommentar()

    assert _ZAHL_ZU_WORT[fund["zahl"]] == len(prs), (
        f"Der Satz sagt «{fund['zahl']}» Fälle und zählt {len(prs)} PR auf."
    )
    assert _ZAHL_ZU_WORT[fund["von"]] == von, (
        f"Kleinster Abstand der Tabelle: {von} s, der Satz sagt «{fund['von']}»."
    )
    assert _ZAHL_ZU_WORT[fund["bis"]] == bis, (
        f"Grösster Abstand der Tabelle: {bis} s, der Satz sagt «{fund['bis']}»."
    )

    nachher = {
        z["PR"] for z in _tabelle(_MERGE) if _sek(z["Kommentar erscheint"]) > _sek(z["Merge"])
    }
    assert set(prs) == nachher, (
        f"Der Satz nennt {sorted(set(prs) - nachher)} zu viel und "
        f"{sorted(nachher - set(prs))} zu wenig."
    )


def test_der_stumme_lauf_rechnet_sich_auf() -> None:
    """Die vier Uhrzeiten des Absatzes gegen die Merge-Tabelle.

    Steht dort eine andere Sekunde, behauptet der Absatz eine Spanne, die die
    Tabelle nicht trägt — der Fehler, gegen den dieses Modul geschrieben ist.
    """
    fund = _genau_einer(_STUMM, "Der Absatz zum stummen Lauf")
    zeile = [z for z in _tabelle(_MERGE) if z["PR"] == fund["pr"]]
    assert zeile, f"{fund['pr']} fehlt in der Merge-Tabelle."

    assert zeile[0]["Merge"] == fund["merge"], (
        f"Tabelle: Merge {zeile[0]['Merge']}, Absatz: {fund['merge']}."
    )
    assert zeile[0]["Kommentar erscheint"] == fund["kommentar"], (
        f"Tabelle: Kommentar {zeile[0]['Kommentar erscheint']}, Absatz: {fund['kommentar']}."
    )
    assert zeile[0]["Urteil steht"] == fund["urteil"], (
        f"Tabelle: Urteil {zeile[0]['Urteil steht']}, Absatz: {fund['urteil']}."
    )
    assert _sek(fund["ready"]) < _sek(fund["merge"]), (
        "Der Merge liegt nicht nach «ready» — dann ist der Ablauf ein anderer."
    )


def test_der_sprung_ist_wirklich_der_hoechstwert() -> None:
    """Die 35 s gegen die Tabelle, und der alte Höchstwert gegen den Rest.

    Zwei Behauptungen: dass der neue Abstand der grösste der Tabelle ist, und
    dass der genannte alte der grösste aller anderen Zeilen war. Faellt eine
    davon, ist der Lauf kein Eintragungsgrund.
    """
    sprung = _genau_einer(_SPRUNG, "Der Satz zum Sprung der Spanne")
    stumm = _genau_einer(_STUMM, "Der Absatz zum stummen Lauf")
    abstaende = {
        z["PR"]: _sek(z["Kommentar erscheint"]) - _sek(z["Merge"])
        for z in _tabelle(_MERGE)
        if _sek(z["Kommentar erscheint"]) > _sek(z["Merge"])
    }

    assert abstaende[stumm["pr"]] == int(sprung["spanne"]), (
        f"{stumm['pr']} hat {abstaende[stumm['pr']]} s, der Satz sagt {sprung['spanne']} s."
    )
    assert abstaende[stumm["pr"]] == max(abstaende.values()), (
        f"{stumm['pr']} ist mit {abstaende[stumm['pr']]} s nicht der grösste Abstand der Tabelle."
    )

    ohne = {pr: s for pr, s in abstaende.items() if pr != stumm["pr"]}
    vorher = max(ohne, key=lambda pr: ohne[pr])
    assert vorher == sprung["alt_pr"] and ohne[vorher] == int(sprung["alt"]), (
        f"Grösster Abstand davor: {vorher} mit {ohne[vorher]} s, der Satz nennt "
        f"{sprung['alt_pr']} mit {sprung['alt']} s."
    )
    assert int(sprung["spanne"]) > 2 * int(sprung["alt"]), (
        f"{sprung['spanne']} s sind nicht mehr als das Doppelte von {sprung['alt']} s."
    )
    assert _sek(sprung["kommentar"]) - _sek(stumm["ready"]) == int(sprung["ready_ab"]), (
        f"Von «ready» bis Kommentar sind es "
        f"{_sek(sprung['kommentar']) - _sek(stumm['ready'])} s, der Satz sagt "
        f"{sprung['ready_ab']} s."
    )


def test_die_laufzeit_des_stummen_laufs_bleibt_draussen() -> None:
    """Die Begruendung dafuer, die Laufzeit nicht einzutragen.

    Sie muss die Differenz der beiden Uhrzeiten sein, sie muss zwischen dem
    kleinsten und dem groessten Wert der Laufzeit-Tabelle liegen, und der Lauf
    darf dort nicht stehen. Liegt sie ausserhalb, waere «mitten im Gemessenen»
    falsch — und dann gehoerte die Zeile hinein.
    """
    fund = _genau_einer(_DRAUSSEN, "Der Satz zur draussen bleibenden Laufzeit")
    stumm = _genau_einer(_STUMM, "Der Absatz zum stummen Lauf")
    dauern = [_dauer_sek(z["Dauer"]) for z in _tabelle(_LAUFZEIT)]

    gerechnet = _sek(stumm["urteil"]) - _sek(stumm["kommentar"])
    assert gerechnet == int(fund["sek"]), (
        f"{stumm['kommentar']} bis {stumm['urteil']} sind {gerechnet} s, der "
        f"Satz sagt {fund['sek']} s."
    )
    assert min(dauern) < gerechnet < max(dauern), (
        f"{gerechnet} s liegen nicht zwischen {min(dauern)} s und {max(dauern)} s "
        "— dann ist «mitten im Gemessenen» falsch."
    )
    assert stumm["pr"] not in {z["PR"] for z in _tabelle(_LAUFZEIT)}, (
        f"{stumm['pr']} steht in der Laufzeit-Tabelle, obwohl der Absatz sagt, "
        "die Laufzeit bleibe draussen."
    )


def test_die_zwei_stummen_signale_haengen_an_der_daumen_tabelle() -> None:
    """Die Signal-Tabelle gegen die Zahl aus dem Absatz zum 👍.

    Der Kopf der neuen Tabelle wird aus jener Zahl gebaut: Gehen die beiden
    auseinander, ist die Tabelle gar nicht zu finden, und der Test sagt es.
    Gehalten wird ausserdem, welche zwei Signale als stumm gelten — stünde dort
    «Completed» oder `get_reviews`, widerspraeche der Absatz sich selbst.

    `praefix` nimmt hier ein Tupel: Die erste Spalte traegt vier verschiedene
    Beschriftungen und nicht wie sonst eine PR-Raute.
    """
    achtzehn = _genau_einer(_ACHTZEHN, "Die Zeile zu den befundlosen Läufen")
    kopf = ("Signal", f"bei den {achtzehn['zahl']} gemessenen sauberen Läufen", _SIGNAL_SPALTE)
    zeilen = _tabelle(kopf, praefix=("Marker", "👍", "Statustabelle", "`get_reviews`"))

    assert len(zeilen) == 4, f"Die Signal-Tabelle führt {len(zeilen)} Zeilen statt vier."
    stumm = [z["Signal"] for z in zeilen if z[_SIGNAL_SPALTE].startswith("**")]
    assert len(stumm) == 2, f"Hervorgehoben sind {len(stumm)} Signale statt zwei: {stumm}"
    assert any("has_any_findings" in s for s in stumm), (
        f"Der Marker steht nicht unter den stummen Signalen: {stumm}"
    )
    assert any("👍" in s for s in stumm), f"Das 👍 steht nicht unter den stummen Signalen: {stumm}"
    gleich = [z["Signal"] for z in zeilen if z[_SIGNAL_SPALTE] == z[kopf[1]]]
    assert len(gleich) == 2, f"Unverändert sind {len(gleich)} Signale statt zwei: {gleich}"


_ANDERE = re.compile(
    r"Für die anderen (?P<zahl>\w+) ist \*\*nicht\*\* bekannt, ob es etwas zu "
    r"finden gab; (?P<befundlos>\w+) blieben befundlos, und (?P<stumm>#\d+) hat es "
    r"nicht gesagt"
)

_MIT_BEFUND = re.compile(
    r"Befunde gab es bisher auf (?P<prs>#\d+(?:,? (?:und )?#\d+)*), und beide kamen "
    r"nach dem Merge\."
)


def test_die_unbekannten_gehen_gegen_die_merge_tabelle_auf() -> None:
    """«Für die anderen zwölf» gegen Tabelle minus die Läufe mit Befund.

    Zwei Zahlen in einem Satz, beide lebend: wie viele Läufe nichts darüber
    sagen, ob es etwas zu finden gab, und wie viele davon es wenigstens
    ausdrücklich verneint haben. Mit #119 fallen die beiden erstmals
    auseinander — bleibt der Satz stehen, behauptet er eine Bestätigung, die
    dieser Lauf nicht gegeben hat.
    """
    fund = _genau_einer(_ANDERE, "Der Satz zu den Läufen ohne Auskunft")
    befund = _genau_einer(_MIT_BEFUND, "Der Satz zu den Läufen mit Befund")
    stumm = _genau_einer(_STUMM, "Der Absatz zum stummen Lauf")
    mit_befund = re.findall(r"#\d+", befund["prs"])

    assert len(mit_befund) == 2, f"Der Satz nennt {len(mit_befund)} Läufe mit Befund: {mit_befund}"
    offen = len(_tabelle(_MERGE)) - len(mit_befund)
    assert _ZAHL_ZU_WORT[fund["zahl"]] == offen, (
        f"Die Merge-Tabelle führt {len(_tabelle(_MERGE))} Zeilen, davon "
        f"{len(mit_befund)} mit Befund — bleiben {offen}, der Satz sagt "
        f"«{fund['zahl']}»."
    )
    assert _ZAHL_ZU_WORT[fund["befundlos"]] == offen - 1, (
        f"Von {offen} Läufen ohne Auskunft hat einer nichts gesagt, bleiben "
        f"{offen - 1} befundlose; der Satz sagt «{fund['befundlos']}»."
    )
    assert fund["stumm"] == stumm["pr"], (
        f"Der Satz nennt {fund['stumm']} als den stummen Lauf, der Absatz am Ende "
        f"handelt von {stumm['pr']}."
    )
