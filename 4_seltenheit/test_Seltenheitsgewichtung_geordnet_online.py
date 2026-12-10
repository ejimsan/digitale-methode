import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import Seltenheitsgewichtung_geordnet_online as online


def api_kapitel(lemma):
    return {
        "lines": [
            {
                "number": "1",
                "variants": [
                    {
                        "manuscripts": [
                            {
                                "manuscriptId": 10,
                                "number": "1",
                                "atfTokens": [
                                    {"uniqueLemma": [lemma, lemma]},
                                    {"uniqueLemma": ["selten I"]},
                                ],
                            }
                        ]
                    },
                    {
                        "manuscripts": [
                            {
                                "manuscriptId": 10,
                                "number": "1",
                                "atfTokens": [{"uniqueLemma": [lemma]}],
                            }
                        ]
                    },
                ],
            },
            {
                "number": "2",
                "variants": [
                    {
                        "manuscripts": [
                            {
                                "manuscriptId": 10,
                                "number": "2",
                                "atfTokens": [{"uniqueLemma": [lemma]}],
                            }
                        ]
                    }
                ],
            },
        ]
    }


class SeltenheitsgewichtungGeordnetOnlineTests(unittest.TestCase):
    def test_api_lemmas_werden_nach_manuskriptzeile_gezählt(self):
        text_id = online.API_CHAPTERS[0][1]
        eintraege = online.manuskriptzeilen_aus_kapitel(
            api_kapitel("häufig I"), text_id
        )
        statistiken = online.offline.zaehle_lemmahaeufigkeiten(
            eintraege
            + online.manuskriptzeilen_aus_kapitel(
                api_kapitel("theo I"), online.API_CHAPTERS[1][1]
            )
        )
        haeufigkeiten, zeilen = statistiken[text_id]
        self.assertEqual(zeilen, 2)
        self.assertEqual(haeufigkeiten, {"häufig I": 2, "selten I": 1})

    def test_kapitel_url_kodiert_stage_und_kapitelname(self):
        url = online.kapitel_url("https://example.test/api/", "1", "5", "I")
        self.assertEqual(
            url,
            "https://example.test/api/texts/L/1/5/"
            "chapters/Standard%20Babylonian/I",
        )

    def test_main_schreibt_nur_online_dateinamen(self):
        with tempfile.TemporaryDirectory() as verzeichnis:
            ordner = Path(verzeichnis)
            ausgabe = ordner / "Seltenheitsgewichtung_online.txt"
            grafik = ordner / "grafiken"
            with patch.object(
                online,
                "lese_kapitel",
                side_effect=[api_kapitel("häufig I"), api_kapitel("theo I")],
            ):
                online.main(
                    ausgabe=ausgabe,
                    grafik_verzeichnis=grafik,
                )

            self.assertTrue(ausgabe.is_file())
            self.assertTrue((grafik / "erra_theodizee_onlin.svg").is_file())
            self.assertIn("Seltenheitsgewicht", ausgabe.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
