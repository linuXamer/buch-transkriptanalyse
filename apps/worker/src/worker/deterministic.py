"""Deterministischer Pruefpass (Code, nie LLM):
1. Floskel-Scan gegen die Pass-A-Blacklist (Deutungsvokabular gehoert in Pass B).
2. Zitat-Check: jedes wortwoertliche Zitat im Pass-A-JSON muss im Sequenztext vorkommen.
3. Kontamination: Pass-A-Deskription enthaelt Pass-B-Vokabular in Deutungsposition.
Rueckgabe: {"befunde": [...], "ok": bool}
"""

from __future__ import annotations

import re
from typing import Any, Iterator

# Blacklist Pass A (eingefroren, Version 1.0): Deutungsvokabular,
# das erst in Pass B erlaubt ist.
FLOSKEL_RE = re.compile(
    r"\b(beweis\w*|legitim\w*|distinktion\w*|inszenier\w*)\b", re.IGNORECASE
)

# Zitat-Trenner: "..." '...' „..." »...« «...»
_ZITAT_RE = re.compile(r"»([^\n«»]+)«|„([^“\n]+)“|\"([^\n\"]+)\"|«([^»\n]+)»")


def _normalisiere(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _textfelder(obj: Any, praefix: str = "") -> Iterator[tuple[str, str]]:
    """Iteriert ueber alle String-Felder, auch in verschachtelten Dicts.
    satz_id wird ausgespart."""
    if isinstance(obj, dict):
        for schluessel, wert in obj.items():
            name = f"{praefix}.{schluessel}" if praefix else schluessel
            if schluessel == "satz_id":
                continue
            yield from _textfelder(wert, name)
    elif isinstance(obj, str):
        yield praefix, obj


def _saetze_als_liste(pass_a_json: dict[str, Any]) -> list[Any]:
    saetze = pass_a_json.get("saetze", [])
    if isinstance(saetze, dict):
        saetze = list(saetze.values())
    return [s for s in saetze if isinstance(s, dict)]


def extrahiere_zitate(text: str) -> list[str]:
    zitate: list[str] = []
    for m in _ZITAT_RE.finditer(text):
        for gruppe in m.groups():
            if gruppe:
                zitate.append(gruppe)
    return zitate


def floskel_scan(pass_a_json: dict[str, Any]) -> list[dict[str, Any]]:
    """Findet Blacklist-Treffer in allen Textfeldern der Pass-A-Satzdeskriptionen."""
    befunde: list[dict[str, Any]] = []
    for eintrag in _saetze_als_liste(pass_a_json):
        satz_id = eintrag.get("satz_id", "unbekannt")
        for feldname, wert in _textfelder(eintrag):
            for m in FLOSKEL_RE.finditer(wert):
                befunde.append(
                    {
                        "typ": "FLOSKEL",
                        "satz_id": satz_id,
                        "feld": feldname,
                        "fundstelle": m.group(0).lower(),
                    }
                )
    return befunde


def zitat_check(pass_a_json: dict[str, Any], sequenz_text: str) -> list[dict[str, Any]]:
    """Jedes im Pass-A-JSON auftauchende Zitat (in Anfuehrungszeichen) muss
    wortwoertlich im Sequenztext vorkommen. Normalisierung: Whitespace."""
    befunde: list[dict[str, Any]] = []
    kanon = _normalisiere(sequenz_text)
    for eintrag in _saetze_als_liste(pass_a_json):
        satz_id = eintrag.get("satz_id", "unbekannt")
        for feldname, wert in _textfelder(eintrag):
            for zitat in extrahiere_zitate(wert):
                if _normalisiere(zitat) not in kanon:
                    befunde.append(
                        {
                            "typ": "ZITAT",
                            "satz_id": satz_id,
                            "feld": feldname,
                            "zitat": zitat,
                        }
                    )
    return befunde


def pruefe(
    pass_a_json: dict[str, Any],
    sequenz_text: str,
) -> dict[str, Any]:
    """Kombinierte deterministische Pruefung. FLOSKEL und KONTAMINATION
    sind dieselbe Fundstelle mit unterschiedlichen Typkategorien; hier
    wird jede Fundstelle genau einmal als FLOSKEL gemeldet und nur fuer
    Deutungsfelder (pragmatik/syntaktik/semantik/variationsprobe) zusaetzlich
    als KONTAMINATION markiert."""
    befunde: list[dict[str, Any]] = []
    befunde.extend(floskel_scan(pass_a_json))
    befunde.extend(zitat_check(pass_a_json, sequenz_text))

    kontamination_felder = {"pragmatik", "syntaktik", "semantik", "variationsprobe"}
    schon = {(b["satz_id"], b["feld"], b["fundstelle"]) for b in befunde}
    for b in floskel_scan(pass_a_json):
        wurzel = b["feld"].split(".")[0]
        if wurzel in kontamination_felder:
            schluessel = (b["satz_id"], b["feld"], b["fundstelle"])
            if schluessel not in schon:
                befunde.append({**b, "typ": "KONTAMINATION"})
                schon.add(schluessel)

    return {"ok": len(befunde) == 0, "anzahl": len(befunde), "befunde": befunde}
