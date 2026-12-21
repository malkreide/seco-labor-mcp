"""Die Basis der CKAN-API: ein Host, eine Stelle.

Bis zum 2026-12-21 zeigte sie auf ``opendata.swiss``, und dieser Host verpackt
eine Absage der Quelle als Erfolg — HTTP 200 mit einer HTML-Fehlerseite statt
des 403, den der CKAN-Host selbst gibt. Zehn Tage rote Live-Suite gingen
darauf, dass die Absage als ``JSONDecodeError`` ankam und damit wie ein Fehler
dieses Servers aussah.

Zwei Dinge sind hier gegatet, und beide sind still, wenn sie brechen:

1. **Der Host.** Ein Zurueckstellen auf den Apex sieht in keinem Test rot aus,
   solange jeder abgefragte Datensatz existiert — der Unterschied zeigt sich
   erst an dem einen, der weg ist, und genau dann ist er am teuersten.
2. **Die Zahl der Stellen.** Die Konstante stand zweimal da: in ``sources`` und
   im Server, mit demselben Wert, und die in ``sources`` las niemand. Eine
   Kopie, die nicht benutzt wird, driftet unbemerkt; eine, die benutzt wird,
   driftet und nimmt die halbe Suite mit.

WAS HIER NICHT GEPRUEFT WIRD
----------------------------
Ob der Host heute antwortet und ob er ohne Umleitung antwortet. Das misst
``test_die_basis_antwortet_direkt`` in ``tests/test_live.py``, und nur der. Die
Zusicherungen hier sind ueber den Quelltext, nicht ueber das Netz.
"""

from __future__ import annotations

import pathlib
import re
from urllib.parse import urlparse

from seco_labor_mcp import server, sources

_ROOT = pathlib.Path(__file__).resolve().parents[1]

#: Die Datei, in der die Konstante stehen *darf*.
_QUELLE = _ROOT / "src" / "seco_labor_mcp" / "sources.py"

#: Wo sonst ueberall gesucht wird. Prosa ist ausgenommen: `CLAUDE.md`, die
#: READMEs und der Nachweis nennen den Apex als *Messung*, und eine Messung
#: ueber einen vergangenen Tag gehoert nicht nachgezogen.
_CODE = sorted(
    p
    for p in [*(_ROOT / "src").rglob("*.py"), *(_ROOT / "scripts").rglob("*.py")]
    if "__pycache__" not in p.parts
)

_URL = re.compile(r"https://(?:[\w.-]*\.)?opendata\.swiss/api/\S*")


def test_die_basis_zeigt_auf_den_ckan_host() -> None:
    """Der Host, an dem die Absage der Quelle ankommt statt einer Fehlerseite."""
    host = urlparse(sources.CKAN_BASE).hostname
    assert host == "ckan.opendata.swiss", (
        f"Die CKAN-Basis zeigt auf {host!r}. Auf `opendata.swiss` kommt eine "
        "Absage der Quelle als HTTP 200 mit HTML-Fehlerseite an — der Server "
        "sieht dann einen Parser-Fehler statt eines 403."
    )
    assert sources.CKAN_BASE.endswith("/api/3/action"), sources.CKAN_BASE


def test_der_server_reicht_die_basis_durch_statt_sie_zu_wiederholen() -> None:
    """Zwei Konstanten mit demselben Wert sind eine Stelle zu viel."""
    assert server.CKAN_BASE is sources.CKAN_BASE, (
        "`server.CKAN_BASE` ist nicht mehr dasselbe Objekt wie "
        f"`sources.CKAN_BASE` ({server.CKAN_BASE!r} vs {sources.CKAN_BASE!r}) — "
        "der Server hat wieder eine eigene Kopie."
    )


def test_der_erkenner_findet_die_eine_erlaubte_stelle() -> None:
    """Kontrolle vor der Messung: ein Muster ohne Treffer prueft nichts."""
    treffer = _URL.findall(_QUELLE.read_text(encoding="utf-8"))
    assert len(treffer) == 1, (
        f"In {_QUELLE.name} steht die Basis {len(treffer)}x statt einmal: {treffer}"
    )


def test_sonst_steht_keine_zweite_basis_im_code() -> None:
    """Jede weitere URL-Konstante ist die naechste Kopie.

    Gesucht wird in `src/` und `scripts/`, nicht in der Prosa: Dort nennen
    `CLAUDE.md` und die READMEs den Apex als datierte Messung, und ein Gate,
    das die nachzoege, waere selbst der Fehler, vor dem es schuetzen soll.
    """
    assert len(_CODE) >= 5, f"nur {len(_CODE)} Dateien gefunden — Erkenner pruefen"
    gefunden = {
        p.relative_to(_ROOT).as_posix(): _URL.findall(p.read_text(encoding="utf-8")) for p in _CODE
    }
    fremd = {d: t for d, t in gefunden.items() if t and d != _QUELLE.relative_to(_ROOT).as_posix()}
    assert not fremd, (
        f"Eine zweite CKAN-Basis im Code: {fremd}. Sie gehoert aus "
        "`sources.CKAN_BASE` genommen, nicht noch einmal geschrieben."
    )


def test_der_genannte_live_waechter_existiert() -> None:
    """Der Querverweis im Modulkopf muss auf etwas zeigen.

    Oben steht, die Frage nach der Umleitung messe
    `test_die_basis_antwortet_direkt` — «und nur der». Ein Verweis auf einen
    Test, den es nicht (mehr) gibt, liest sich wie eine Zusicherung und ist
    keine: Dann waere die eine Frage, die offline nicht pruefbar ist, gar
    nicht geprueft, und der Modulkopf behauptete das Gegenteil.
    """
    name = "test_die_basis_antwortet_direkt"
    assert name in (_ROOT / "tests" / "test_live.py").read_text(encoding="utf-8"), (
        f"`{name}` steht nicht mehr in tests/test_live.py, der Modulkopf hier "
        "verweist aber darauf. Entweder den Waechter zurueckholen oder den "
        "Verweis aendern — nicht beides stehen lassen."
    )


def test_die_umleitung_bliebe_ein_fehlschlag() -> None:
    """Warum der Host und nicht der Umweg: Umleitungen werden nicht verfolgt.

    `_HTTP_KWARGS` setzt `follow_redirects` aus Sicherheitsgruenden (SEC-004)
    auf `False`. Der Apex antwortet nur deshalb direkt, weil dieser Server ein
    `Accept` mitschickt; ohne das kommt eine 302 auf genau den Host, der jetzt
    in der Basis steht — und die waere ein Fehlschlag. Die Zusicherung haelt
    das Paar zusammen: Wer die Umleitungspolitik lockert, soll hier
    vorbeikommen und den Grund lesen, statt sie beilaeufig zu kippen.
    """
    assert server._HTTP_KWARGS["follow_redirects"] is False, (
        "`follow_redirects` steht nicht mehr auf False — dann ist SEC-004 "
        "aufgeweicht, und zwar an einer Stelle, die niemand sucht."
    )
