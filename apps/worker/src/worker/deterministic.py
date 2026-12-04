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


_ELLIPSE_RE = re.compile(r"\.\.\.+|…")


def _zitat_stimmt(zitat: str, kanon: str) -> bool:
    """Ellipsen-Zitate ('Gestern haben wir... bestellt') sind eine legale
    Zitierkonvention mit Auslassungsmarkierung: jedes Fragment muss in
    der Reihenfolge im Text vorkommen (Pilot Volllauf kenth, Fix A3)."""
    pos = 0
    for teil in _ELLIPSE_RE.split(_normalisiere(zitat)):
        teil = teil.strip()
        if not teil:
            continue
        idx = kanon.find(teil, pos)
        if idx == -1:
            return False
        pos = idx + len(teil)
    return True


def _normalisiere(text: str):
    """Kanonisierung fuer den Zitat-Vergleich: Whitespace und Umlaut-
    Schreibweise. Der eingefrorene Prompt ist transliteriert geschrieben
    (ae/oe/ue); manche Modelle uebernehmen diese Orthographie in ihre
    Anker-Zitate ('laeuft'), das Transkript schreibt Umlaute ('laeuft').
    Kanonisiert wird nur in Richtung Umlaut -> Transliteration, nie
    umgekehrt (sonst wuerde echtes 'ue' wie in 'Bauer' verfaelscht)."""
    t = re.sub(r"\s+", " ", text).strip()
    return (
        t.replace("Ä", "Ae")
        .replace("Ö", "Oe")
        .replace("Ü", "Ue")
        .replace("ä", "ae")
        .replace("ö", "oe")
        .replace("ü", "ue")
        .replace("ß", "ss")
    )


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
            # Die Variationsprobe schlaegt per Definition alternative
            # Formulierungen vor ("Haette auch X gesagt werden koennen");
            # ihre Zitate duerfen vom Original abweichen. Nur Anker-Zitate
            # in den Deskriptionsfeldern muessen wortwoertlich im Text
            # stehen. (Volllauf kenth: 74 von 98 ZITAT-Befunden waren
            # dieser Kategorienfehler.)
            if feldname.split(".")[0] == "variationsprobe":
                continue
            for zitat in extrahiere_zitate(wert):
                if not _zitat_stimmt(zitat, kanon):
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
    # Nur FLOSKEL-Befunde haben "fundstelle"; ZITAT-Befunde tragen "zitat".
    schon = {
        (b["satz_id"], b["feld"], b["fundstelle"])
        for b in befunde
        if b["typ"] == "FLOSKEL"
    }
    for b in floskel_scan(pass_a_json):
        wurzel = b["feld"].split(".")[0]
        if wurzel in kontamination_felder:
            schluessel = (b["satz_id"], b["feld"], b["fundstelle"])
            if schluessel not in schon:
                befunde.append({**b, "typ": "KONTAMINATION"})
                schon.add(schluessel)

    return {"ok": len(befunde) == 0, "anzahl": len(befunde), "befunde": befunde}


def _praef_lesart(pass_b_json: dict[str, Any]) -> str:
    """Praeferierte Lesart aus dem Pass-B-JSON, normalisiert auf 'a'/'b'/''.
    Akzeptiert 'Lesart A', 'Lesart B' ... sowie nackte Angaben wie 'B'."""
    plaus = pass_b_json.get("plausibilitaetspruefung", {})
    wert = str(plaus.get("praefertierte_lesart", "") if isinstance(plaus, dict) else "").strip()
    m = re.search(r"lesart\s*\**\s*([ab])\b", wert, re.IGNORECASE)
    if not m:
        m = re.fullmatch(r"\**\s*([ab])\s*\**\.?", wert, re.IGNORECASE)
    return m.group(1).lower() if m else ""


def _code_namen(pass_b_json: dict[str, Any]) -> set[str]:
    """Normalisierte Code-Namen eines Pass-B-Ergebnisses."""
    namen: set[str] = set()
    for code in pass_b_json.get("codes", []) or []:
        if isinstance(code, dict):
            name = str(code.get("code", "")).strip().lower()
            if name:
                namen.add(name)
    return namen


def abgleich(
    pass_b_erst: dict[str, Any],
    pass_b_zweit: dict[str, Any],
) -> dict[str, Any]:
    """Deterministischer Abgleich Erstleser vs. Zweitleser (Zweitmeinung):
    praeferierte Lesart und Code-Ueberlappung. Rein mengenbasiert, keine
    semantische Aehnlichkeit: Code-Namen muessen wortgleich sein."""
    praef_1 = _praef_lesart(pass_b_erst)
    praef_2 = _praef_lesart(pass_b_zweit)
    codes_1 = _code_namen(pass_b_erst)
    codes_2 = _code_namen(pass_b_zweit)
    return {
        "praef_lesart_erst": praef_1,
        "praef_lesart_zweit": praef_2,
        "praef_uebereinstimmung": praef_1 != "" and praef_1 == praef_2,
        "codes_gemeinsam": sorted(codes_1 & codes_2),
        "codes_nur_erst": sorted(codes_1 - codes_2),
        "codes_nur_zweit": sorted(codes_2 - codes_1),
    }
