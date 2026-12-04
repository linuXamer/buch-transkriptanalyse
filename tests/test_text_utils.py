"""Tests fuer die SDK-freien Text-Hilfsfunktionen."""

import sys
import unittest

sys.path.insert(0, "apps/worker/src")

from worker.text_utils import extract_json, fuelle, nachricht_inhalt  # noqa: E402


class TestNachrichtInhalt(unittest.TestCase):
    def test_string_durchgereicht(self):
        self.assertEqual(nachricht_inhalt("abc"), "abc")

    def test_content_block_liste(self):
        self.assertEqual(
            nachricht_inhalt([{"type": "text", "text": "a"}, {"text": "b"}]),
            "ab",
        )

    def test_string_liste(self):
        self.assertEqual(nachricht_inhalt(["a", "b"]), "ab")

    def test_none(self):
        self.assertEqual(nachricht_inhalt(None), "")

    def test_extract_json_mit_liste(self):
        text = [{"text": '{"a": '}, {"text": "1}"}]
        self.assertEqual(extract_json(text), {"a": 1})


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
