import gzip
import json
import math
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import Seltenheitsgewichtung_geordnet as gewichtung


class SeltenheitsgewichtungGeordnetTests(unittest.TestCase):
    def setUp(self):
        self.erra = gewichtung.TEXTS[0][1]
        self.theodizee = gewichtung.TEXTS[1][1]
        self.eintraege = [
            {
                "text": self.erra,
                "woerter": [
                    {"lemma": ["häufig I", "selten I"]},
                    {"lemma": ["häufig I"]},
                ],
            },
            {"text": self.erra, "woerter": [{"lemma": ["häufig I"]}]},
            {"text": self.theodizee, "woerter": [{"lemma": ["theo I"]}]},
        ]

    def test_zaehlt_lemma_je_zeile_und_trennt_texte(self):
        statistiken = gewichtung.zaehle_lemmahaeufigkeiten(self.eintraege)
        erra_haeufigkeiten, erra_zeilen = statistiken[self.erra]
        self.assertEqual(erra_zeilen, 2)
        self.assertEqual(erra_haeufigkeiten, {"häufig I": 2, "selten I": 1})
        self.assertEqual(statistiken[self.theodizee][0], {"theo I": 1})

    def test_ordnet_nach_absteigender_haeufigkeit(self):
        werte = gewichtung.sortiere_lemmas(
            Counter({"selten I": 1, "häufig I": 2}), 2
        )
        self.assertEqual([wert[0] for wert in werte], ["häufig I", "selten I"])
        self.assertAlmostEqual(werte[1][2], math.log(2))

    def test_svg_enthaelt_beide_diagramme_lemma_und_haeufigkeit(self):
        statistiken = gewichtung.zaehle_lemmahaeufigkeiten(self.eintraege)
        with tempfile.TemporaryDirectory() as verzeichnis:
            pfad = Path(verzeichnis) / "erra_theodizee.svg"
            gewichtung.schreibe_svg(pfad, statistiken)
            inhalt = pfad.read_text(encoding="utf-8")
        self.assertIn("## I.5 Erra and Išum", inhalt)
        self.assertIn("## II.1 The Babylonian Theodicy", inhalt)
        self.assertIn("häufig I", inhalt)
        self.assertIn(">2 | Gewicht: 0.000</text>", inhalt)
        self.assertIn("1 | Gewicht: 0.693", inhalt)
        self.assertIn("-ln(relative Häufigkeit)", inhalt)

    def test_main_schreibt_ausgabe_und_svg_aus_gzip_jsonl(self):
        with tempfile.TemporaryDirectory() as verzeichnis:
            ordner = Path(verzeichnis)
            eingabe = ordner / "daten.jsonl.gz"
            ausgabe = ordner / "Seltenheitsgewichtung_offline.txt"
            grafik = ordner / "grafiken"
            with gzip.open(eingabe, "wt", encoding="utf-8") as datei:
                for eintrag in self.eintraege:
                    datei.write(json.dumps(eintrag, ensure_ascii=False) + "\n")

            gewichtung.main(eingabe, ausgabe, grafik)

            text = ausgabe.read_text(encoding="utf-8")
            self.assertLess(text.index("häufig I\t2"), text.index("selten I\t1"))
            self.assertIn("häufig I\t2\t0.000000", text)
            self.assertIn("selten I\t1\t0.693147", text)
            self.assertIn("## I.5 Erra and Išum", text)
            self.assertIn("## II.1 The Babylonian Theodicy", text)
            self.assertTrue((grafik / "erra_theodizee.svg").is_file())


if __name__ == "__main__":
    unittest.main()
