"""Tests fuer den Praeprozessor: Turn-Parsing, Satztrennung,
Interaktionsfelder, Sequenzierung. Fixture nach dem Kenth-Transkript
(noScribe-Format), Korrekturen wie in der Arbeitsfassung kenth-korrigiert."""

import sys
import unittest

sys.path.insert(0, "apps/worker/src")

from worker.preprocess import (  # noqa: E402
    baue,
    baue_saetze,
    parse_turns,
    sequenziere,
    sequenz_text,
    split_saetze,
)

FIXTURE = """Kopfzeile die verworfen wird
Transkribiert mit noScribe Vers. 0.5
S00 [00:00:34]: Ich meine, ich bin ueber Facebook, sind Zeitungen auf mich aufmerksam geworden. Ueber Facebook kamen dann teilweise auch Anfragen vom Fernsehen, z. B. vom NDR. Und da finde ich das eigentlich ganz sinnvoll, wenn man das dann auch ausnutzen kann. (...)
S02 [00:01:15]: Das Ausnutzen klingt interessant. Hätte es für dich noch andere Zugänge gegeben, also z. B. ueber Vereine? (.)
S00 [00:01:32]: Nee, also auch ueber Mundpropaganda zum Beispiel. Ich bin ja viel unterwegs auf Benefiz-Events und
S02 [00:02:52]: viele Kontakte habe. Das hat sich entwickelt mit der Zeit?
S00 [00:03:02]: Ja, von Facebook ueber Veranstaltungen. (...)
"""


class TestParseTurns(unittest.TestCase):
    def test_kopfzeilen_verworfen(self):
        turns = parse_turns(FIXTURE)
        self.assertEqual(len(turns), 5)
        self.assertEqual(turns[0]["sprecher"], "S00")
        self.assertEqual(turns[0]["zeitmarke"], "00:00:34")
        self.assertEqual(turns[4]["turn_id"], 5)

    def test_fortsetzungszeile_angehaengt(self):
        turns = parse_turns(
            "S00 [00:01:32]: Nee, also auch ueber\nMundpropaganda zum Beispiel."
        )
        self.assertIn("Mundpropaganda", turns[0]["inhalt"])


class TestSplitSaetze(unittest.TestCase):
    def test_abkuerzung_geschuetzt(self):
        saetze = split_saetze("Das gilt z. B. fuer NDR. Und mehr.")
        self.assertEqual(len(saetze), 2)

    def test_pausenmarker_kein_satzende(self):
        saetze = split_saetze("Erstes. (...) Zweites.")
        self.assertEqual(saetze, ["Erstes. (...)", "Zweites."])

    def test_kleinbuchstabe_fortsetzung(self):
        saetze = split_saetze("Erstes. und noch was. Zweites.")
        self.assertEqual(len(saetze), 2)


class TestBaueSaetze(unittest.TestCase):
    def setUp(self):
        self.saetze = baue_saetze(parse_turns(FIXTURE))

    def test_fortlaufende_nummerierung(self):
        ids = [s.satz_id for s in self.saetze]
        self.assertEqual(ids[0], "S001")
        self.assertEqual(len(ids), len(set(ids)))

    def test_satzabbruch_erkannt(self):
        # Der Turn endet mit "Benefiz-Events und" ohne Schlusszeichen.
        abbrueche = [s for s in self.saetze if s.abbruch]
        self.assertTrue(any("Benefiz-Events" in s.text for s in abbrueche))

    def test_satzergaenzung_erkannt(self):
        # S02 beginnt kleingeschrieben "viele Kontakte habe." und
        # vollendet den abgebrochenen Satz von S00.
        erg = [s for s in self.saetze if s.ergaenzungsverdacht]
        self.assertEqual(len(erg), 1)
        self.assertEqual(erg[0].sprecher, "S02")
        self.assertTrue(erg[0].text.startswith("viele Kontakte"))


class TestSequenziere(unittest.TestCase):
    def test_fenster_min_max(self):
        saetze = baue_saetze(parse_turns(FIXTURE))
        sequenzen = sequenziere(saetze, max_saetze=3, min_saetze=2)
        for q in sequenzen:
            self.assertLessEqual(len(q.saetze), 3)
        self.assertEqual(
            sum(len(q.saetze) for q in sequenzen), len(saetze)
        )

    def test_manuelle_grenzen(self):
        saetze = baue_saetze(parse_turns(FIXTURE))
        sequenzen = sequenziere(saetze, grenzen=[2, 4])
        self.assertEqual(len(sequenzen), 3)
        self.assertEqual([len(q.saetze) for q in sequenzen], [2, 2, len(saetze) - 4])
        self.assertEqual(sequenzen[0].satz_spanne, "S001-S002")

    def test_obergrenze_25(self):
        text = "\n".join(
            f"S00 [00:00:00]: Satz Nummer {i} ist einfach." for i in range(60)
        )
        daten = baue(text, max_saetze=99)
        for q in daten["sequenzen"]:
            self.assertLessEqual(len(q["saetze"]), 25)


class TestSequenzText(unittest.TestCase):
    def test_format_mit_merkmalen(self):
        saetze = baue_saetze(parse_turns(FIXTURE))
        sequenzen = sequenziere(saetze, max_saetze=99)
        text = sequenz_text(sequenzen[0])
        self.assertIn("S001 (S00, 00:00:34): Ich meine", text)
        self.assertIn("Satzabbruch", text)
        self.assertIn("Satzergaenzung", text)


class TestBaue(unittest.TestCase):
    def test_ergebnisdict(self):
        daten = baue(FIXTURE)
        self.assertEqual(daten["anzahl_turns"], 5)
        self.assertEqual(daten["anzahl_saetze"], len(daten["saetze"]))
        self.assertGreaterEqual(daten["anzahl_sequenzen"], 1)
        import json

        json.dumps(daten, ensure_ascii=False)


class TestOffsets(unittest.TestCase):
    """Blockweise Laeufe: globale Nummerierung ueber satz_offset/seq_offset."""

    def test_satz_offset(self):
        turns = parse_turns(
            "S00 [00:00:00]: Erster Satz. Zweiter Satz."
        )
        saetze = baue_saetze(turns, satz_offset=239)
        self.assertEqual([s.satz_id for s in saetze], ["S240", "S241"])

    def test_seq_offset(self):
        turns = parse_turns(
            "S00 [00:00:00]: Erster Satz. Zweiter Satz."
        )
        saetze = baue_saetze(turns)
        seqs = sequenziere(saetze, seq_offset=11)
        self.assertEqual(len(seqs), 1)
        self.assertEqual(seqs[0].seq_id, 12)

    def test_baue_mit_offsets(self):
        daten = baue(
            "S00 [00:00:00]: Erster Satz. Zweiter Satz.",
            satz_offset=12,
            seq_offset=3,
        )
        seq = daten["sequenzen"][0]
        self.assertEqual(seq["seq_id"], 4)
        self.assertEqual(seq["satz_spanne"], "S013-S014")
        self.assertIn("S013 (S00, 00:00:00): Erster Satz", seq["text"])


if __name__ == "__main__":
    unittest.main()
