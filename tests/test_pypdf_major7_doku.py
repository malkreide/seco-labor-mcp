"""Der 7.4.0-Befund bleibt an die Rasterliste gebunden.

Am 2026-12-15 wurde gemessen, dass pypdf 7.4.0 aus Tabelle 1.2 vier
NOGA-Gruppen fallen laesst, waehrend die Summenprobe aufgeht. Dieser Befund
steht an zwei Stellen in Prosa: im Kommentar am Pin in `pyproject.toml` und im
Abschnitt «pypdf — der Major 7 ist geprobt» in `CLAUDE.md`. Prosa veraltet
still, weil kein Gate sie liest — genau der Weg, den `test_ruff_pin_doku.py`
fuer die ruff-Version zugemacht hat.

Gelesen werden die Codes deshalb nicht als Zeichenkette gegen eine zweite
Zeichenkette, sondern gegen `TS26_RASTER` aus `test_recorded_fixtures.py` und
gegen die Spanne aus `test_pypdf_spanne.py`. Aendert sich das Raster, faellt
die Behauptung auf; wird die Spanne auf den Major geoeffnet, faellt sie
ebenfalls.

Was dieser Test NICHT leistet: Er misst nicht nach, ob 7.4.0 heute noch
dieselben vier Gruppen verliert. Dafuer muesste er pypdf 7.4.0 installieren,
und das kann die Offline-Suite nicht. Er haelt die Aussage konsistent, nicht
aktuell — und sagt das hier, damit niemand sie fuer eine laufende Messung
haelt.
"""

from __future__ import annotations

import pathlib
import re

from packaging.version import Version
from test_pypdf_spanne import _grenze, _pypdf
from test_recorded_fixtures import TS26_RASTER

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_CLAUDE_MD = _ROOT / "CLAUDE.md"
_PYPROJECT = _ROOT / "pyproject.toml"

# Die drei Versionen des Laufs: Grundlinie, Positivkontrolle, Vorschlag.
_GRUNDLINIE = Version("6.21.4")
_KONTROLLE = Version("6.19.0")
_GEPROBT = Version("7.4.0")

_VIER = re.compile(
    # Nach `_text` sind alle Striche zu "-" vereinheitlicht, auch der Gedankenstrich.
    r"fehlen die vier Gruppen «(?P<a>[^»]+)», «(?P<b>[^»]+)», «(?P<c>[^»]+)» und\s+"
    r"«(?P<d>[^»]+)» - (?P<codes>\d+) Codes statt (?P<soll>\d+)"
)
# Die drei Zeilen der Lauf-Tabelle, an ihrer Versionsspalte erkannt.
_TABELLENVERSIONEN = re.compile(r"^\| (\d+\.\d+\.\d+) \| [^|]+ \| [^|]+\|$", re.M)
_ZEILE = re.compile(
    r"^\| (?P<grenze>\d+) (?:gemessen|erzwungen) \| (?P<codes>\d+) \| (?P<zusatz>[^|]+)\|$",
    re.M,
)


def _text(pfad: pathlib.Path) -> str:
    """Zusammengezogen und mit vereinheitlichten Strichen.

    `pyproject.toml` haelt seine Kommentare bewusst auf ASCII und schreibt
    «36 - 39», `CLAUDE.md` schreibt «36 – 39». Verglichen werden soll der Code,
    nicht die Schreibweise des Strichs.
    """
    roh = " ".join(pfad.read_text(encoding="utf-8").split())
    return roh.replace("–", "-").replace("—", "-")


def _codes_aus_raster(*namen: str) -> list[str]:
    raster = [c.replace("–", "-") for c in TS26_RASTER]
    fremd = [n for n in namen if n not in raster]
    assert not fremd, f"nicht im Raster von Ts26.pdf: {fremd}"
    return list(namen)


def test_die_vier_gruppen_stehen_im_raster() -> None:
    """Die Behauptung nennt vier Codes, und jeder ist eine Rasterzeile."""
    treffer = _VIER.search(_text(_CLAUDE_MD))
    assert treffer, "der Satz zu den vier fehlenden Gruppen steht nicht mehr in CLAUDE.md"
    vier = _codes_aus_raster(*(treffer[k] for k in ("a", "b", "c", "d")))
    assert len(set(vier)) == 4, f"die vier Gruppen sind nicht vier verschiedene: {vier}"


def test_die_zahlen_des_befunds_gehen_auf() -> None:
    """49 + 4 = 53, und die 53 ist die Laenge des Rasters."""
    treffer = _VIER.search(_text(_CLAUDE_MD))
    assert treffer, "der Satz zu den vier fehlenden Gruppen steht nicht mehr in CLAUDE.md"
    soll = int(treffer["soll"])
    assert soll == len(TS26_RASTER), (
        f"der Abschnitt nennt {soll} Rasterzeilen, TS26_RASTER hat {len(TS26_RASTER)}"
    )
    assert int(treffer["codes"]) + 4 == soll, (
        f"{treffer['codes']} angekommene Codes plus vier fehlende ergeben nicht {soll}"
    )


def test_die_erzwungenen_grenzen_rechnen_sich_auf() -> None:
    """Jede Tabellenzeile: angekommene Codes plus die genannten Luecken."""
    text = _text(_CLAUDE_MD)
    treffer = _VIER.search(text)
    assert treffer, "der Satz zu den vier fehlenden Gruppen steht nicht mehr in CLAUDE.md"
    zeilen = _ZEILE.findall(_CLAUDE_MD.read_text(encoding="utf-8"))
    assert len(zeilen) == 3, f"erwartet sind drei Grenzen-Zeilen, gefunden {len(zeilen)}"

    gesehen = set()
    for grenze, codes, zusatz in zeilen:
        zusatz = zusatz.strip().replace("–", "-").replace("—", "-")
        extra = (
            []
            if zusatz == "-"
            else _codes_aus_raster(*(s.strip(" «»") for s in zusatz.split("», «")))
        )
        assert int(codes) + 4 + len(extra) == len(TS26_RASTER), (
            f"Grenze {grenze}: {codes} Codes plus vier plus {len(extra)} zusaetzliche "
            f"ergeben nicht {len(TS26_RASTER)}"
        )
        gesehen.add(int(grenze))

    gemessen = int(re.search(r"\| (\d+) gemessen \|", _CLAUDE_MD.read_text(encoding="utf-8"))[1])
    assert gemessen == min(gesehen), (
        f"die gemessene Grenze {gemessen} ist nicht die kleinste der Tabelle {sorted(gesehen)} — "
        "dann traegt der Satz nicht mehr, sie sei der beste verfuegbare Wert"
    )


def test_der_pin_kommentar_nennt_dieselben_gruppen() -> None:
    """Zwei Stellen, eine Aussage — sonst driftet eine davon still weg."""
    aus_md = _VIER.search(_text(_CLAUDE_MD))
    assert aus_md, "der Satz zu den vier fehlenden Gruppen steht nicht mehr in CLAUDE.md"
    kommentar = _text(_PYPROJECT)
    for schluessel in ("a", "b", "c", "d"):
        code = aus_md[schluessel]
        assert f'"{code}"' in kommentar, (
            f"der Pin-Kommentar nennt die Gruppe {code!r} nicht, CLAUDE.md schon"
        )


def test_die_drei_versionen_liegen_zur_spanne_wie_behauptet() -> None:
    """Grundlinie innerhalb, Kontrolle darunter, Geprobtes darueber."""
    pypdf = _pypdf()
    unten, oben = _grenze(pypdf, ">="), _grenze(pypdf, "<")
    assert unten <= _GRUNDLINIE < oben, (
        f"{_GRUNDLINIE} ist die Grundlinie des Laufs, liegt aber nicht in [{unten}, {oben})"
    )
    assert _KONTROLLE < unten, (
        f"{_KONTROLLE} soll die bekannt kaputte Version unter der Untergrenze {unten} sein"
    )
    assert _GEPROBT >= oben and _GEPROBT.major > unten.major, (
        f"{_GEPROBT} soll der Major-Vorschlag oberhalb von {oben} sein"
    )
    # Gelesen wird die Lauf-Tabelle selbst und nicht der ganze Abschnitt: Die
    # Zusicherung behauptet die drei Stufen DES LAUFS, und 6.19.0 steht weiter
    # unten noch ein zweites Mal in der Prosa. Gegen den ganzen Text gemessen
    # haette eine falsche Tabellenzeile an diesem zweiten Vorkommen vorbei
    # bestanden -- in der Gegenprobe vom 15.12.2026 genau so geschehen.
    tabelle = set(_TABELLENVERSIONEN.findall(_CLAUDE_MD.read_text(encoding="utf-8")))
    assert tabelle == {str(_GRUNDLINIE), str(_KONTROLLE), str(_GEPROBT)}, (
        f"die Lauf-Tabelle nennt {sorted(tabelle)}, der Lauf hatte aber die drei Stufen "
        f"{sorted(str(v) for v in (_GRUNDLINIE, _KONTROLLE, _GEPROBT))}"
    )
