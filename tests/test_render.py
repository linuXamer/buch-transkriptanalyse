"""Tests fuer das Markdown-Rendering nach Vorlage 1.0."""

import sys
import unittest

sys.path.insert(0, "apps/worker/src")

from worker.render import (  # noqa: E402
    render_dokument,
    render_fallmemo,
    render_sequenz,
)

PASS_A = {
    "saetze": [
        {
            "satz_id": "S001",
            "pragmatik": {"positionierung": "Selbstauskunft, Anker: ich bin ueber"},
            "syntaktik": {"satzbau": "Parataxe"},
            "semantik": {"wortfelder": "Reichweite"},
            "variationsprobe": "Alternativ: nutzen",
            "erste_vage_lesart": "Eigennutz mit Abtoenung",
        }
    ]
}

PASS_B = {
    "heuristik": {
        "agency": "Handlungsmacht ueber Mediensteuerung",
        "identitaetsarbeit": "Blogger-Rolle etabliert",
        "kapital": "Krankheit als Kapital (S001)",
        "ambivalenzen": "kein Anhaltspunkt in dieser Sequenz",
    },
    "alternativ_lesarten": [
        {"name": "Lesart A", "formulierung": "Reichweite als Dienst an anderen",
         "belege": ["S001"], "gegenbelege": []},
        {"name": "Lesart B", "formulierung": "Eigennutz, sofort entschaerft",
         "belege": ["S001"], "gegenbelege": []},
    ],
    "plausibilitaetspruefung": {
        "praefertierte_lesart": "B",
        "begruendung": "erklaert die Abtoenung",
        "erklommene_widersprueche": "keine",
    },
    "sinnstruktur": {
        "handlungsproblem": "Sichtbarkeit ohne Eigennutz-Vorwurf",
        "bewaeltigungsmuster": "altruistische Rahmung",
        "latente_sinnstruktur": "Spannung zwischen Nutzen und Nutzlos-Vorwurf",
    },
    "codes": [
        {"code": "Passivierter Erfolg", "definition": "Erfolg ohne Ich-Nennung",
         "belege": ["S001"]}
    ],
}

PASS_C = {
    "befunde": [
        {"typ": "ZITAT", "satz_id": "S001", "beschreibung": "Zitat geprueft",
         "vorschlag": "keiner"}
    ],
    "gesamturteil": "BESTANDEN",
}


class TestRenderSequenz(unittest.TestCase):
    def test_struktur_der_vorlage(self):
        md = render_sequenz(
            seq_id=1,
            pass_a=PASS_A,
            pass_b=PASS_B,
            pass_c=PASS_C,
            det=None,
            satz_spanne="S001-S001",
            zeit_spanne="00:00:34-00:00:34",
        )
        self.assertIn("## Sequenz 1 (S001-S001), 00:00:34-00:00:34", md)
        self.assertIn("### Feinanalyse je Satz", md)
        self.assertIn("| Satz | Pragmatik | Syntaktik | Semantik | Variationsprobe | Erste Lesart |", md)
        self.assertIn("### Heuristische Tiefenanalyse", md)
        self.assertIn("**Agency/Empowerment:**", md)
        self.assertIn("### Alternativ-Lesarten (Abduktion)", md)
        self.assertIn("**Praeferierte Lesart:** B", md)
        self.assertIn("### Rekonstruierte Sinnstruktur", md)
        self.assertIn("### Codes", md)
        self.assertIn("Passivierter Erfolg", md)
        self.assertIn("### Pruefung (Pass C)", md)
        self.assertIn("**Gesamturteil:** BESTANDEN", md)

    def test_pipes_entschaerft(self):
        pass_a = {
            "saetze": [
                {
                    "satz_id": "S001",
                    "pragmatik": {"positionierung": "Feld|mit|Pipes"},
                    "syntaktik": {},
                    "semantik": {},
                    "variationsprobe": "",
                    "erste_vage_lesart": "",
                }
            ]
        }
        md = render_sequenz(1, pass_a, PASS_B, None, None)
        self.assertNotIn("Feld|mit", md)
        self.assertIn(r"Feld\|mit\|Pipes", md)

    def test_det_befunde(self):
        det = {"ok": False, "anzahl": 1, "befunde": [
            {"typ": "FLOSKEL", "satz_id": "S001", "feld": "pragmatik.positionierung",
             "fundstelle": "beweis"}]}
        md = render_sequenz(1, PASS_A, PASS_B, None, det)
        self.assertIn("1 Befund(e)", md)
        self.assertIn("FLOSKEL", md)


class TestZweitmeinung(unittest.TestCase):
    def test_sektion_und_abgleich(self):
        pass_b_zweit = {
            "alternativ_lesarten": [
                {"name": "Lesart A", "formulierung": "Reichweite als Dienst",
                 "belege": ["S001"], "gegenbelege": []},
            ],
            "plausibilitaetspruefung": {
                "praefertierte_lesart": "A",
                "begruendung": "weitere Belege",
                "erklommene_widersprueche": "",
            },
            "codes": [
                {"code": "Passivierter Erfolg", "definition": "x", "belege": ["S001"]},
                {"code": "Zweitleser-Code", "definition": "y", "belege": []},
            ],
        }
        ab = {
            "praef_lesart_erst": "b",
            "praef_lesart_zweit": "a",
            "praef_uebereinstimmung": False,
            "codes_gemeinsam": ["passivierter erfolg"],
            "codes_nur_erst": [],
            "codes_nur_zweit": ["zweitleser-code"],
        }
        md = render_sequenz(
            1, PASS_A, PASS_B, PASS_C, None,
            pass_b_zweit=pass_b_zweit,
            zweit_modell="zai-glm-5-3",
            abgleich=ab,
        )
        self.assertIn("### Zweitmeinung (zai-glm-5-3)", md)
        self.assertIn("Kein Bestandteil der", md)
        self.assertIn("ABWEICHUNG", md)
        self.assertIn('vs. Zweitleser "Lesart a"', md)
        self.assertIn("Gemeinsame Codes: passivierter erfolg", md)
        self.assertIn("Nur Zweitleser: zweitleser-code", md)
        # Reihenfolge: Zweitmeinung vor der Pruefung
        self.assertLess(md.index("### Zweitmeinung"), md.index("### Pruefung (Pass C)"))

    def test_ohne_zweitmeinung_keine_sektion(self):
        md = render_sequenz(1, PASS_A, PASS_B, PASS_C, None)
        self.assertNotIn("Zweitmeinung", md)
        self.assertNotIn("Abgleich", md)


class TestFallmemoDokument(unittest.TestCase):
    def test_fallmemo(self):
        md = render_fallmemo("kenth", "Zentrale Lesart: Legitimationsarbeit.")
        self.assertIn("# Fallmemo kenth", md)
        self.assertIn("Legitimationsarbeit", md)

    def test_gesamtdokument(self):
        seq_md = render_sequenz(1, PASS_A, PASS_B, PASS_C, None, "S001-S001")
        md = render_dokument("kenth", [seq_md], render_fallmemo("kenth", "Text"))
        self.assertIn("# Feinanalyse kenth", md)
        self.assertIn("Version 1.0", md)
        self.assertIn("## Sequenz 1", md)
        self.assertIn("# Fallmemo kenth", md)


if __name__ == "__main__":
    unittest.main()
