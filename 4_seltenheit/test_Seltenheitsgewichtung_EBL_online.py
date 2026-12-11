import gzip
import json
import tempfile
import unittest
from pathlib import Path

import Seltenheitsgewichtung_EBL_online as online


class SeltenheitsgewichtungEBLOnlineTests(unittest.TestCase):
    def setUp(self):
        self.eintraege = [
            {
                "text": "Text A",
                "woerter": [
                    {"lemma": ["häufig I", "selten I"]},
                    {"lemma": ["häufig I"]},
                ],
            },
            {"text": "Text B", "woerter": [{"lemma": ["häufig I"]}]},
            {"text": "Text C", "woerter": []},
        ]

    def test_zaehlt_ueber_alle_texte_je_manuskriptzeile(self):
        statistik = online.zaehle_lemmahaeufigkeiten(self.eintraege)
        self.assertEqual(statistik.datensaetze, 3)
        self.assertEqual(statistik.texte, 3)
        self.assertEqual(statistik.lemmatisierte_zeilen, 2)
        self.assertEqual(statistik.haeufigkeiten, {"häufig I": 2, "selten I": 1})

        ausgabe = "\n".join(online.berechne_ausgabe(statistik))
        self.assertIn("häufig I\t2\t0.000000", ausgabe)
        self.assertIn("selten I\t1\t0.693147", ausgabe)

    def test_main_schreibt_gewuenschte_ausgabedateien(self):
        with tempfile.TemporaryDirectory() as verzeichnis:
            ordner = Path(verzeichnis)
            eingabe = ordner / "ebl.jsonl.gz"
            ausgabe = ordner / "Seltenheit_EBL_online.text"
            grafik = ordner / "grafiken"
            with gzip.open(eingabe, "wt", encoding="utf-8") as datei:
                for eintrag in self.eintraege:
                    datei.write(json.dumps(eintrag, ensure_ascii=False) + "\n")

            online.main(eingabe, ausgabe, grafik)

            self.assertTrue(ausgabe.is_file())
            self.assertTrue((grafik / online.OUTPUT_GRAPHIC).is_file())
            self.assertIn(
                "Seltenheitsgewichtung im gesamten EBL-Korpus",
                ausgabe.read_text(encoding="utf-8"),
            )
            svg = (grafik / online.OUTPUT_GRAPHIC).read_text(encoding="utf-8")
            self.assertIn("selten I", svg)
            self.assertIn("Gewicht: 0.693", svg)


if __name__ == "__main__":
    unittest.main()
