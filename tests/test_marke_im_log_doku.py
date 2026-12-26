"""Der Marken-Befund vom 25.12.2026, am Job-Log gemessen.

CLAUDE.md behauptet in Teil 1, die Marke `QUELLE-AUS` sei im Job-Log eines
Live-Laufs nicht zu finden: einmal in zwei Haelften geschnitten, achtzehnmal
gar nicht da. Das ist keine Erinnerung — die neunzehn `SKIPPED`-Zeilen des
Laufs 51772263008 stehen hier wortgetreu, und jede Zahl des Absatzes wird aus
ihnen gerechnet.

WARUM DAS NOETIG IST
--------------------
Die Suche fand null Treffer, waehrend fuenfzehn Tests sich mit genau dieser
Marke uebersprungen hatten. Null Treffer lesen sich als «keine stumme Quelle»
und damit als das Gegenteil dessen, was im Lauf geschah. Es ist die Richtung
vom 21.12.2026 umgedreht: Dort traf ein Muster den eigenen Quelltext und
belegte einen Zweig, der nicht gelaufen war.

WAS HIER NICHT GEPRUEFT WIRD
----------------------------
Wodurch die verschluckten Zeichen verschwinden. Im Log steht kein CR-Byte, die
Mechanik ist ihm nicht anzusehen, und dieser Test stellt sie deshalb auch nicht
nach — er haelt nur fest, was im Log steht. Ebenso wenig geprueft ist, ob jeder
Lauf mit Uebersprungenen so aussieht; die Tabelle der drei Laeufe steht als
datierte Messung in der Datei und wird hier gegen sich selbst gerechnet, nicht
gegen die heutige API.

Die Mitgliedschafts-Zusicherungen unten sind gezaehlt und nicht bloss gesucht
(`test_jedes_genannte_stueck_steht_genau_einmal_im_absatz`) — der Absatz zur
Bauart der Gegenprobe vom 21.12.2026 verlangt das, und er sagt voraus, der
naechste Absatz bringe solche Zusicherungen womoeglich mit. Er tut es.
"""

from __future__ import annotations

import pathlib
import re

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_CLAUDE_MD = _ROOT / "CLAUDE.md"
_LIVE_YML = _ROOT / ".github" / "workflows" / "live.yml"
_CLASSIFY = _ROOT / "scripts" / "classify_live_run.py"

# Die Marke, wie `classify_live_run.py` sie setzt.
_MARKE = "QUELLE-AUS"

# Der Zeitstempel, den der Runner jeder Zeile voranstellt.
_PRAEFIX = re.compile(r"^\d{4}-\d\d-\d\dT[\d:.]+Z ")

# Zeilen 421-479 des Logs, wortgetreu.
_VERBOSE_BLOCK = [
    "2026-12-25T10:42:58.1235677Z tests/test_live.py::TestLiveAPI::test_die_basis_antwortet_direkt FAILED  [  3%]",
    "2026-12-25T10:43:22.9354240Z tests/test_live.py::TestLiveAPI::test_ckan_search_live SKIPPED (QUELLE-",
    "2026-12-25T10:43:22.9356251Z AUS: UpstreamUnreachableError: https://ckan.opendata.swiss/api/3/action/",
    "2026-12-25T10:43:22.9357268Z package_search?q=Arbeitslosigkeit+Kantone&rows=3&sort=score+desc%2C+meta",
    "2026-12-25T10:43:22.9358015Z data_modified+desc nach 4 Versuch(en) nicht erreichbar: HTTPStatusError:",
    "2026-12-25T10:43:22.9359100Z Server error '502 Bad Gateway' for url 'https://ckan.opendata.swiss/api/",
    "2026-12-25T10:43:22.9359760Z 3/action/package_search?q=Arbeitslosigkeit+Kantone&rows=3&sort=score+des",
    "2026-12-25T10:43:22.9360241Z c%2C+metadata_modified+desc'",
    "2026-12-25T10:43:22.9360550Z For more information check:",
    "2026-12-25T10:43:22.9366909Z https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/502)            [  7%]",
    "2026-12-25T10:43:47.9545625Z tests/test_live.py::TestLiveAPI::test_die_gepinnte_kennung_existiert_noch SKIPPED/3/action/package_show?id=13f60916-3df1-495a-9b30-4e9b1daea562",
    "2026-12-25T10:43:47.9546522Z nach 3 Versuch(en) nicht erreichbar: TimeoutError: keine Antwort innert",
    "2026-12-25T10:43:47.9557246Z 8.78 s)                                                                  [ 10%]",
    "2026-12-25T10:44:12.8536116Z tests/test_live.py::TestLiveAPI::test_die_deutsche_mappe_liegt_noch_im_datensatz SKIPPED/3/action/package_show?id=13f60916-3df1-495a-9b30-",
    "2026-12-25T10:44:12.8537499Z 4e9b1daea562 nach 4 Versuch(en) nicht erreichbar: TimeoutError: keine",
    "2026-12-25T10:44:12.8547546Z Antwort innert 10 s)                                                     [ 14%]",
    "2026-12-25T10:44:37.8634882Z tests/test_live.py::TestLiveAPI::test_die_gepinnten_kantone_existieren_noch[FR] SKIPPED/3/action/package_show?id=2be419d8-0dc5-4881-8e93-",
    "2026-12-25T10:44:37.8636013Z 963d5a5cc772 nach 4 Versuch(en) nicht erreichbar: TimeoutError: keine",
    "2026-12-25T10:44:37.8995381Z Antwort innert 0.0124 s)                                                 [ 17%]",
    "2026-12-25T10:44:50.5848585Z tests/test_live.py::TestLiveAPI::test_die_gepinnten_kantone_existieren_noch[TG] SKIPPED/3/action/package_show?id=63525843-bf53-493c-95fe-",
    "2026-12-25T10:44:50.5849687Z dae411ef96dd nach 4 Versuch(en) nicht erreichbar: HTTPStatusError:",
    "2026-12-25T10:44:50.5850268Z Server error '502 Bad Gateway' for url 'https://ckan.opendata.swiss/api/",
    "2026-12-25T10:44:50.5850836Z 3/action/package_show?id=63525843-bf53-493c-95fe-dae411ef96dd'",
    "2026-12-25T10:44:50.5851233Z For more",
    "2026-12-25T10:44:50.5853877Z information check: https://developer.mozilla.org/en-",
    "2026-12-25T10:44:50.5862047Z US/docs/Web/HTTP/Status/502)                                             [ 21%]",
    "2026-12-25T10:45:06.8059385Z tests/test_live.py::TestLiveAPI::test_die_gepinnten_kantone_existieren_noch[ZG] SKIPPED/3/action/package_show?id=c336a3e1-4b8a-4e3b-af19-",
    "2026-12-25T10:45:06.8060795Z 0df3ffe60d99 nach 4 Versuch(en) nicht erreichbar: HTTPStatusError:",
    "2026-12-25T10:45:06.8061655Z Server error '502 Bad Gateway' for url 'https://ckan.opendata.swiss/api/",
    "2026-12-25T10:45:06.8062319Z 3/action/package_show?id=c336a3e1-4b8a-4e3b-af19-0df3ffe60d99'",
    "2026-12-25T10:45:06.8062983Z For more",
    "2026-12-25T10:45:06.8063437Z information check: https://developer.mozilla.org/en-",
    "2026-12-25T10:45:06.8073002Z US/docs/Web/HTTP/Status/502)                                             [ 25%]",
    "2026-12-25T10:45:30.8816898Z tests/test_live.py::TestLiveAPI::test_zuerich_ist_weiterhin_zurueckgezogen[Kennung-f2b15a2d-8d3d-413d-8d0d-e21553e997e4] SKIPPED3/action/packa",
    "2026-12-25T10:45:30.8818092Z ge_show?id=f2b15a2d-8d3d-413d-8d0d-e21553e997e4 nach 4 Versuch(en) nicht",
    "2026-12-25T10:45:30.8826267Z erreichbar: TimeoutError: keine Antwort innert 10 s)                     [ 28%]",
    "2026-12-25T10:45:53.7375733Z tests/test_live.py::TestLiveAPI::test_zuerich_ist_weiterhin_zurueckgezogen[Slug-arbeitslose-anz] SKIPPED3/action/package_show?id=arbeitslose-anz",
    "2026-12-25T10:45:53.7377273Z nach 3 Versuch(en) nicht erreichbar: TimeoutError: keine Antwort innert",
    "2026-12-25T10:45:53.7385630Z 10 s)                                                                    [ 32%]",
    "2026-12-25T10:46:18.1768302Z tests/test_live.py::TestLiveAPI::test_jeder_kantonsadapter_liest_die_echte_antwort[FR] SKIPPED/3/action/package_show?id=2be419d8-0dc5-4881-8e93-",
    "2026-12-25T10:46:18.1769989Z 963d5a5cc772 nach 4 Versuch(en) nicht erreichbar: TimeoutError: keine",
    "2026-12-25T10:46:18.1780977Z Antwort innert 10 s)                                                     [ 35%]",
    "2026-12-25T10:46:43.1954318Z tests/test_live.py::TestLiveAPI::test_jeder_kantonsadapter_liest_die_echte_antwort[TG] SKIPPED/3/action/package_show?id=63525843-bf53-493c-95fe-",
    "2026-12-25T10:46:43.1955793Z dae411ef96dd nach 3 Versuch(en) nicht erreichbar: TimeoutError: keine",
    "2026-12-25T10:46:43.1966030Z Antwort innert 8.77 s)                                                   [ 39%]",
    "2026-12-25T10:47:08.2113305Z tests/test_live.py::TestLiveAPI::test_jeder_kantonsadapter_liest_die_echte_antwort[ZG] SKIPPED/3/action/package_show?id=c336a3e1-4b8a-4e3b-af19-",
    "2026-12-25T10:47:08.2114732Z 0df3ffe60d99 nach 3 Versuch(en) nicht erreichbar: TimeoutError: keine",
    "2026-12-25T10:47:08.2125881Z Antwort innert 8.7 s)                                                    [ 42%]",
    "2026-12-25T10:47:33.2220292Z tests/test_live.py::TestLiveAPI::test_zug_liefert_die_quoten_und_nicht_nur_die_anzahlen SKIPPED/3/action/package_show?id=c336a3e1-4b8a-4e3b-af19-",
    "2026-12-25T10:47:33.2221933Z 0df3ffe60d99 nach 4 Versuch(en) nicht erreichbar: TimeoutError: keine",
    "2026-12-25T10:47:33.2230913Z Antwort innert 0.172 s)                                                  [ 46%]",
    "2026-12-25T10:47:58.2332316Z tests/test_live.py::TestLiveAPI::test_die_jahresreihe_stimmt_noch_mit_der_quelle_ueberein SKIPPED/3/action/package_show?id=13f60916-3df1-495a-",
    "2026-12-25T10:47:58.2333884Z 9b30-4e9b1daea562 nach 3 Versuch(en) nicht erreichbar: TimeoutError:",
    "2026-12-25T10:47:58.2397818Z keine Antwort innert 0.00707 s)                                          [ 50%]",
    "2026-12-25T10:48:23.2503317Z tests/test_live.py::TestLiveAPI::test_das_jugendwerkzeug_liefert_echte_werte[TG] SKIPPED/3/action/package_show?id=63525843-bf53-493c-95fe-",
    "2026-12-25T10:48:23.2504860Z dae411ef96dd nach 3 Versuch(en) nicht erreichbar: TimeoutError: keine",
    "2026-12-25T10:48:23.2515796Z Antwort innert 0.893 s)                                                  [ 53%]",
    "2026-12-25T10:48:40.3190809Z tests/test_live.py::TestLiveAPI::test_das_jugendwerkzeug_liefert_echte_werte[ZG] SKIPPED/3/action/package_show?id=c336a3e1-4b8a-4e3b-af19-",
    "2026-12-25T10:48:40.3192249Z 0df3ffe60d99 nach 4 Versuch(en) nicht erreichbar: TimeoutError: keine",
]

# Zeilen 648-661 des Logs, wortgetreu.
_TAIL_BLOCK = [
    "2026-12-25T10:50:23.2735951Z   LIVE_TAIL: 0df3ffe60d99 nach 3 Versuch(en) nicht erreichbar: TimeoutError: keine",
    "Antwort innert 8.7 s)                                                    [ 42%]",
    "tests/test_live.py::TestLiveAPI::test_zug_liefert_die_quoten_und_nicht_nur_die_anzahlen SKIPPED/3/action/package_show?id=c336a3e1-4b8a-4e3b-af19-",
    "0df3ffe60d99 nach 4 Versuch(en) nicht erreichbar: TimeoutError: keine",
    "Antwort innert 0.172 s)                                                  [ 46%]",
    "tests/test_live.py::TestLiveAPI::test_die_jahresreihe_stimmt_noch_mit_der_quelle_ueberein SKIPPED/3/action/package_show?id=13f60916-3df1-495a-",
    "9b30-4e9b1daea562 nach 3 Versuch(en) nicht erreichbar: TimeoutError:",
    "keine Antwort innert 0.00707 s)                                          [ 50%]",
    "tests/test_live.py::TestLiveAPI::test_das_jugendwerkzeug_liefert_echte_werte[TG] SKIPPED/3/action/package_show?id=63525843-bf53-493c-95fe-",
    "dae411ef96dd nach 3 Versuch(en) nicht erreichbar: TimeoutError: keine",
    "Antwort innert 0.893 s)                                                  [ 53%]",
    "tests/test_live.py::TestLiveAPI::test_das_jugendwerkzeug_liefert_echte_werte[ZG] SKIPPED/3/action/package_show?id=c336a3e1-4b8a-4e3b-af19-",
    "0df3ffe60d99 nach 4 Versuch(en) nicht erreichbar: TimeoutError: keine",
    "Antwort innert 10 s)                                                     [ 57%]",
]

# Die Ergebniszeile desselben Laufs, Zeile 506 des Logs.
_ERGEBNISZEILE = "2026-12-25T10:50:22.8740090Z ===== 1 failed, 12 passed, 15 skipped, 459 deselected in 455.67s (0:07:35) ====="

# Die Stuecke, die der Absatz nennen muss. Jedes wird mit einem blossen
# `in rumpf` geprueft, und das traegt nur, solange es dort GENAU EINMAL steht.
_GENANNT = (
    "51772263008",
    "`test_die_basis_antwortet_direkt`",
    "HTTP 502",
    "`LIVE_TAIL`",
    "69'423",
    "`skipped/@message`",
)


# Wie viele Zeilen einen Zeitstempel tragen: (mit, gesamt).
# Die erste Zahl ist aus `_VERBOSE_BLOCK` nachzurechnen. Die zweite ist eine
# Zaehlung ueber den ganzen `github-script`-Gruppenblock des Laufs (Zeilen
# 527-689 des Logs) und steht hier als Messung, weil 163 wortgetreue Zeilen
# diesen Test zudecken wuerden. Sie wird gegen den Absatz gerechnet, nicht
# gegen die heutige API.
_AUSGABE_ZEITSTEMPEL = (59, 59)
_GRUPPE_ZEITSTEMPEL = (21, 163)


def rumpf_zahlen() -> str:
    """Der Absatzrumpf — eigener Name, damit der Zusatz ihn lesen kann."""
    return _absatz_rumpf()


def _ohne_praefix(zeilen: list[str]) -> list[str]:
    """Die Zeitstempel abschneiden, wo welche stehen.

    Nicht jede Zeile traegt einen: In der Testausgabe schon (59 von 59), im
    Gruppenblock des naechsten Schritts nur die erste Zeile eines mehrzeiligen
    Werts. Deshalb wird hier nichts erzwungen — gehalten wird die Verteilung
    von `test_der_zeitstempel_ist_so_lang_wie_der_absatz_sagt`.
    """
    return [_PRAEFIX.sub("", z) for z in zeilen]


# Die drei Formen, an dem erkannt, was unmittelbar hinter `SKIPPED` steht.
# Nicht an einem Teilstring der ganzen Zeile: Eine der beiden Zeilen der
# dritten Form bricht vor `package_` ab, und ein Muster mit `package_` darin
# haette sie stillschweigend nicht gezaehlt.
_FORMEN = (" (QUELLE-", "/3/action/", "3/action/")


def _hinter_skipped() -> list[str]:
    """Was in jeder Skip-Zeile hinter `SKIPPED` steht, ohne Zeitstempel."""
    return [c.split("SKIPPED", 1)[1] for c in _ohne_praefix(_skip_zeilen())]


def _skip_zeilen() -> list[str]:
    """Alle `SKIPPED`-Zeilen des Laufs, beide Bloecke zusammen."""
    return [z for z in _VERBOSE_BLOCK + _TAIL_BLOCK if "SKIPPED" in z]


def _uebersprungene() -> int:
    """Wie viele Tests sich uebersprungen haben — aus der Ergebniszeile."""
    treffer = re.search(r"(\d+) skipped", _ERGEBNISZEILE)
    assert treffer, "Die Ergebniszeile nennt keine Uebersprungenen."
    return int(treffer[1])


def _absatz_rumpf() -> str:
    """Den Rumpf des Absatzes holen — mit Kontrolle, dass er da ist."""
    text = " ".join(_CLAUDE_MD.read_text(encoding="utf-8").split())
    absatz = re.search(
        r"\*\*Und am 25\.12\.2026 hat eine Suche geschwiegen, weil die Marke "
        r"zerschnitten im Log stand\.\*\*(?P<rumpf>.*?)Der Fund hängt an "
        r"`tests/test_marke_im_log_doku\.py`\.",
        text,
    )
    assert absatz, "Der Absatz steht nicht mehr in der gelesenen Form."
    return absatz["rumpf"]


def test_der_erkenner_findet_die_skip_zeilen() -> None:
    """Kontrolle vor jeder Messung: ein leerer Auszug prueft nichts."""
    aus_verbose = [z for z in _VERBOSE_BLOCK if "SKIPPED" in z]
    aus_tail = [z for z in _TAIL_BLOCK if "SKIPPED" in z]
    assert len(aus_verbose) == _uebersprungene() == 15, (
        f"{len(aus_verbose)} Skip-Zeilen in der -v-Liste bei "
        f"{_uebersprungene()} uebersprungenen Tests."
    )
    assert len(aus_tail) == 4, f"{len(aus_tail)} Skip-Zeilen im Tail-Block."
    assert len(_skip_zeilen()) == 19


def test_die_marke_steht_in_keiner_zeile_vollstaendig() -> None:
    """Der Fund selbst — und daneben, dass die Suche ueberhaupt etwas kann."""
    zeilen = _skip_zeilen()
    ganz = "\n".join(_VERBOSE_BLOCK + _TAIL_BLOCK)

    assert sum(1 for z in zeilen if _MARKE in z) == 0, (
        "Eine Zeile traegt die Marke vollstaendig — dann ist der Absatz falsch."
    )
    assert ganz.count(_MARKE) == 0, "Im ganzen Auszug steht die Marke doch."
    assert ganz.count("QUELLE-") == 1, (
        f"«QUELLE-» kommt {ganz.count('QUELLE-')}x vor, erwartet genau einmal."
    )

    # Positivkontrolle: Dieselbe Suche trifft sehr wohl etwas. Ohne sie sieht
    # ein kaputter Erkenner aus wie ein Log ohne Marke.
    assert ganz.count("SKIPPED") == 19
    assert sum(1 for z in zeilen if "tests/test_live.py::" in z) == 19


def test_die_drei_formen_zaehlen_wie_der_absatz_sagt() -> None:
    """Die Tabelle der Formen gegen die Zeilen, aus denen sie stammt."""
    gemessen = [sum(1 for r in _hinter_skipped() if r.startswith(f)) for f in _FORMEN]
    assert sum(gemessen) == len(_skip_zeilen()), (
        f"Die drei Formen decken nicht alle Zeilen ab: {gemessen} von "
        f"{len(_skip_zeilen())}. Eine vierte Form waere ein Befund und keine "
        "Panne — dann gehoert die Tabelle erweitert."
    )

    rumpf = _absatz_rumpf()
    zeilen = re.findall(r"\| `(?P<form>[^`]+)`[^|]*\| (?P<zahl>\d+) \|", rumpf)
    assert len(zeilen) == 3, f"Die Formen-Tabelle hat {len(zeilen)} Zeilen statt drei."
    for (form, zahl), erwartet, rest in zip(zeilen, gemessen, _FORMEN, strict=True):
        assert form.rstrip("…").startswith("SKIPPED" + rest.rstrip("…")), (
            f"Die Tabelle nennt «{form}»; gemessen ist an dieser Stelle «SKIPPED{rest}»."
        )
        assert int(zahl) == erwartet, f"«{form}»: Tabelle sagt {zahl}, gemessen sind {erwartet}."


def test_das_kleben_rettet_nur_die_geteilte_marke() -> None:
    """Zeitstempel weg und zusammengefuegt — und die Marke bleibt einmalig.

    Das ist der Punkt des Absatzes: Was verschluckt wurde, ist nicht umbrochen,
    sondern weg. Ein Kleben kann es nicht zurueckholen.
    """
    geklebt = "".join(_ohne_praefix(_VERBOSE_BLOCK + _TAIL_BLOCK))
    assert geklebt.count(_MARKE) == 1, (
        f"Nach dem Kleben steht die Marke {geklebt.count(_MARKE)}x da — "
        f"erwartet genau einmal bei {_uebersprungene()} Uebersprungenen."
    )
    assert _uebersprungene() == 15


def test_der_zeitstempel_ist_so_lang_wie_der_absatz_sagt() -> None:
    """Die «29 Zeichen» des Absatzes gegen die gemessene Praefixlaenge."""
    laengen = {len(_PRAEFIX.match(z)[0]) for z in _VERBOSE_BLOCK if _PRAEFIX.match(z)}
    assert len(laengen) == 1, f"Verschieden lange Zeitstempel: {sorted(laengen)}"
    gemessen = laengen.pop()

    # Die Verteilung, die der Absatz nennt: in der Testausgabe jede Zeile.
    mit = sum(1 for z in _VERBOSE_BLOCK if _PRAEFIX.match(z))
    assert (mit, len(_VERBOSE_BLOCK)) == _AUSGABE_ZEITSTEMPEL, (
        f"{mit} von {len(_VERBOSE_BLOCK)} Zeilen der Testausgabe tragen einen "
        f"Zeitstempel, erwartet {_AUSGABE_ZEITSTEMPEL}."
    )
    for zahlen in (_AUSGABE_ZEITSTEMPEL, _GRUPPE_ZEITSTEMPEL):
        satz = f"{zahlen[0]} von {zahlen[1]}"
        assert satz in rumpf_zahlen(), f"Der Absatz nennt «{satz}» nicht mehr."

    # Und im Gruppenblock gilt es nicht: Der Tail-Auszug traegt gar keinen.
    assert not any(_PRAEFIX.match(z) for z in _TAIL_BLOCK[1:]), (
        "Im Tail-Auszug steht doch ein Zeitstempel — dann ist der Satz ueber "
        "den Gruppenblock falsch."
    )

    rumpf = _absatz_rumpf()
    satz = re.search(r"stehen die (?P<zahl>\d+)\s*Zeichen Zeitstempel", rumpf)
    assert satz, "Der Absatz nennt die Laenge des Zeitstempels nicht mehr."
    assert int(satz["zahl"]) == gemessen, (
        f"Der Absatz nennt {satz['zahl']} Zeichen, gemessen sind {gemessen}."
    )


def test_der_zitierte_block_zeigt_den_bruch() -> None:
    """Das Zitat im Absatz muss den Bruch selbst vorfuehren.

    Gegen den rohen Text, nicht gegen den zusammengezogenen: Die Zeilengrenze
    ist hier die Sache, und `" ".join(split())` loescht sie.
    """
    roh = _CLAUDE_MD.read_text(encoding="utf-8")
    block = re.search(
        r"`QUELLE-` genau einmal\. Dort steht sie so:\n\n```\n(?P<block>.*?)```",
        roh,
        re.S,
    )
    assert block, "Der zitierte Logauszug steht nicht mehr im Absatz."
    zeilen = [z for z in block["block"].splitlines() if z.strip()]
    assert len(zeilen) == 2, f"Der Auszug hat {len(zeilen)} Zeilen statt zwei."

    assert _MARKE not in block["block"], (
        "Im Zitat steht die Marke zusammenhaengend — dann fuehrt es den Bruch "
        "nicht vor, um den es geht."
    )
    assert zeilen[0].endswith("QUELLE-"), zeilen[0]
    zweite = _PRAEFIX.sub("", zeilen[1])
    assert zweite.startswith("AUS:"), zweite

    # Und das Zitat muss aus dem Log stammen, nicht aus der Erinnerung.
    echt = _ohne_praefix([z for z in _VERBOSE_BLOCK if z.endswith("SKIPPED (QUELLE-")])
    assert len(echt) == 1 and echt[0].endswith("SKIPPED (QUELLE-")


def test_die_drei_laeufe_passen_nie_zusammen() -> None:
    """Die Tabelle der drei Laeufe — und die Behauptung darueber."""
    rumpf = _absatz_rumpf()
    zeilen = re.findall(r"\| (\d\d\.\d\d\.) \| (\d+) \| (\d+) \| (\d+) \|", rumpf)
    assert len(zeilen) == 3, f"Die Lauf-Tabelle hat {len(zeilen)} Zeilen statt drei."

    for tag, uebersprungen, skip_zeilen, treffer in zeilen:
        assert int(treffer) != int(uebersprungen), (
            f"Am {tag} stimmt die Zahl der Treffer mit der Zahl der "
            "Uebersprungenen ueberein — dann traegt der Satz darueber nicht."
        )
        assert int(skip_zeilen) >= int(uebersprungen), f"Am {tag} weniger Zeilen als Tests."

    # Die Zeile vom 25.12. gegen den Auszug, aus dem sie gerechnet ist.
    letzte = zeilen[-1]
    assert letzte[0] == "25.12."
    assert int(letzte[1]) == _uebersprungene()
    assert int(letzte[2]) == len(_skip_zeilen())
    assert int(letzte[3]) == 0


def test_der_workflow_reicht_den_tail_wirklich_weiter() -> None:
    """Die Erklaerung der vier doppelten Zeilen gegen `live.yml`.

    Steht der Tail eines Tages nicht mehr im `env`-Block des naechsten
    Schritts, gehoert der Satz berichtigt und nicht dieser Test.
    """
    yml = _LIVE_YML.read_text(encoding="utf-8")
    assert "tail -n 40 live-output.txt" in yml
    assert "LIVE_TAIL: ${{ steps.verdict.outputs.tail }}" in yml

    name = re.compile(r"::(test_[a-z_]+(?:\[[^\]]*\])?)")
    erste = {name.search(z)[1] for z in _VERBOSE_BLOCK if "SKIPPED" in z and name.search(z)}
    zweite = [name.search(z)[1] for z in _TAIL_BLOCK if "SKIPPED" in z and name.search(z)]
    assert len(zweite) == 4 and all(t in erste for t in zweite), (
        f"Der Tail-Block wiederholt nicht bloss Bekanntes: {zweite} gegen {sorted(erste)}"
    )


def test_die_marke_wird_aus_dem_junit_xml_gelesen() -> None:
    """Der erste Handgriff gegen den Code, nicht gegen die Erinnerung."""
    code = _CLASSIFY.read_text(encoding="utf-8")
    assert f'QUELLE_AUS_MARKE = "{_MARKE}:"' in code, (
        "Die Marke steht nicht mehr so im Einordner — dann meint dieser Test "
        "eine andere Zeichenkette als der Lauf."
    )
    assert 'skipped.get("message")' in code and "QUELLE_AUS_MARKE" in code
    assert "live-report.xml" in _LIVE_YML.read_text(encoding="utf-8")


def test_jedes_genannte_stueck_steht_genau_einmal_im_absatz() -> None:
    """Eine Nadel, die zweimal im Heuhaufen liegt, ist nicht zu widerlegen."""
    rumpf = _absatz_rumpf()
    for stueck in _GENANNT:
        anzahl = rumpf.count(stueck)
        assert anzahl == 1, (
            f"«{stueck}» steht {anzahl}x im Absatz. Bei 0 nennt der Absatz es "
            "nicht mehr; ab 2 ist die Zusicherung darueber nicht mehr zu "
            "widerlegen."
        )
