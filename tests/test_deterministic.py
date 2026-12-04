"""Tests fuer die deterministische Pruefung: Floskel-Scan (Blacklist),
Zitat-Treue, Kontamination."""

import sys
import unittest

sys.path.insert(0, "apps/worker/src")

from worker.deterministic import (  # noqa: E402
    abgleich,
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


PASS_A_FLOSKEL_UND_ZITAT = {
    "saetze": [
        {
            "satz_id": "S001",
            "semantik": {
                "wortfelder": 'Anker: "gibt es nicht im Sequenztext", Beweis'
            },
        }
    ]
}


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

    def test_floskel_und_zitat_gemeinsam(self):
        """Regression: ZITAT-Befunde haben kein Feld 'fundstelle' und
        duerfen beim Deduplizieren keinen KeyError ausloesen."""
        ergebnis = pruefe(PASS_A_FLOSKEL_UND_ZITAT, SEQ_TEXT)
        self.assertFalse(ergebnis["ok"])
        typen = {b["typ"] for b in ergebnis["befunde"]}
        self.assertIn("FLOSKEL", typen)
        self.assertIn("ZITAT", typen)

    def test_variationsprobe_wird_nicht_zitatgeprueft(self):
        """Regression (Volllauf kenth): Die Variationsprobe schlaegt per
        Definition Alternativformulierungen vor; ihre Zitate duerfen vom
        Original abweichen und sind kein ZITAT-Befund."""
        pass_a = {
            "saetze": [
                {
                    "satz_id": "S001",
                    "semantik": {"wortfelder": "Reichweite, Anker: 'ausnutzen'"},
                    "variationsprobe": 'Haette auch "Du bist ueberall im Netz präsent" gesagt werden koennen.',
                }
            ]
        }
        self.assertEqual(zitat_check(pass_a, SEQ_TEXT), [])
        ergebnis = pruefe(pass_a, SEQ_TEXT)
        self.assertTrue(ergebnis["ok"])
        self.assertEqual(ergebnis["anzahl"], 0)

    def test_ellipsen_zitat_ist_erlaubt(self):
        """Regression (Pilot v3): Ellipsen-Zitate mit Auslassungsmarkierung
        sind woertlich genug; jedes Fragment muss nur in Ordnung vorkommen."""
        text = "S001 (S00, 00:00:34): Gestern haben wir das neue Geraet fuer den Herd bestellt."
        pass_a_ok = {
            "saetze": [
                {"satz_id": "S001", "syntaktik": {"satzbau": 'Anker: "Gestern haben wir... bestellt"'}}
            ]
        }
        self.assertEqual(zitat_check(pass_a_ok, text), [])
        # Fragment, das gar nicht im Text ist, bleibt ein Befund
        pass_a_falsch = {
            "saetze": [
                {"satz_id": "S001", "syntaktik": {"satzbau": 'Anker: "Gestern haben wir... gekauft"'}}
            ]
        }
        befunde = zitat_check(pass_a_falsch, text)
        self.assertEqual(len(befunde), 1)
        self.assertEqual(befunde[0]["typ"], "ZITAT")
        # Fragmente in falscher Reihenfolge bleiben ein Befund
        pass_a_verdreht = {
            "saetze": [
                {"satz_id": "S001", "syntaktik": {"satzbau": 'Anker: "bestellt... Gestern haben wir"'}}
            ]
        }
        self.assertEqual(len(zitat_check(pass_a_verdreht, text)), 1)

    def test_umlaut_transliteration_im_zitat(self):
        """Regression (Pilot fix+large): Umlaut vs. ae/oe/ue ist dieselbe
        Wortform; der Anker darf nicht als ZITAT-Befund gezaehlt werden."""
        pass_a = {
            "saetze": [
                {
                    "satz_id": "S001",
                    "semantik": {"wortfelder": 'Anker: "laeuft es verkehrt"'},
                }
            ]
        }
        text = "S001 (S00, 00:00:34): Weil so wie es im Moment läuft, läuft es verkehrt."
        self.assertEqual(zitat_check(pass_a, text), [])
        # Echte Abweichung bleibt erkannt
        pass_a_falsch = {
            "saetze": [
                {"satz_id": "S001", "semantik": {"wortfelder": 'Anker: "rennt es schief"'}}
            ]
        }
        befunde = zitat_check(pass_a_falsch, text)
        self.assertEqual(len(befunde), 1)
        self.assertEqual(befunde[0]["typ"], "ZITAT")

    def test_variationsprobe_floskel_bleibt_erkannt(self):
        """Der Skip gilt nur fuer den Zitat-Check: Blacklist-Vokabular in
        der Variationsprobe bleibt ein FLOSKEL-Befund."""
        pass_a = {
            "saetze": [
                {
                    "satz_id": "S001",
                    "variationsprobe": "Haette auch 'das ist ein Beweis seiner Legitimation' gesagt werden koennen.",
                }
            ]
        }
        befunde = floskel_scan(pass_a)
        fundstellen = {b["fundstelle"] for b in befunde}
        self.assertIn("beweis", fundstellen)
        self.assertIn("legitimation", fundstellen)
        for b in befunde:
            self.assertEqual(b["feld"], "variationsprobe")

    def test_keine_doppelten_kontaminationen(self):
        ergebnis = pruefe(PASS_A_FLOSKEL, SEQ_TEXT)
        schluessel = [(b["satz_id"], b["feld"], b["fundstelle"]) for b in ergebnis["befunde"]]
        self.assertEqual(len(schluessel), len(set(schluessel)))


PASS_B_ERST = {
    "plausibilitaetspruefung": {
        "praefertierte_lesart": "Lesart B",
        "begruendung": "erklaert die Abtoenung",
    },
    "codes": [
        {"code": "Passivierter Erfolg", "definition": "x", "belege": ["S001"]},
        {"code": "Nur Beim Erstleser", "definition": "x", "belege": ["S001"]},
    ],
}

PASS_B_ZWEIT_GLEICH = {
    "plausibilitaetspruefung": {
        "praefertierte_lesart": "B",
        "begruendung": "andere Begruendung, gleiche Wahl",
    },
    "codes": [
        {"code": "passivierter Erfolg", "definition": "x", "belege": ["S001"]},
    ],
}

PASS_B_ZWEIT_ANDERS = {
    "plausibilitaetspruefung": {
        "praefertierte_lesart": "Lesart A",
        "begruendung": "andere Gewichtung",
    },
    "codes": [
        {"code": "Ganz anderer Code", "definition": "x", "belege": ["S001"]},
    ],
}


class TestAbgleich(unittest.TestCase):
    def test_uebereinstimmung_der_lesart(self):
        erg = abgleich(PASS_B_ERST, PASS_B_ZWEIT_GLEICH)
        self.assertEqual(erg["praef_lesart_erst"], "b")
        self.assertEqual(erg["praef_lesart_zweit"], "b")
        self.assertTrue(erg["praef_uebereinstimmung"])
        self.assertEqual(erg["codes_gemeinsam"], ["passivierter erfolg"])
        self.assertEqual(erg["codes_nur_erst"], ["nur beim erstleser"])
        self.assertEqual(erg["codes_nur_zweit"], [])

    def test_abweichung_der_lesart(self):
        erg = abgleich(PASS_B_ERST, PASS_B_ZWEIT_ANDERS)
        self.assertEqual(erg["praef_lesart_erst"], "b")
        self.assertEqual(erg["praef_lesart_zweit"], "a")
        self.assertFalse(erg["praef_uebereinstimmung"])
        self.assertEqual(erg["codes_gemeinsam"], [])
        self.assertEqual(erg["codes_nur_zweit"], ["ganz anderer code"])

    def test_fehlende_praeferenz_zahlt_nicht_als_uebereinstimmung(self):
        ohne = {"plausibilitaetspruefung": {"praefertierte_lesart": ""}, "codes": []}
        erg = abgleich(PASS_B_ERST, ohne)
        self.assertEqual(erg["praef_lesart_zweit"], "")
        self.assertFalse(erg["praef_uebereinstimmung"])


if __name__ == "__main__":
    unittest.main()
