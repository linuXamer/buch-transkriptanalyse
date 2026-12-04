"""Tests fuer Pass R (Redaktion, Version R0.1): Strukturwahrung,
Nachpruefung der redigierten Deskriptionen, Sektions-Zerlegung und
Konsistenz des Tabellen-Renderers mit der eingefrorenen Vorlage 1.0."""

import sys
import unittest

sys.path.insert(0, "apps/worker/src")

from worker import deterministic, render  # noqa: E402


SEQ_TEXT = (
    "S001 (S00, 00:00:34): Ich meine, das ist wichtig.\n"
    "S002 (S00, 00:00:40): Das läuft bei mir so ab."
)

PASS_A_NEU = {
    "saetze": [
        {
            "satz_id": "S001",
            "pragmatik": {
                "positionierung": "Selbstauskunft mit Anker: (S001: \"Ich meine\")",
                "gespraechsmacht": "kein auffaelliger Befund",
                "ko_konstruktion": "kein auffaelliger Befund",
                "provokiertheit": "kein auffaelliger Befund",
            },
            "syntaktik": {
                "satzbau": "Parataxe: (S001: \"Ich meine, das ist wichtig.\")",
                "tempus": "Präsens: (S001: \"ist\")",
                "pauzen_nonverbal": "kein auffaelliger Befund",
                "sprechhandlung": "Abschwächung: (S001: \"Ich meine\")",
            },
            "semantik": {
                "wortfelder": "Bewertung: (S001: \"wichtig\")",
                "brueche_kollisionen": "kein auffaelliger Befund",
                "metaphern_bilder": "kein auffaelliger Befund",
            },
            "variationsprobe": "Alternativ wäre \"Ich finde das wichtig\" möglich.",
            "erste_vage_lesart": "offene Vorstufe: abwägende Positionierung",
        },
        {
            "satz_id": "S002",
            "pragmatik": {
                "positionierung": "kein auffaelliger Befund",
                "gespraechsmacht": "kein auffaelliger Befund",
                "ko_konstruktion": "kein auffaelliger Befund",
                "provokiertheit": "kein auffaelliger Befund",
            },
            "syntaktik": {
                "satzbau": "Aussage mit Ortsangabe: (S002: \"bei mir\")",
                "tempus": "Präsens: (S002: \"läuft\")",
                "pauzen_nonverbal": "kein auffaelliger Befund",
                "sprechhandlung": "kein auffaelliger Befund",
            },
            "semantik": {
                "wortfelder": "Prozess: (S002: \"ab\")",
                "brueche_kollisionen": "kein auffaelliger Befund",
                "metaphern_bilder": "kein auffaelliger Befund",
            },
            "variationsprobe": "Alternativ: \"Das mache ich immer so\".",
            "erste_vage_lesart": "offene Vorstufe: Routinisierung",
        },
    ]
}

BEISPIEL_SEKTION = """## Sequenz 1 (S001-S002), 00:00:34-00:00:40

### Feinanalyse je Satz

| Satz | Pragmatik | Syntaktik | Semantik | Variationsprobe | Erste Lesart |
| --- | --- | --- | --- | --- | --- |
| S001 | positionierung: unspezifisch | satzbau: vage | wortfelder: unklar | Alternativ | offen |
| S002 | positionierung: unklar | satzbau: diffus | wortfelder: unbestimmt | Alternativ | offen |

### Heuristische Tiefenanalyse

- **Agency/Empowerment:** kein Anhaltspunkt

### Pruefung (Pass C)

**Deterministische Pruefung:** 4 Befund(e).

- ZITAT (S001, Feld: semantik.wortfelder): "nicht im Text"

**Gesamturteil:** UEBERARBEITEN
"""


def _redaktion(pass_a):
    return deterministic.pruefe_redaktion(pass_a, SEQ_TEXT, ["S001", "S002"])


class PruefeRedaktionTest(unittest.TestCase):
    def test_redaktion_ok(self):
        r = _redaktion(PASS_A_NEU)
        self.assertTrue(r["struktur_ok"])
        self.assertEqual(r["det"]["anzahl"], 0, r["det"]["befunde"])
        self.assertTrue(r["ok"])

    def test_zitat_abweichung_wird_gefunden(self):
        pass_a = {
            "saetze": [
                {
                    **PASS_A_NEU["saetze"][0],
                    "semantik": {
                        **PASS_A_NEU["saetze"][0]["semantik"],
                        "wortfelder": "Bewertung: (S001: \"völlig falsch zitiert\")",
                    },
                },
                PASS_A_NEU["saetze"][1],
            ]
        }
        r = _redaktion(pass_a)
        self.assertFalse(r["ok"])
        self.assertTrue(any(b["typ"] == "ZITAT" for b in r["det"]["befunde"]))

    def test_floskel_wird_gefunden(self):
        pass_a = {
            "saetze": [
                {
                    **PASS_A_NEU["saetze"][0],
                    "semantik": {
                        **PASS_A_NEU["saetze"][0]["semantik"],
                        "wortfelder": "legitimiert die Aussage: (S001: \"wichtig\")",
                    },
                },
                PASS_A_NEU["saetze"][1],
            ]
        }
        r = _redaktion(pass_a)
        self.assertFalse(r["ok"])
        self.assertTrue(
            any(b["typ"] in ("FLOSKEL", "KONTAMINATION") for b in r["det"]["befunde"])
        )

    def test_satz_reihenfolge_gewahrt(self):
        pass_a = {"saetze": [PASS_A_NEU["saetze"][1], PASS_A_NEU["saetze"][0]]}
        r = _redaktion(pass_a)
        self.assertFalse(r["struktur_ok"])
        self.assertFalse(r["ok"])

    def test_fehlendes_feld_wird_gefunden(self):
        satz = {k: v for k, v in PASS_A_NEU["saetze"][0].items() if k != "semantik"}
        pass_a = {"saetze": [satz, PASS_A_NEU["saetze"][1]]}
        r = _redaktion(pass_a)
        self.assertFalse(r["struktur_ok"])
        self.assertTrue(any("semantik" in f["detail"] for f in r["struktur_fehler"]))

    def test_lese_det_anzahl(self):
        self.assertEqual(deterministic.lese_det_anzahl(BEISPIEL_SEKTION), 4)
        self.assertEqual(deterministic.lese_det_anzahl("ohne Zeile"), 0)


class RenderRedaktionTest(unittest.TestCase):
    def test_zerlege_sektion_roundtrip(self):
        z = render.zerlege_sektion(BEISPIEL_SEKTION)
        self.assertEqual(z["satz_ids"], ["S001", "S002"])
        wieder = "\n".join([z["vor"], z["tabelle"], z["nach"]]).rstrip("\n")
        self.assertEqual(wieder, BEISPIEL_SEKTION.rstrip("\n"))

    def test_tabelle_identisch_mit_vorlage_1_0(self):
        """render_feinanalyse_tabelle muss dieselbe Tabelle erzeugen wie der
        eingefrorene Renderer render_sequenz (Vorlage 1.0)."""
        pass_b = {
            "heuristik": {},
            "alternativ_lesarten": [],
            "plausibilitaetspruefung": {},
            "sinnstruktur": {},
            "codes": [],
        }
        original = render.render_sequenz(
            seq_id=1,
            pass_a=PASS_A_NEU,
            pass_b=pass_b,
            pass_c=None,
            det=None,
            satz_spanne="S001-S002",
            zeit_spanne="00:00:34-00:00:40",
        )
        z = render.zerlege_sektion(original)
        neu = render.render_feinanalyse_tabelle(PASS_A_NEU)
        self.assertEqual(z["tabelle"], neu)

    def test_redigiere_sektion_erhaelt_rest(self):
        anhang = render.render_redaktion_anhang(
            [{"typ": "FLOSKEL", "satz_id": "S001", "von": "alt", "nach": "neu"}],
            _redaktion(PASS_A_NEU),
            4,
        )
        sektion_neu = render.redigiere_sektion(
            BEISPIEL_SEKTION, PASS_A_NEU, anhang
        )
        # Heuristik- und Pruefungs-Abschnitt unveraendert uebernommen
        self.assertIn("### Heuristische Tiefenanalyse", sektion_neu)
        self.assertIn("**Gesamturteil:** UEBERARBEITEN", sektion_neu)
        # Alte Tabelle ersetzt, neue enthalten, Anhang angehaengt
        self.assertNotIn("positionierung: unspezifisch", sektion_neu)
        self.assertIn("Selbstauskunft mit Anker", sektion_neu)
        self.assertIn("### Redaktion (Pass R)", sektion_neu)
        self.assertIn("vorher: 4", sektion_neu)
        self.assertIn("**FLOSKEL** (S001): alt -> neu", sektion_neu)

    def test_anhang_ohne_aenderungen(self):
        anhang = render.render_redaktion_anhang([], _redaktion(PASS_A_NEU), 0)
        self.assertIn("Keine Aenderungen dokumentiert.", anhang)



class KorrekturAnhangTest(unittest.TestCase):
    def test_offene_befunde_im_anhang(self):
        pruefung = {
            "ok": False,
            "struktur_ok": True,
            "struktur_fehler": [],
            "det": {
                "ok": False,
                "anzahl": 1,
                "befunde": [
                    {"typ": "ZITAT", "satz_id": "S001", "feld": "semantik.wortfelder", "zitat": "nicht im Text"}
                ],
            },
        }
        anhang = render.render_redaktion_anhang([], pruefung, 4)
        self.assertIn("**Offene Befunde nach Redaktion:**", anhang)
        self.assertIn("ZITAT (S001, Feld: semantik.wortfelder): nicht im Text", anhang)

    def test_keine_offenen_befunde(self):
        anhang = render.render_redaktion_anhang([], _redaktion(PASS_A_NEU), 0)
        self.assertNotIn("**Offene Befunde nach Redaktion:**", anhang)


class KorrekturPromptTest(unittest.TestCase):
    def test_korrekturprompt_platzhalter(self):
        from worker import prompts as p
        self.assertIn("{{ det_json }}", p.REDAKTION_KORREKTUR_PROMPT)
        self.assertIn("KORREKTURRUNDE", p.REDAKTION_KORREKTUR_PROMPT)


if __name__ == "__main__":
    unittest.main()
