import gzip
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import Seltenheit_Bigramme as bigramme


class SeltenheitBigrammeTests(unittest.TestCase):
    def test_homonyme_werden_erkannt(self):
        self.assertTrue(bigramme.lemma_vorhanden("ina", {"ina I"}))
        self.assertTrue(bigramme.lemma_vorhanden("ša", {"ša I"}))
        self.assertFalse(bigramme.lemma_vorhanden("ina I", {"ina II"}))

    def test_bigramm_zaehlt_gemeinsame_zeilen(self):
        eintraege = [
            {"text": "Test", "woerter": [{"lemma": ["ina I", "ša I"]}]},
            {"text": "Test", "woerter": [{"lemma": ["ina I"]}]},
            {"text": "Andere", "woerter": [{"lemma": ["ina I", "ša I"]}]},
        ]
        with tempfile.TemporaryDirectory() as verzeichnis:
            pfad = Path(verzeichnis) / "daten.jsonl.gz"
            with gzip.open(pfad, "wt", encoding="utf-8") as datei:
                for eintrag in eintraege:
                    datei.write(json.dumps(eintrag) + "\n")
            self.assertEqual(
                bigramme.bigramm_haeufigkeiten(pfad, "Test", "ina", "ša"),
                1,
            )

    def test_bigramme_fuer_mehrere_texte_in_einem_durchlauf(self):
        eintraege = [
            {"text": "Test A", "woerter": [{"lemma": ["ina I", "ša I"]}]},
            {"text": "Test B", "woerter": [{"lemma": ["ina I"]}]},
            {"text": "Test B", "woerter": [{"lemma": ["ina I", "ša I"]}]},
        ]
        with tempfile.TemporaryDirectory() as verzeichnis:
            pfad = Path(verzeichnis) / "daten.jsonl.gz"
            with gzip.open(pfad, "wt", encoding="utf-8") as datei:
                for eintrag in eintraege:
                    datei.write(json.dumps(eintrag) + "\n")
            with mock.patch.object(
                bigramme.gzip, "open", wraps=gzip.open
            ) as gzip_oeffnen:
                haeufigkeiten = bigramme.bigramm_haeufigkeiten_fuer_texte(
                    pfad,
                    {"Text A": "Test A", "Text B": "Test B"},
                    "ina",
                    "ša",
                )
            self.assertEqual(haeufigkeiten, {"Text A": 1, "Text B": 1})
            gzip_oeffnen.assert_called_once()

    def test_bigramm_suche_ignoriert_vokallaenge(self):
        eintraege = [
            {
                "text": "Test",
                "woerter": [{"lemma": ["qātu I"]}, {"lemma": ["asâmu I"]}],
            }
        ]
        with tempfile.TemporaryDirectory() as verzeichnis:
            pfad = Path(verzeichnis) / "daten.jsonl.gz"
            with gzip.open(pfad, "wt", encoding="utf-8") as datei:
                datei.write(json.dumps(eintraege[0], ensure_ascii=False) + "\n")
            self.assertEqual(
                bigramme.bigramm_haeufigkeiten(pfad, "Test", "qatu", "asamu"),
                1,
            )

    def test_formatiert_absolute_und_relative_haeufigkeit(self):
        antwort = bigramme.formatiere_antwort(
            "ina",
            "ša",
            {"Text": 2},
            {"Text": 10},
        )
        self.assertIn("absolut 2 Zeilen, relative Häufigkeit 0.200000 (2/10)", antwort)
        self.assertIn("relative Seltenheit 1.609438 (-ln(2/10))", antwort)

    def test_schreibt_svg_mit_achsen_und_letztem_bigramm(self):
        with tempfile.TemporaryDirectory() as verzeichnis:
            pfad = Path(verzeichnis) / "Lemmapaare_output.svg"
            bigramme.schreibe_svg(
                pfad,
                "ina",
                "ša",
                {"Text A": 2, "Text B": 1},
                {"Text A": 10, "Text B": 20},
            )
            inhalt = pfad.read_text(encoding="utf-8")
            self.assertIn("Bigramm: ina + ša", inhalt)
            self.assertIn("relative Seltenheit", inhalt)
            self.assertIn("Eingabetext", inhalt)
            self.assertIn("Absolute Bigramm-Häufigkeit (Zeilen)", inhalt)
            self.assertIn("rel. Häufigkeit: 0.200", inhalt)
            self.assertIn("relative Seltenheit: 2.996", inhalt)

    def test_speichert_alle_abfragen_und_letzte_grafik_nach_ende(self):
        with tempfile.TemporaryDirectory() as verzeichnis:
            ordner = Path(verzeichnis)
            report = ordner / "Seltenheit_Lemmatapaare.txt"
            grafik = ordner / "Lemmapaare_output.svg"
            with (
                mock.patch.object(
                    bigramme,
                    "lese_statistiken",
                    return_value=(
                        {
                            "I.5 Erra and Išum": {},
                            "II.1 The Babylonian Theodicy": {},
                        },
                        {
                            "I.5 Erra and Išum": 10,
                            "II.1 The Babylonian Theodicy": 20,
                        },
                    ),
                ),
                mock.patch.object(
                    bigramme,
                    "bigramm_haeufigkeiten_fuer_texte",
                    return_value={
                        "I.5 Erra and Išum": 2,
                        "II.1 The Babylonian Theodicy": 0,
                    },
                ),
                mock.patch(
                    "builtins.input", side_effect=["ina", "ša", "ende"]
                ),
            ):
                bigramme.main(
                    ausgabedatei=ordner / "input.txt",
                    korpus=ordner / "corpus.gz",
                    grafik=grafik,
                    bericht=report,
                )

            inhalt = report.read_text(encoding="utf-8")
            self.assertIn("Abfrage 1: ina + ša", inhalt)
            self.assertIn(
                "I.5 Erra and Išum\t2\t0.200000\t1.609438",
                inhalt,
            )
            self.assertIn(
                "II.1 The Babylonian Theodicy\t0\t0.000000\tnicht definiert",
                inhalt,
            )
            self.assertTrue(grafik.is_file())


if __name__ == "__main__":
    unittest.main()
