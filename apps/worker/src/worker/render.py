"""Markdown-Rendering aus den Pass-JSONs nach der eingefrorenen Vorlage
(Prompt Version 1.0). Rein stdlib, kein LLM: Rendering ist deterministisch.
"""

from __future__ import annotations

import json
import re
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


# ---------------------------------------------------------------------------
# Pass R (Redaktion), Version R0.2: Bausteine fuer die redigierte Fassung.
# render_sequenz() (Vorlage 1.0) bleibt unangetastet; die Tabelle wird hier
# identisch nachgebaut, damit die Redaktion denselben Zeichensatz erzeugt.
# ---------------------------------------------------------------------------

_FEINANALYSE_TITEL = "### Feinanalyse je Satz"
_SATZ_ZEILE_RE = re.compile(r"^\|\s*(S\d+)\s*\|")


def zerlege_sektion(sektion_md: str) -> dict[str, Any]:
    """Zerlegt eine Sequenz-Sektion in vor/Tabelle/nach. 'tabelle' reicht
    vom Abschnittstitel '### Feinanalyse je Satz' bis zur letzten darauf
    folgenden Tabellenzeile (Zeile beginnend mit '|'). 'satz_ids' sind die
    Satz-IDs der Tabellenzeilen in Reihenfolge."""
    zeilen = sektion_md.replace("\r\n", "\n").split("\n")
    start = None
    for i, z in enumerate(zeilen):
        if z.strip() == _FEINANALYSE_TITEL:
            start = i
            break
    if start is None:
        raise ValueError("Abschnitt '### Feinanalyse je Satz' nicht gefunden")
    ende = start
    for i in range(start + 1, len(zeilen)):
        if zeilen[i].lstrip().startswith("|"):
            ende = i
        elif not zeilen[i].strip() and ende == start:
            continue  # Leerzeile zwischen Titel und Tabelle
        else:
            break
    if ende == start:
        raise ValueError("Keine Tabellenzeilen unter der Feinanalyse gefunden")
    satz_ids: list[str] = []
    for z in zeilen[start + 1 : ende + 1]:
        m = _SATZ_ZEILE_RE.match(z.lstrip())
        if m:
            satz_ids.append(m.group(1))
    return {
        "vor": "\n".join(zeilen[:start]),
        "tabelle": "\n".join(zeilen[start : ende + 1]),
        "nach": "\n".join(zeilen[ende + 1 :]),
        "satz_ids": satz_ids,
    }


def render_feinanalyse_tabelle(pass_a: dict[str, Any]) -> str:
    """Baut die Tabelle '### Feinanalyse je Satz' aus einem Pass-A-JSON.
    Identische Zeichenlogik wie in render_sequenz() (Vorlage 1.0), als
    eigener Baustein, ohne den eingefrorenen Renderer zu veraendern."""
    saetze = pass_a.get("saetze", [])
    teile: list[str] = ["### Feinanalyse je Satz", ""]
    teile.append(
        "| Satz | Pragmatik | Syntaktik | Semantik | Variationsprobe | Erste Lesart |"
    )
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
    return "\n".join(teile)


def render_redaktion_anhang(
    aenderungen: list[dict[str, Any]],
    pruefung: dict[str, Any],
    det_vorher: int,
) -> str:
    """Abschnitt '### Redaktion (Pass R)' unter einer redigierten Sektion.
    Bei noch offenen Befunden werden diese einzeln aufgelistet (Transparenz
    gegenueber der Rohlage)."""
    det = pruefung.get("det", {})
    det_nachher = det.get("anzahl", -1)
    zeilen: list[str] = ["### Redaktion (Pass R)", ""]
    zeilen.append(
        f"**Deterministische Pruefung nach Redaktion:** {det_nachher} "
        f"Befund(e) (vorher: {det_vorher})."
    )
    zeilen.append("")
    zeilen.append(
        "_Formale Redaktion der Pass-A-Deskriptionstabelle (Pass R, "
        "Version R0.2). Alle weiteren Abschnitte unverändert; die "
        "Interpretation (Tiefenanalyse, Lesarten, Sinnstruktur, Codes) "
        "wurde nicht angetastet._"
    )
    zeilen.append("")
    for a in aenderungen:
        zeilen.append(
            f"- **{a.get('typ', '')}** ({a.get('satz_id', '')}): "
            f"{a.get('von', '')} -> {a.get('nach', '')}"
        )
    if not aenderungen:
        zeilen.append("- Keine Aenderungen dokumentiert.")
    if det_nachher and det.get("befunde"):
        zeilen.append("")
        zeilen.append("**Offene Befunde nach Redaktion:**")
        for b in det.get("befunde", []):
            zeilen.append(
                f"- {b.get('typ', '')} ({b.get('satz_id', '')}, "
                f"Feld: {b.get('feld', '-')}): "
                f"{b.get('fundstelle', b.get('zitat', ''))}"
            )
    if not pruefung.get("struktur_ok", False):
        zeilen.append("")
        for f in pruefung.get("struktur_fehler", []):
            zeilen.append(f"- **STRUKTURFEHLER:** {f.get('detail', '')}")
    return "\n".join(zeilen).rstrip() + "\n"


def redigiere_sektion(
    sektion_md: str,
    pass_a_neu: dict[str, Any],
    anhang_md: str,
) -> str:
    """Setzt eine redigierte Sektion zusammen: Kopf und alle Abschnitte
    nach der Tabelle bleiben im Original, nur die Feinanalyse-Tabelle wird
    durch die redigierte Fassung ersetzt und der Redaktions-Anhang angehaengt."""
    teile = zerlege_sektion(sektion_md)
    stuecke: list[str] = []
    if teile["vor"].strip():
        stuecke.append(teile["vor"].rstrip())
    stuecke.append(render_feinanalyse_tabelle(pass_a_neu))
    if teile["nach"].strip():
        stuecke.append(teile["nach"].strip())
    stuecke.append(anhang_md.strip())
    return "\n\n".join(stuecke) + "\n"


def render_redaktion_dokument(
    int_id: str,
    sequenzen_markdown: list[str],
) -> str:
    """Gesamtdokument der redigierten Fassung (Pass R)."""
    teile = [f"# Redigierte Feinanalyse {int_id} (Kruse, Pass R)", ""]
    teile.append(
        "_Prompt Version 1.0 (eingefroren) fuer Pass A/B/C. Pass R "
        "(Version R0.2): ausschliesslich formale Redaktion der "
        "Pass-A-Deskriptionen mit anschliessender deterministischer "
        "Pruefung. Interpretation unverändert._"
    )
    teile.append("")
    for md in sequenzen_markdown:
        teile.append(md)
        teile.append("")
    return "\n".join(teile)
