"""SDK-freie Hilfsfunktionen: JSON-Extraktion aus LLM-Antworten und
Platzhalter-Fuellung. Ohne mistralai-Import, damit unit-testbar."""

from __future__ import annotations

import json
from typing import Any


def extract_json(text: str) -> dict[str, Any]:
    """Extrahiert das erste JSON-Objekt (oder die erste Liste) aus einer
    LLM-Antwort. Strips Code-Fences, nimmt ersten { bzw. [ bis letzten
    } bzw. ]."""
    sauber = text.strip()
    if sauber.startswith("```"):
        zeilen = sauber.split("\n")
        zeilen = [z for z in zeilen if not z.strip().startswith("```")]
        sauber = "\n".join(zeilen).strip()
    start = min(
        (i for i in (sauber.find("{"), sauber.find("[")) if i != -1),
        default=-1,
    )
    if start == -1:
        raise ValueError(f"Kein JSON in Antwort: {text[:200]!r}")
    end = sauber.rfind("}") if sauber[start] == "{" else sauber.rfind("]")
    return json.loads(sauber[start : end + 1])


def fuelle(vorlage: str, **werte: str) -> str:
    """Ersetzt Platzhalter der Form {{ name }} und {{name}}."""
    text = vorlage
    for schluessel, wert in werte.items():
        text = text.replace("{{ " + schluessel + " }}", wert)
        text = text.replace("{{" + schluessel + "}}", wert)
    return text
