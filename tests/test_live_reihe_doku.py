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

Dazu kommt seit dem 25.12.2026 die Nachmessung desselben Verzugs. Sie bringt
eine zweite Tabelle mit, und ihre Sätze sind aus deren Zeilen gerechnet: die
Zahl der Läufe, die Zahl der roten, die Streuung, und dass keiner im Band des
Absatzes darüber liegt. Der Ausfalltag ist ebenfalls eine Rechnung und keine
Behauptung — aus dem cron und dem Höchstwert der zitierten Spanne muss die
genannte Startzeit folgen.

WAS HIER NICHT GEPRUEFT WIRD
----------------------------
Ob die Quelle heute noch so antwortet, und ob die Läufe wirklich diese Zahlen
hatten. Das sind Aufzeichnungen vom 11. bis 25.12.2026; sie sollen sich nicht
mehr ändern. Geprüft wird, dass die Tabellen sich nicht selbst widersprechen
und dass die genannten Tests und die zitierte Kadenz noch existieren.

Vor allem wird NICHT gegen die heutige API gerechnet. Die Spanne vom 16.12. und
die Tabelle vom 25.12. sind datierte Sätze; ein Gate, das sie gegen den
gegenwärtigen Stand der Läufe hielte, verlangte genau die Änderung, vor der der
Absatz «zwei Arten von Zahl» in `CLAUDE.md` warnt.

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

# Die Nachmessung vom 25.12.2026: eine Zeile je cron-Tag.
_NACHMESSUNG = re.compile(
    r"^\| (?P<tag>\d\d\.\d\d\.) \| (?P<start>\d\d:\d\d:\d\d) \| "
    r"(?P<verzug>\d+,\d+) h \| (?P<lauf>rot|grün) \|$",
    re.M,
)
_BAND = re.compile(r"im Band von (?P<unten>\w+) bis (?P<oben>\w+) Stunden")
_STREUUNG = re.compile(r"Streuung beträgt (?P<neu>\d+,\d+) Stunden gegen (?P<alt>\d+,\d+) Stunden")
_ROTE = re.compile(r"damit niemand\s+die (?P<wort>\w+) roten Läufe")
_AUSFALL = re.compile(
    r"Der cron vom (?P<crontag>\d+\.\d+\.) hat gefeuert; sein Lauf startete am "
    r"(?P<starttag>\d+\.\d+\.) um (?P<startzeit>\d\d:\d\d) UTC"
)
_RUECKWAERTS = re.compile(r"ergibt er \*\*−(?P<wert>\d+,\d+)\*\*\s+Stunden")
_DISPATCH = re.compile(
    r"angefordert um\s+(?P<ab>\d\d:\d\d:\d\d) UTC, angelegt um (?P<an>\d\d:\d\d:\d\d) — "
    r"(?P<wort>\w+) Sekunde"
)

# Zahlwoerter, die die Prosa dieses Abschnitts verwendet. Ein Wort, das hier
# fehlt, laesst den zugehoerigen Test fallen, statt still uebersprungen zu
# werden — ein Erkenner, der nichts trifft, sieht sonst aus wie ein Treffer.
_WORTZAHL = {
    "eine": 1,
    "sechs": 6,
    "neun": 9,
    "sechzehn": 16,
}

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


def _nachmessung() -> list[dict[str, str]]:
    """Die Zeilen der Nachmessung, mit Kontrolle vor der Messung."""
    zeilen = [m.groupdict() for m in _NACHMESSUNG.finditer(_md())]
    assert zeilen, "der Erkenner findet keine Zeile der Nachmessung"
    return zeilen


def _stunden(wert: str) -> float:
    return float(wert.replace(",", "."))


def _wortzahl(wort: str) -> int:
    assert wort in _WORTZAHL, f"Zahlwort {wort!r} steht nicht in _WORTZAHL"
    return _WORTZAHL[wort]


def test_die_nachmessung_zaehlt_so_viele_laeufe_wie_der_satz_sagt() -> None:
    """Kontrolle vor der Messung, und die Zahl kommt aus der Prosa."""
    zeilen = _nachmessung()
    treffer = re.search(r"Keiner dieser (?P<wort>\w+) Läufe liegt", _einzeilig())
    assert treffer, "der Satz zur Zahl der nachgemessenen Läufe fehlt"
    assert len(zeilen) == _wortzahl(treffer["wort"]), (
        f"die Tabelle führt {len(zeilen)} Läufe, der Satz nennt {treffer['wort']}"
    )


def test_kein_nachgemessener_lauf_liegt_im_genannten_band() -> None:
    """Das Band wird aus der Prosa gelesen, nicht hier wiederholt."""
    band = _BAND.search(_einzeilig())
    assert band, "der Satz nennt kein Band mehr"
    unten, oben = _wortzahl(band["unten"]), _wortzahl(band["oben"])
    assert unten < oben, f"das Band {unten}–{oben} ist verkehrt herum"
    drin = [z for z in _nachmessung() if unten <= _stunden(z["verzug"]) <= oben]
    assert not drin, (
        f"{len(drin)} nachgemessene Läufe liegen doch im Band {unten}–{oben} h: "
        f"{[z['tag'] for z in drin]}"
    )


def test_die_streuung_stimmt_mit_der_tabelle_und_mit_dem_zitat() -> None:
    """Beide Streuungen sind gerechnet: die neue aus der Tabelle, die alte aus
    der datierten Spanne des Absatzes darüber."""
    einzeilig = _einzeilig()
    streuung = _STREUUNG.search(einzeilig)
    spanne = _SPANNE.search(einzeilig)
    assert streuung and spanne, "Streuung oder zitierte Spanne fehlen"
    werte = [_stunden(z["verzug"]) for z in _nachmessung()]
    assert abs((max(werte) - min(werte)) - _stunden(streuung["neu"])) < 0.05, (
        f"die Tabelle streut um {max(werte) - min(werte):.1f} h, der Satz nennt {streuung['neu']} h"
    )
    alt = _stunden(spanne["max"]) - _stunden(spanne["min"])
    assert abs(alt - _stunden(streuung["alt"])) < 0.05, (
        f"aus {spanne['min']}–{spanne['max']} h folgt {alt:.1f} h, "
        f"der Satz nennt {streuung['alt']} h"
    )


def test_die_zahl_der_roten_laeufe_stimmt_mit_der_tabelle() -> None:
    treffer = _ROTE.search(_einzeilig())
    assert treffer, "der Satz zu den roten Läufen fehlt"
    rote = [z for z in _nachmessung() if z["lauf"] == "rot"]
    assert len(rote) == _wortzahl(treffer["wort"]), (
        f"die Tabelle führt {len(rote)} rote Läufe, der Satz nennt {treffer['wort']}"
    )


def test_der_ausfalltag_folgt_aus_dem_hoechstwert() -> None:
    """Der Befund ist eine Rechnung und keine Behauptung.

    Aus dem cron 03:17 des genannten Tages plus dem Höchstwert der zitierten
    Spanne muss die genannte Startzeit folgen — und aus derselben Startzeit
    gegen den cron ihres *eigenen* Kalendertags der genannte negative Wert.
    Fällt eines von beidem, stimmt die Zuordnung nicht, von der der Absatz
    lebt.
    """
    einzeilig = _einzeilig()
    ausfall = _AUSFALL.search(einzeilig)
    rueck = _RUECKWAERTS.search(einzeilig)
    spanne = _SPANNE.search(einzeilig)
    assert ausfall and rueck and spanne, "der Absatz nennt die Stücke nicht mehr"

    cron_min = 3 * 60 + 17
    start_std, start_min = (int(x) for x in ausfall["startzeit"].split(":"))
    start_am_folgetag = 24 * 60 + start_std * 60 + start_min

    # 23,2 h ist auf 0,1 h gerundet, also auf +/- 3 Minuten genau.
    erwartet = (start_am_folgetag - cron_min) / 60
    assert abs(erwartet - _stunden(spanne["max"])) <= 0.05, (
        f"aus 03:17 und {ausfall['startzeit']} am Folgetag folgen {erwartet:.2f} h, "
        f"der Absatz nennt {spanne['max']} h"
    )
    eigener_tag = (start_am_folgetag - 24 * 60 - cron_min) / 60
    assert abs(abs(eigener_tag) - _stunden(rueck["wert"])) <= 0.05, (
        f"gegen den eigenen Kalendertag ergibt {ausfall['startzeit']} "
        f"{eigener_tag:.2f} h, der Absatz nennt −{rueck['wert']} h"
    )
    assert eigener_tag < 0, "der Rückwärtswert ist nicht negativ — dann trägt er nicht"

    # Und die beiden Tage müssen aufeinanderfolgen, sonst ist «einen Tag
    # später» eine andere Behauptung als die Rechnung.
    tag = lambda s: int(s.split(".")[0])  # noqa: E731
    assert tag(ausfall["starttag"]) == tag(ausfall["crontag"]) + 1, (
        f"{ausfall['crontag']} und {ausfall['starttag']} folgen nicht aufeinander"
    )


def test_die_dispatch_sekunde_geht_auf() -> None:
    treffer = _DISPATCH.search(_einzeilig())
    assert treffer, "der Satz zum dispatch-Lauf nennt keine zwei Zeitpunkte mehr"
    sek = lambda s: sum(  # noqa: E731
        int(t) * f for t, f in zip(s.split(":"), (3600, 60, 1))
    )
    gemessen = sek(treffer["an"]) - sek(treffer["ab"])
    assert gemessen == _wortzahl(treffer["wort"]), (
        f"zwischen {treffer['ab']} und {treffer['an']} liegen {gemessen} s, "
        f"der Satz nennt {treffer['wort']}"
    )


def test_die_beiden_spannen_muster_treffen_genau_einmal() -> None:
    """Ein `search` nimmt den ersten Treffer — bei zweien misst es die Stelle.

    `test_der_verzug_liegt_innerhalb_der_genannten_spanne` rechnet gegen den
    ERSTEN Treffer von `_SPANNE` und `_ANSTIEG`. Kommt ein zweiter dazu, liest
    es weiter den alten und bestätigt ihn, während die neue Stelle ungeprüft
    bleibt. Das ist der Handgriff «die Nadel im Heuhaufen zählen» aus Teil 1,
    hier vorsorglich und nicht nach dem Schaden.
    """
    einzeilig = _einzeilig()
    for name, muster in (("_SPANNE", _SPANNE), ("_ANSTIEG", _ANSTIEG)):
        anzahl = len(muster.findall(einzeilig))
        assert anzahl == 1, f"{name} trifft {anzahl}-mal in CLAUDE.md, nicht einmal"
