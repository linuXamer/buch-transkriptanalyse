"""Tests fuer die SDK-freien Text-Hilfsfunktionen."""

import sys
import unittest

sys.path.insert(0, "apps/worker/src")

from worker.text_utils import extract_json, fuelle, nachricht_inhalt  # noqa: E402


class TextChunk:
    """Nachbau des SDK-TextChunk (type 'text')."""

    def __init__(self, text: str):
        self.type = "text"
        self.text = text


class ThinkChunk:
    """Nachbau des SDK-ThinkChunk (type 'thinking')."""

    def __init__(self, thinking: list):
        self.type = "thinking"
        self.thinking = thinking


class TestNachrichtInhalt(unittest.TestCase):
    def test_string_durchgereicht(self):
        self.assertEqual(nachricht_inhalt("abc"), "abc")

    def test_reasoning_antwort(self):
        """Denkspur wird verworfen, nur der Antwort-Text bleibt."""
        content = [
            ThinkChunk([TextChunk("Ich ueberlege...")]),
            TextChunk('{"a": 1}'),
        ]
        self.assertEqual(nachricht_inhalt(content), '{"a": 1}')

    def test_dict_chunks(self):
        content = [
            {"type": "thinking", "thinking": [{"type": "text", "text": "Denkspur"}]},
            {"type": "text", "text": "Antwort"},
        ]
        self.assertEqual(nachricht_inhalt(content), "Antwort")

    def test_string_liste(self):
        self.assertEqual(nachricht_inhalt(["a", "b"]), "ab")

    def test_none(self):
        self.assertEqual(nachricht_inhalt(None), "")


class TestExtractJson(unittest.TestCase):
    def test_pures_objekt(self):
        self.assertEqual(extract_json('{"a": 1}'), {"a": 1})

    def test_vorrede(self):
        text = 'Hier ist das Ergebnis: {"satz_id": "S001"} bitte pruefen.'
        self.assertEqual(extract_json(text), {"satz_id": "S001"})

    def test_code_fence(self):
        text = '```json\n{"a": [1, 2]}\n```'
        self.assertEqual(extract_json(text), {"a": [1, 2]})

    def test_ohne_json(self):
        with self.assertRaises(ValueError):
            extract_json("Kein JSON hier.")

    def test_mit_chunk_liste(self):
        """JSON verteilt ueber zwei Text-Chunks."""
        content = [
            ThinkChunk([TextChunk("Denkspur mit Beispiel: {'bogus': 1}")]),
            TextChunk('{"a": '),
            TextChunk("1}"),
        ]
        self.assertEqual(extract_json(content), {"a": 1})


class TestFuelle(unittest.TestCase):
    def test_mit_leerzeichen(self):
        self.assertEqual(fuelle("a {{ x }} b", x="X"), "a X b")

    def test_ohne_leerzeichen(self):
        self.assertEqual(fuelle("a {{x}} b", x="X"), "a X b")

    def test_mehrfach(self):
        vorlage = "{{ seq_id }} und {{ int_id }}"
        self.assertEqual(fuelle(vorlage, seq_id="1", int_id="kenth"), "1 und kenth")


if __name__ == "__main__":
    unittest.main()
