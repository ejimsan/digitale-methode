"""Erstellt die Seltenheitsauswertung für den gesamten EBL-Korpus."""

from __future__ import annotations

import argparse
import html
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import Seltenheitsgewichtung_geordnet as offline


DEFAULT_INPUT = offline.DEFAULT_INPUT
DEFAULT_OUTPUT = Path(__file__).resolve().parent / "Seltenheit_EBL_online.text"
DEFAULT_GRAPHICS = Path(__file__).resolve().parent
OUTPUT_GRAPHIC = "Seltenheit_EBL_online.svg"


@dataclass
class Korpusstatistik:
    haeufigkeiten: Counter[str]
    lemmatisierte_zeilen: int
    datensaetze: int
    texte: int


def zaehle_lemmahaeufigkeiten(eintraege: Iterable[dict]) -> Korpusstatistik:
    """Zählt Lemmata über alle Texte, höchstens einmal je Manuskriptzeile."""
    haeufigkeiten: Counter[str] = Counter()
    texte = set()
    datensaetze = 0
    lemmatisierte_zeilen = 0

    for eintrag in eintraege:
        datensaetze += 1
        text_id = eintrag.get("text")
        if text_id:
            texte.add(text_id)
        lemmas = offline.lemmas_der_zeile(eintrag)
        if lemmas:
            lemmatisierte_zeilen += 1
            haeufigkeiten.update(lemmas)

    if not lemmatisierte_zeilen:
        raise ValueError("Der EBL-Korpus enthält keine lemmatisierten Zeilen.")
    return Korpusstatistik(
        haeufigkeiten, lemmatisierte_zeilen, datensaetze, len(texte)
    )


def berechne_ausgabe(statistik: Korpusstatistik) -> list[str]:
    """Formatiert die Häufigkeiten und Seltenheitsgewichte des Gesamtkorpus."""
    werte = offline.sortiere_lemmas(
        statistik.haeufigkeiten, statistik.lemmatisierte_zeilen
    )
    ausgabe = [
        "Seltenheitsgewichtung im gesamten EBL-Korpus",
        "Datenquelle: daten/ebl_korpus_manuskripte.jsonl.gz (Korpusmomentaufnahme)",
        "Gezählt wird jedes Lemma höchstens einmal pro lemmatisierter Manuskriptzeile.",
        "Seltenheitsgewicht: -ln(relative Häufigkeit), relativ zu allen lemmatisierten Manuskriptzeilen.",
        "Sortierung: absteigende Häufigkeit; bei Gleichstand alphabetisch.",
        f"Datensätze im Korpus: {statistik.datensaetze}",
        f"Texte im Korpus: {statistik.texte}",
        f"Ausgewertete lemmatisierte Manuskriptzeilen: {statistik.lemmatisierte_zeilen}",
        f"Anzahl verschiedener Lemmata: {len(werte)}",
        "",
        "Lemma\tHäufigkeit (Zeilen)\tSeltenheitsgewicht",
        "---------------------------------------------------",
    ]
    ausgabe.extend(
        f"{lemma}\t{anzahl}\t{gewicht:.6f}"
        for lemma, anzahl, gewicht in werte
    )
    return ausgabe + [""]


def schreibe_svg(pfad: Path, statistik: Korpusstatistik) -> None:
    """Schreibt ein horizontales Balkendiagramm für alle Korpuslemmata."""
    breite = 1400
    rand_links = 300
    balkenbreite_max = 820
    zeilenhoehe = 18
    start_y = 108
    werte = offline.sortiere_lemmas(
        statistik.haeufigkeiten, statistik.lemmatisierte_zeilen
    )
    hoehe = start_y + len(werte) * zeilenhoehe + 35
    max_haeufigkeit = max(statistik.haeufigkeiten.values())
    svg = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{breite}" height="{hoehe}" viewBox="0 0 {breite} {hoehe}">',
        "<title>Lemmahäufigkeiten im gesamten EBL-Korpus</title>",
        "<desc>Horizontales Balkendiagramm mit allen Lemmata, absoluter Häufigkeit und Seltenheitsgewicht -ln(relative Häufigkeit).</desc>",
        '<style>text { font-family: sans-serif; fill: #222; } .title { font-size: 20px; font-weight: bold; } .subtitle { font-size: 13px; } .label { font-size: 12px; } .value { font-size: 11px; } .bar { fill: #4c78a8; } .axis { stroke: #555; stroke-width: 1; }</style>',
        f'<text x="{rand_links}" y="30" class="title">Seltenheitsgewichtung im gesamten EBL-Korpus</text>',
        f'<text x="{rand_links}" y="53" class="subtitle">{statistik.lemmatisierte_zeilen} lemmatisierte Manuskriptzeilen · {len(werte)} verschiedene Lemmata</text>',
        f'<text x="{rand_links}" y="75" class="subtitle">Balken: absolute Häufigkeit; Beschriftung: Häufigkeit | Seltenheitsgewicht -ln(relative Häufigkeit)</text>',
    ]
    for index, (lemma, anzahl, gewicht) in enumerate(werte):
        y = start_y + index * zeilenhoehe
        balkenbreite = max(1, round(anzahl / max_haeufigkeit * balkenbreite_max))
        svg.extend(
            [
                f'<text x="{rand_links - 10}" y="{y + 13}" text-anchor="end" class="label">{html.escape(lemma)}</text>',
                f'<rect x="{rand_links}" y="{y + 2}" width="{balkenbreite}" height="12" class="bar"/>',
                f'<text x="{rand_links + balkenbreite + 6}" y="{y + 13}" class="value">{anzahl} | Gewicht: {gewicht:.3f}</text>',
            ]
        )
    achsen_y = start_y + len(werte) * zeilenhoehe
    svg.extend(
        [
            f'<line x1="{rand_links}" y1="{start_y - 4}" x2="{rand_links}" y2="{achsen_y}" class="axis"/>',
            "</svg>",
            "",
        ]
    )
    pfad.write_text("\n".join(svg), encoding="utf-8", newline="\n")


def main(
    eingabe: Path = DEFAULT_INPUT,
    ausgabe: Path = DEFAULT_OUTPUT,
    grafik_verzeichnis: Path = DEFAULT_GRAPHICS,
) -> None:
    """Schreibt Textausgabe und SVG aus der EBL-Korpusmomentaufnahme."""
    statistik = zaehle_lemmahaeufigkeiten(offline.lese_zeilen(eingabe))
    ausgabe.parent.mkdir(parents=True, exist_ok=True)
    ausgabe.write_text(
        "\n".join(berechne_ausgabe(statistik)), encoding="utf-8", newline="\n"
    )
    grafik_verzeichnis.mkdir(parents=True, exist_ok=True)
    schreibe_svg(grafik_verzeichnis / OUTPUT_GRAPHIC, statistik)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--eingabe", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--ausgabe", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--grafik-verzeichnis", type=Path, default=DEFAULT_GRAPHICS)
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    main(args.eingabe, args.ausgabe, args.grafik_verzeichnis)
