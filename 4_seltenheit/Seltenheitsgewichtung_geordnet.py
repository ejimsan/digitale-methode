"""Erstellt eine Häufigkeitsliste und SVG-Diagramme für Erra und die Theodizee."""

from __future__ import annotations

import argparse
import gzip
import html
import json
import math
from collections import Counter
from pathlib import Path
from typing import Iterable


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "daten" / "ebl_korpus_manuskripte.jsonl.gz"
DEFAULT_OUTPUT = Path(__file__).resolve().parent / "Seltenheitsgewichtung_offline.txt"
DEFAULT_GRAPHICS = Path(__file__).resolve().parent
OUTPUT_GRAPHIC = "erra_theodizee.svg"
TEXTS = (
    ("## I.5 Erra and Išum", "L 1.0.5.0 Standard Babylonian I"),
    ("## II.1 The Babylonian Theodicy", "L 2.1 Standard Babylonian -"),
)


def lese_zeilen(pfad: Path) -> Iterable[dict]:
    """Liest JSONL-Datensätze aus einer gzip-komprimierten Datei."""
    with gzip.open(pfad, "rt", encoding="utf-8") as datei:
        for nummer, text in enumerate(datei, 1):
            if not text.strip():
                continue
            try:
                yield json.loads(text)
            except json.JSONDecodeError as fehler:
                raise ValueError(f"Ungültiges JSON in {pfad}, Zeile {nummer}") from fehler


def lemmas_der_zeile(eintrag: dict) -> set[str]:
    """Gibt die unterschiedlichen, gültigen Lemmata einer Manuskriptzeile zurück."""
    return {
        lemma
        for wort in eintrag.get("woerter", [])
        for lemma in wort.get("lemma", [])
        if isinstance(lemma, str) and lemma
    }


def zaehle_lemmahaeufigkeiten(
    eintraege: Iterable[dict],
) -> dict[str, tuple[Counter[str], int]]:
    """Zählt jedes Lemma höchstens einmal je lemmatisierter Manuskriptzeile."""
    text_ids = {text_id for _, text_id in TEXTS}
    haeufigkeiten = {text_id: Counter() for text_id in text_ids}
    zeilenzahlen = Counter()

    for eintrag in eintraege:
        text_id = eintrag.get("text")
        if text_id not in text_ids:
            continue
        lemmas = lemmas_der_zeile(eintrag)
        if lemmas:
            zeilenzahlen[text_id] += 1
            haeufigkeiten[text_id].update(lemmas)

    ergebnis = {}
    for _, text_id in TEXTS:
        if not haeufigkeiten[text_id]:
            raise ValueError(f"Der Text {text_id!r} enthält keine lemmatisierten Zeilen.")
        ergebnis[text_id] = (haeufigkeiten[text_id], zeilenzahlen[text_id])
    return ergebnis


def seltenheitsgewicht(haeufigkeit: int, zeilen: int) -> float:
    """Berechnet -ln der relativen Häufigkeit in lemmatisierten Zeilen."""
    if haeufigkeit <= 0 or zeilen <= 0 or haeufigkeit > zeilen:
        raise ValueError("Häufigkeit und Zeilenzahl müssen gültig und positiv sein.")
    if haeufigkeit == zeilen:
        return 0.0
    return -math.log(haeufigkeit / zeilen)


def sortiere_lemmas(
    haeufigkeiten: Counter[str], zeilen: int
) -> list[tuple[str, int, float]]:
    """Sortiert nach absteigender Häufigkeit und berechnet das Seltenheitsgewicht."""
    werte = [
        (lemma, anzahl, seltenheitsgewicht(anzahl, zeilen))
        for lemma, anzahl in haeufigkeiten.items()
    ]
    return sorted(werte, key=lambda wert: (-wert[1], wert[0]))


def berechne_ausgabe(
    statistiken: dict[str, tuple[Counter[str], int]],
) -> list[str]:
    """Formatiert die Häufigkeiten und Seltenheitsgewichte beider Texte."""
    ausgabe = [
        "Seltenheitsgewichtung nach Text",
        "Gezählt wird jedes Lemma höchstens einmal pro lemmatisierter Manuskriptzeile.",
        "Seltenheitsgewicht: -ln(relative Häufigkeit), relativ zu den lemmatisierten Zeilen.",
        "Sortierung: absteigende Häufigkeit; bei Gleichstand alphabetisch.",
    ]
    for titel, text_id in TEXTS:
        haeufigkeiten, zeilen = statistiken[text_id]
        werte = sortiere_lemmas(haeufigkeiten, zeilen)
        ausgabe.extend(
            [
                "",
                titel,
                f"Korpusbezeichnung: {text_id}",
                f"Ausgewertete lemmatisierte Manuskriptzeilen: {zeilen}",
                f"Anzahl verschiedener Lemmata: {len(werte)}",
                "Lemma\tHäufigkeit (Zeilen)\tSeltenheitsgewicht",
                "---------------------------------------------------",
            ]
        )
        ausgabe.extend(
            f"{lemma}\t{anzahl}\t{gewicht:.6f}"
            for lemma, anzahl, gewicht in werte
        )
    return ausgabe + [""]


def schreibe_svg(
    pfad: Path, statistiken: dict[str, tuple[Counter[str], int]]
) -> None:
    """Schreibt zwei separate horizontale Häufigkeitsdiagramme in eine SVG-Datei."""
    breite = 1400
    rand_links = 270
    balkenbreite_max = 900
    zeilenhoehe = 18
    diagramm_oben = 88
    diagramm_abstand = 42
    diagramm_hoehen = [
        diagramm_oben + len(statistiken[text_id][0]) * zeilenhoehe
        for _, text_id in TEXTS
    ]
    hoehe = sum(diagramm_hoehen) + diagramm_abstand * (len(TEXTS) - 1) + 35
    svg = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{breite}" height="{hoehe}" viewBox="0 0 {breite} {hoehe}">',
        "<title>Lemmahäufigkeiten in Erra and Išum und der Babylonischen Theodizee</title>",
        "<desc>Zwei getrennte Balkendiagramme mit Lemma, absoluter Häufigkeit und Seltenheitsgewicht -ln(relative Häufigkeit).</desc>",
        '<style>text { font-family: sans-serif; fill: #222; } .title { font-size: 20px; font-weight: bold; } .subtitle { font-size: 13px; } .label { font-size: 12px; } .value { font-size: 11px; } .bar { fill: #4c78a8; } .bar-alt { fill: #f58518; } .axis { stroke: #555; stroke-width: 1; }</style>',
    ]
    y_base = 0
    for index, (titel, text_id) in enumerate(TEXTS):
        haeufigkeiten, zeilen = statistiken[text_id]
        werte = sortiere_lemmas(haeufigkeiten, zeilen)
        max_haeufigkeit = max(haeufigkeiten.values())
        svg.extend(
            [
                f'<text x="{rand_links}" y="{y_base + 30}" class="title">{html.escape(titel)}</text>',
                f'<text x="{rand_links}" y="{y_base + 52}" class="subtitle">Balken: absolute Häufigkeit; Beschriftung: Häufigkeit | Seltenheitsgewicht -ln(relative Häufigkeit)</text>',
            ]
        )
        start_y = y_base + diagramm_oben
        for zeilen_index, (lemma, anzahl, gewicht) in enumerate(werte):
            y = start_y + zeilen_index * zeilenhoehe
            breite_balken = max(1, round(anzahl / max_haeufigkeit * balkenbreite_max))
            balkenklasse = "bar" if index == 0 else "bar-alt"
            svg.extend(
                [
                    f'<text x="{rand_links - 10}" y="{y + 13}" text-anchor="end" class="label">{html.escape(lemma)}</text>',
                    f'<rect x="{rand_links}" y="{y + 2}" width="{breite_balken}" height="12" class="{balkenklasse}"/>',
                    f'<text x="{rand_links + breite_balken + 6}" y="{y + 13}" class="value">{anzahl} | Gewicht: {gewicht:.3f}</text>',
                ]
            )
        achsen_y = start_y + len(werte) * zeilenhoehe
        svg.append(
            f'<line x1="{rand_links}" y1="{start_y - 4}" x2="{rand_links}" y2="{achsen_y}" class="axis"/>'
        )
        y_base += diagramm_hoehen[index] + diagramm_abstand
    svg.append("</svg>\n")
    pfad.write_text("\n".join(svg), encoding="utf-8", newline="\n")


def main(
    eingabe: Path = DEFAULT_INPUT,
    ausgabe: Path = DEFAULT_OUTPUT,
    grafik_verzeichnis: Path = DEFAULT_GRAPHICS,
) -> None:
    """Schreibt die sortierte Textausgabe und die kombinierte SVG-Grafik."""
    statistiken = zaehle_lemmahaeufigkeiten(lese_zeilen(eingabe))
    ausgabe.parent.mkdir(parents=True, exist_ok=True)
    ausgabe.write_text(
        "\n".join(berechne_ausgabe(statistiken)), encoding="utf-8", newline="\n"
    )
    grafik_verzeichnis.mkdir(parents=True, exist_ok=True)
    schreibe_svg(grafik_verzeichnis / OUTPUT_GRAPHIC, statistiken)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--eingabe", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--ausgabe", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--grafik-verzeichnis", type=Path, default=DEFAULT_GRAPHICS)
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    main(args.eingabe, args.ausgabe, args.grafik_verzeichnis)
