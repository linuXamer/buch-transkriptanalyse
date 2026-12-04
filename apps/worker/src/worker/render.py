"""Markdown-Rendering aus den Pass-JSONs nach der eingefrorenen Vorlage
(Prompt Version 1.0). Rein stdlib, kein LLM: Rendering ist deterministisch.
"""

from __future__ import annotations

import json
from typing import Any

_PIPE_REPLACEMENT = "\\|"


def _zelle(text: Any) -> str:
    """Markdown-Tabellenzelle: Zeilenumbrueche und Pipes entschaerfen."""
    s = "" if text is None else str(text)
    s = s.replace("\n", " ").replace("\r", " ")
    s = s.replace("|", _PIPE_REPLACEMENT)
    return s.strip()


def _ebene_kurz(e: Any, fallback: str) -> str:
    if not isinstance(e, dict) or not e:
        return fallback
    teile = []
    for schluessel, wert in e.items():
        if wert and isinstance(wert, str):
            teile.append(f"{schluessel}: {wert}")
    return "; ".join(teile) if teile else fallback


def _lesarten(pb: dict[str, Any]) -> str:
    zeilen = []
    for lesart in pb.get("alternativ_lesarten", []):
        belege = ", ".join(lesart.get("belege", []) or [])
        gegenbelege = ", ".join(lesart.get("gegenbelege", []) or [])
        zeile = f"- **{lesart.get('name', 'Lesart')}:** {lesart.get('formulierung', '')}"
        if belege:
            zeile += f" (Belege: {belege}"
            if gegenbelege:
                zeile += f"; Gegenbelege: {gegenbelege}"
            zeile += ")"
        zeilen.append(zeile)
    plaus = pb.get("plausibilitaetspruefung", {})
    if plaus:
        zeilen.append(
            f"- **Praeferierte Lesart:** {plaus.get('praefertierte_lesart', '')}. "
            f"Begruendung: {plaus.get('begruendung', '')}"
        )
        if plaus.get("erklommene_widersprueche"):
            zeilen.append(f"  - Erklommene Widersprueche: {plaus['erklommene_widersprueche']}")
    return "\n".join(zeilen)


def render_sequenz(
    seq_id: int,
    pass_a: dict[str, Any],
    pass_b: dict[str, Any],
    pass_c: dict[str, Any] | None,
    det: dict[str, Any] | None,
    satz_spanne: str = "",
    zeit_spanne: str = "",
    pass_b_zweit: dict[str, Any] | None = None,
    zweit_modell: str = "",
    abgleich: dict[str, Any] | None = None,
) -> str:
    """Rendert das Markdown-Dokument fuer eine Sequenz nach Vorlage 1.0."""
    saetze = pass_a.get("saetze", [])
    spanne = satz_spanne or (
        f"{saetze[0].get('satz_id', '')}-{saetze[-1].get('satz_id', '')}" if saetze else ""
    )
    kopf = f"## Sequenz {seq_id} ({spanne})"
    if zeit_spanne:
        kopf += f", {zeit_spanne}"

    teile: list[str] = [kopf, ""]

    # Feinanalyse je Satz
    teile.append("### Feinanalyse je Satz")
    teile.append("")
    teile.append("| Satz | Pragmatik | Syntaktik | Semantik | Variationsprobe | Erste Lesart |")
    teile.append("| --- | --- | --- | --- | --- | --- |")
    for pa in saetze:
        teile.append(
            "| {sid} | {prag} | {synt} | {sem} | {var} | {les} |".format(
                sid=_zelle(pa.get("satz_id", "")),
                prag=_zelle(_ebene_kurz(pa.get("pragmatik"), "kein Befund")),
                synt=_zelle(_ebene_kurz(pa.get("syntaktik"), "kein Befund")),
                sem=_zelle(_ebene_kurz(pa.get("semantik"), "kein Befund")),
                var=_zelle(pa.get("variationsprobe", "")),
                les=_zelle(pa.get("erste_vage_lesart", "")),
            )
        )
    teile.append("")

    # Heuristische Tiefenanalyse
    heuristik = pass_b.get("heuristik", {})
    teile.append("### Heuristische Tiefenanalyse")
    teile.append("")
    teile.append(f"- **Agency/Empowerment:** {heuristik.get('agency', 'kein Anhaltspunkt')}")
    teile.append(
        f"- **Identitaetsarbeit/Positioning:** {heuristik.get('identitaetsarbeit', 'kein Anhaltspunkt')}"
    )
    teile.append(f"- **Ressourcen/Kapital:** {heuristik.get('kapital', 'kein Anhaltspunkt')}")
    teile.append(f"- **Spannungen/Ambivalenzen:** {heuristik.get('ambivalenzen', 'kein Anhaltspunkt')}")
    teile.append("")

    # Alternativ-Lesarten (Abduktion)
    teile.append("### Alternativ-Lesarten (Abduktion)")
    teile.append("")
    teile.append(_lesarten(pass_b))
    teile.append("")

    # Rekonstruierte Sinnstruktur
    sinnstruktur = pass_b.get("sinnstruktur", {})
    teile.append("### Rekonstruierte Sinnstruktur")
    teile.append("")
    teile.append(f"- **Handlungsproblem:** {sinnstruktur.get('handlungsproblem', '')}")
    teile.append(f"- **Bewaeltigungsmuster:** {sinnstruktur.get('bewaeltigungsmuster', '')}")
    teile.append(f"- **Latente Sinnstruktur:** {sinnstruktur.get('latente_sinnstruktur', '')}")
    teile.append("")

    # Codes
    teile.append("### Codes")
    teile.append("")
    teile.append("| Code | Definition | Belege |")
    teile.append("| --- | --- | --- |")
    for code in pass_b.get("codes", []):
        teile.append(
            f"| {_zelle(code.get('code', ''))} | {_zelle(code.get('definition', ''))} | "
            f"{_zelle(', '.join(code.get('belege', []) or []))} |"
        )
    teile.append("")

    # Zweitmeinung (optional): unabhaengige zweite Lesung
    if pass_b_zweit:
        titel = "### Zweitmeinung"
        if zweit_modell:
            titel += f" ({zweit_modell})"
        teile.append(titel)
        teile.append("")
        teile.append(
            "_Unabhaengige zweite Lesung derselben Pass-A-Basis mit demselben "
            "eingefrorenen Pass-B-Prompt, anderes Modell. Kein Bestandteil der "
            "Fallmemo-Logik, keine Ueberarbeitungsrunden._"
        )
        teile.append("")
        zweit_lesarten = _lesarten(pass_b_zweit)
        if zweit_lesarten:
            teile.append(zweit_lesarten)
            teile.append("")
        zweit_codes = pass_b_zweit.get("codes", []) or []
        if zweit_codes:
            teile.append("| Code | Definition | Belege |")
            teile.append("| --- | --- | --- |")
            for code in zweit_codes:
                teile.append(
                    f"| {_zelle(code.get('code', ''))} | {_zelle(code.get('definition', ''))} | "
                    f"{_zelle(', '.join(code.get('belege', []) or []))} |"
                )
            teile.append("")
        if abgleich:
            wert1 = abgleich.get("praef_lesart_erst", "") or "?"
            wert2 = abgleich.get("praef_lesart_zweit", "") or "?"
            if abgleich.get("praef_uebereinstimmung"):
                befund = "UEBEREINSTIMMUNG"
            elif not abgleich.get("praef_lesart_zweit", ""):
                befund = "ZWEITLESER OHNE PRAEFERENZ"
            else:
                befund = "ABWEICHUNG"
            teile.append(
                f"**Abgleich (deterministisch):** Praeferierte Lesart Erstleser "
                f"\"Lesart {wert1}\" vs. Zweitleser \"Lesart {wert2}\" -> {befund}."
            )
            gemeinsam = abgleich.get("codes_gemeinsam", []) or []
            nur_eins = abgleich.get("codes_nur_erst", []) or []
            nur_zwei = abgleich.get("codes_nur_zweit", []) or []
            if gemeinsam:
                teile.append(f"- Gemeinsame Codes: {', '.join(gemeinsam)}")
            if nur_eins:
                teile.append(f"- Nur Erstleser: {', '.join(nur_eins)}")
            if nur_zwei:
                teile.append(f"- Nur Zweitleser: {', '.join(nur_zwei)}")
            teile.append("")

    # Pruefung (Pass C)
    teile.append("### Pruefung (Pass C)")
    teile.append("")
    if det is not None and det.get("anzahl", 0) > 0:
        teile.append(f"**Deterministische Pruefung:** {det['anzahl']} Befund(e).")
        teile.append("")
        for b in det.get("befunde", []):
            teile.append(
                f"- {b.get('typ', '')} ({b.get('satz_id', '')}, Feld: {b.get('feld', '-')}): "
                f"{b.get('fundstelle', b.get('zitat', ''))}"
            )
        teile.append("")
    elif det is not None:
        teile.append("**Deterministische Pruefung:** keine Befunde.")
        teile.append("")
    if pass_c:
        for b in pass_c.get("befunde", []):
            teile.append(
                f"- **{b.get('typ', '')}** ({b.get('satz_id', '')}): "
                f"{b.get('beschreibung', '')} Vorschlag: {b.get('vorschlag', '')}"
            )
        teile.append("")
        teile.append(f"**Gesamturteil:** {pass_c.get('gesamturteil', '')}")
        teile.append("")
    return "\n".join(teile).rstrip() + "\n"


def render_fallmemo(int_id: str, fallmemo_text: str) -> str:
    """Das Fallmemo kommt als Fliesstext vom LLM und wird nur gerahmt."""
    return f"# Fallmemo {int_id}\n\n{fallmemo_text.strip()}\n"


def render_dokument(
    int_id: str,
    sequenzen_markdown: list[str],
    fallmemo_markdown: str | None = None,
) -> str:
    """Gesamtdokument eines Interviews: Titel, alle Sequenzen, optional Fallmemo."""
    teile = [f"# Feinanalyse {int_id} (Kruse, integratives Basisverfahren)", ""]
    teile.append("_Prompt Version 1.0 (eingefroren). Pass A/B/C je Sequenz, deterministische Pruefung, Markdown-Rendering._")
    teile.append("")
    for md in sequenzen_markdown:
        teile.append(md)
        teile.append("")
    if fallmemo_markdown:
        teile.append(fallmemo_markdown)
        teile.append("")
    return "\n".join(teile)


def serialisierbar(obj: Any) -> str:
    """Hilfsausgabe fuers Logging: kompakt, aber leserlich."""
    return json.dumps(obj, ensure_ascii=False, indent=2)
