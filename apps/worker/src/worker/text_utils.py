"""SDK-freie Hilfsfunktionen: Normalisierung von Chat-Antworten (Reasoning-
Modelle liefern Listen aus Think-/Text-Chunks), JSON-Extraktion aus
LLM-Antworten und Platzhalter-Fuellung. Ohne mistralai-Import, damit
unit-testbar."""

from __future__ import annotations

import json
from typing import Any


def _text_aus_chunk(chunk: Any) -> str:
    """Extrahiert den Antwort-Text aus einem Content-Chunk.
    Denkspuren (ThinkChunk / type 'thinking') werden uebersprungen: sie sind
    keine Antwort und wuerden die JSON-Extraktion vergiften."""
    if isinstance(chunk, str):
        return chunk
    if isinstance(chunk, dict):
        typ = chunk.get("type")
        if typ == "thinking" or "thinking" in chunk and "text" not in chunk:
            return ""
        text = chunk.get("text")
        return text if isinstance(text, str) else ""
    # Objekt-Formen (z. B. TextChunk/ThinkChunk des SDK): Attribute pruefen.
    hat_thinking = getattr(chunk, "thinking", None) is not None
    text = getattr(chunk, "text", None)
    if isinstance(text, str) and not hat_thinking:
        return text
    return ""


def nachricht_inhalt(content: Any) -> str:
    """Normalisiert den Inhalt einer Mistral-Chat-Antwort: content kann ein
    String sein (Nicht-Reasoning-Modelle) oder eine Liste von Chunks
    (Reasoning-Modelle: ThinkChunk + TextChunk). Zurueck kommt nur der
    Antwort-Text ohne Denkspur."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(_text_aus_chunk(c) for c in content)
    return "" if content is None else str(content)


def extract_json(text: Any) -> dict[str, Any]:
    """Extrahiert das erste JSON-Objekt (oder die erste Liste) aus einer
    LLM-Antwort. Strips Code-Fences, nimmt ersten { bzw. [ bis letzten
    } bzw. ]."""
    sauber = nachricht_inhalt(text).strip()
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
