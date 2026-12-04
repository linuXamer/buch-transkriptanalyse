"""Tests fuer die deterministische Pruefung: Floskel-Scan (Blacklist),
Zitat-Treue, Kontamination."""

import sys
import unittest

sys.path.insert(0, "apps/worker/src")

from worker.deterministic import (  # noqa: E402
    floskel_scan,
    pruefe,
    zitat_check,
)

SEQ_TEXT = (
    "S001 (S00, 00:00:34): Ich meine, ich bin ueber Facebook auf mich aufmerksam "
    "geworden. Und da finde ich das eigentlich ganz sinnvoll, wenn man das dann "
    "auch ausnutzen kann."
)

PASS_A_OK = {
    "saetze": [
        {
            "satz_id": "S001",
            "pragmatik": {
                "positionierung": "Selbstauskunft als Facebook-Nutzer, "
                "Anker: \u201eich bin ueber Facebook\u201c",
                "gespraechsmacht": "s00 antwortet ausfuehrlich",
                "ko_konstruktion": "kein auffaelliger Befund",
                "provokiertheit": "kein auffaelliger Befund",
            },
            "syntaktik": {
                "satzbau": "Parataxe, Anker: \u201eIch meine\u201c",
                "tempus": "Perfekt, Anker: \u201egeworden\u201c",
                "pauzen_nonverbal": "kein auffaelliger Befund",
                "sprechhandlung": "abtoenend, Anker: \u201eeigentlich\u201c",
            },
            "semantik": {
                "wortfelder": "Reichweite/Erreichen, Anker: \u201eausnutzen\u201c",
                "brueche_kollisionen": "kein auffaelliger Befund",
                "metaphern_bilder": "kein auffaelliger Befund",
            },
            "variationsprobe": "Haette auch \u201enutzen\u201c gesagt werden koennen.",
            "erste_vage_lesart": "Vorstoss: Eigennutz mit Abtoenung.",
        }
    ]
}

PASS_A_FLOSKEL = {
    "saetze": [
        {
            "satz_id": "S001",
            "pragmatik": {"positionierung": "Das ist ein Beweis seiner Legitimation."},
        }
    ]
}

PASS_A_ZITAT_FEHLER = {
    "saetze": [
        {
            "satz_id": "S001",
            "pragmatik": {"positionierung": 'Anker: "sozialen Netzwerken"'},
        }
    ]
}


class TestFloskelScan(unittest.TestCase):
    def test_ok_findet_nichts(self):
        self.assertEqual(floskel_scan(PASS_A_OK), [])

    def test_blacklist_erkannt(self):
        befunde = floskel_scan(PASS_A_FLOSKEL)
        fundstellen = {b["fundstelle"] for b in befunde}
        self.assertIn("beweis", fundstellen)
        self.assertIn("legitimation", fundstellen)
        for b in befunde:
            self.assertEqual(b["typ"], "FLOSKEL")
            self.assertEqual(b["satz_id"], "S001")


class TestZitatCheck(unittest.TestCase):
    def test_exaktes_zitat_ok(self):
        self.assertEqual(zitat_check(PASS_A_OK, SEQ_TEXT), [])

    def test_zitat_nicht_im_text(self):
        befunde = zitat_check(PASS_A_ZITAT_FEHLER, SEQ_TEXT)
        self.assertEqual(len(befunde), 1)
        self.assertEqual(befunde[0]["typ"], "ZITAT")
        self.assertEqual(befunde[0]["zitat"], "sozialen Netzwerken")

    def test_normalisierung_whitespace(self):
        text = "S001 (S00, 00:00:34): Ich meine,  ich bin   ueber Facebook."
        pass_a = {"saetze": [{"satz_id": "S001", "pragmatik": {
            "positionierung": 'Anker: "ich bin   ueber Facebook"'}}]}
        self.assertEqual(zitat_check(pass_a, text), [])


class TestPruefe(unittest.TestCase):
    def test_insgesamt_ok(self):
        ergebnis = pruefe(PASS_A_OK, SEQ_TEXT)
        self.assertTrue(ergebnis["ok"])
        self.assertEqual(ergebnis["anzahl"], 0)

    def test_befunde_kombiniert(self):
        ergebnis = pruefe(PASS_A_FLOSKEL, SEQ_TEXT)
        self.assertFalse(ergebnis["ok"])
        self.assertGreaterEqual(ergebnis["anzahl"], 2)
        typen = {b["typ"] for b in ergebnis["befunde"]}
        self.assertIn("FLOSKEL", typen)

    def test_keine_doppelten_kontaminationen(self):
        ergebnis = pruefe(PASS_A_FLOSKEL, SEQ_TEXT)
        schluessel = [(b["satz_id"], b["feld"], b["fundstelle"]) for b in ergebnis["befunde"]]
        self.assertEqual(len(schluessel), len(set(schluessel)))


if __name__ == "__main__":
    unittest.main()
