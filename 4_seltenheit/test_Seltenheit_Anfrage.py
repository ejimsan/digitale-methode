import tempfile
import unittest
from pathlib import Path

import Seltenheit_Anfrage as anfrage


AUSGABE = """\
## Text A
Ausgewertete lemmatisierte Manuskriptzeilen: 10
Lemma\tZeilen\tSeltenheitsgewicht
foo I\t2\t1.609438

## Text B
Ausgewertete lemmatisierte Manuskriptzeilen: 20
Lemma\tZeilen\tSeltenheitsgewicht
foo I\t5\t1.386294
"""


class SeltenheitAnfrageTests(unittest.TestCase):
    def test_liest_texte_und_haeufigkeiten(self):
        with tempfile.TemporaryDirectory() as verzeichnis:
            pfad = Path(verzeichnis) / "Seltenheitsgewichtung_offline.txt"
            pfad.write_text(AUSGABE, encoding="utf-8")
            self.assertEqual(
                anfrage.lese_ausgabe(pfad),
                {"Text A": {"foo I": 2}, "Text B": {"foo I": 5}},
            )
            self.assertEqual(
                anfrage.zeilenzahlen_aus_ausgabe(pfad),
                {"Text A": 10, "Text B": 20},
            )

    def test_formatiert_absolute_und_relative_haeufigkeit(self):
        antwort = anfrage.formatiere_antwort(
            "foo I",
            {"Text A": {"foo I": 2}, "Text B": {"foo I": 5}},
            {"Text A": 10, "Text B": 20},
        )
        self.assertIn(
            "absolut 2 Zeilen, relative Häufigkeit 0.200000 (2/10), "
            "Seltenheitsgewicht -ln(relative Häufigkeit) 1.609438",
            antwort,
        )
        self.assertIn(
            "absolut 5 Zeilen, relative Häufigkeit 0.250000 (5/20), "
            "Seltenheitsgewicht -ln(relative Häufigkeit) 1.386294",
            antwort,
        )

    def test_basisform_findet_homonymnummer(self):
        haeufigkeiten = {"ina I": 63, "ina II": 2}
        self.assertEqual(anfrage.finde_haeufigkeit("ina", haeufigkeiten), 65)
        self.assertEqual(anfrage.finde_haeufigkeit("ina I", haeufigkeiten), 63)

    def test_vollstaendiges_lemma_ist_unabhaengig_von_grossschreibung(self):
        self.assertEqual(
            anfrage.finde_haeufigkeit("INA ii", {"ina I": 63, "ina II": 2}),
            2,
        )

    def test_unicode_basisform_findet_homonymnummer(self):
        self.assertEqual(anfrage.finde_haeufigkeit("ša", {"ša I": 74}), 74)

    def test_suche_ignoriert_vokallaenge_mit_makron_und_zirkumflex(self):
        self.assertEqual(anfrage.finde_haeufigkeit("qatu", {"qātu I": 12}), 12)
        self.assertEqual(anfrage.finde_haeufigkeit("asamu", {"asāmu I": 5}), 5)
        self.assertEqual(anfrage.finde_haeufigkeit("asamu", {"asâmu I": 4}), 4)
        self.assertEqual(anfrage.finde_haeufigkeit("qātu", {"qatu I": 3}), 3)
        self.assertIsNone(anfrage.finde_haeufigkeit("s", {"š I": 1}))

    def test_suche_ist_unabhaengig_von_gross_und_kleinschreibung(self):
        self.assertEqual(anfrage.finde_haeufigkeit("erra", {"Erra I": 48}), 48)

    def test_nicht_gefunden(self):
        antwort = anfrage.formatiere_antwort(
            "fehlt", {"Text A": {"foo I": 2}}, {"Text A": 10}
        )
        self.assertIn("Text A: nicht gefunden", antwort)


if __name__ == "__main__":
    unittest.main()
