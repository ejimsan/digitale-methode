"""Interaktive Abfrage der Lemmahäufigkeiten aus der Offline-Ausgabedatei."""

from __future__ import annotations

import math
import re
import unicodedata
from pathlib import Path


DEFAULT_INPUT = (
    Path(__file__).resolve().parent / "Seltenheitsgewichtung_offline.txt"
)
HEADER_PATTERN = re.compile(r"^## (.+)$")
LINES_PATTERN = re.compile(r"^Ausgewertete lemmatisierte Manuskriptzeilen: (\d+)$")
LEMMA_PATTERN = re.compile(r"^(.+)\t(\d+)\t")
HOMONYM_PATTERN = re.compile(r"^(.+)\s+([IVXLCDM]+)$", re.IGNORECASE)
VOWEL_LENGTH_TRANSLATION = str.maketrans(
    {
        "ā": "a",
        "â": "a",
        "ē": "e",
        "ê": "e",
        "ī": "i",
        "î": "i",
        "ō": "o",
        "ô": "o",
        "ū": "u",
        "û": "u",
    }
)


def lemma_basis(lemma: str) -> str:
    """Entfernt eine abschließende römische Homonymnummer."""
    treffer = HOMONYM_PATTERN.match(lemma)
    return treffer.group(1) if treffer else lemma


def normalisiere_lemma(lemma: str) -> str:
    """Ignoriert Leerraum, Großschreibung und Längenzeichen auf Vokalen."""
    normalisiert = unicodedata.normalize("NFC", " ".join(lemma.split()).casefold())
    return normalisiert.translate(VOWEL_LENGTH_TRANSLATION)


def relative_haeufigkeit(haeufigkeit: int, zeilen: int) -> float:
    """Berechnet die relative Häufigkeit eines Lemmas."""
    if haeufigkeit <= 0 or zeilen <= 0:
        raise ValueError("Häufigkeit und Zeilenzahl müssen positiv sein.")
    return haeufigkeit / zeilen


def relative_seltenheit(haeufigkeit: int, zeilen: int) -> float:
    """Berechnet -ln(relative Häufigkeit), etwa für die Bigramm-Abfrage."""
    return -math.log(relative_haeufigkeit(haeufigkeit, zeilen))


def finde_haeufigkeit(gesucht: str, haeufigkeiten: dict[str, int]) -> int | None:
    """Findet ein Lemma ohne Beachtung der Großschreibung oder Homonymnummer."""
    gesucht = gesucht.strip()
    gesucht_normalisiert = normalisiere_lemma(gesucht)
    for lemma, haeufigkeit in haeufigkeiten.items():
        if normalisiere_lemma(lemma) == gesucht_normalisiert:
            return haeufigkeit

    if lemma_basis(gesucht) != gesucht:
        return None

    basis = normalisiere_lemma(lemma_basis(gesucht))
    passende_lemmas = [
        haeufigkeit
        for lemma, haeufigkeit in haeufigkeiten.items()
        if normalisiere_lemma(lemma_basis(lemma)) == basis
    ]
    if not passende_lemmas:
        return None
    return sum(passende_lemmas)


def lese_statistiken(
    pfad: Path = DEFAULT_INPUT,
) -> tuple[dict[str, dict[str, int]], dict[str, int]]:
    """Liest Lemmahäufigkeiten und Zeilenzahlen gemeinsam aus der Ausgabedatei."""
    texte: dict[str, dict[str, int]] = {}
    zeilenzahlen: dict[str, int] = {}
    aktueller_text: str | None = None
    zeilen: int | None = None

    with pfad.open(encoding="utf-8") as datei:
        for rohzeile in datei:
            zeile = rohzeile.rstrip("\n")
            kopf = HEADER_PATTERN.match(zeile)
            if kopf:
                aktueller_text = kopf.group(1)
                texte[aktueller_text] = {}
                zeilen = None
                continue

            if aktueller_text is None:
                continue

            zeilen_treffer = LINES_PATTERN.match(zeile)
            if zeilen_treffer:
                zeilen = int(zeilen_treffer.group(1))
                zeilenzahlen[aktueller_text] = zeilen
                continue

            lemma_treffer = LEMMA_PATTERN.match(zeile)
            if lemma_treffer and zeilen is not None:
                lemma, haeufigkeit = lemma_treffer.groups()
                texte[aktueller_text][lemma] = int(haeufigkeit)

    if not texte:
        raise ValueError(f"Keine Textabschnitte in {pfad} gefunden.")
    if any(not eintraege for eintraege in texte.values()):
        raise ValueError(f"Mindestens ein Textabschnitt in {pfad} enthält keine Lemmata.")
    if set(texte) != set(zeilenzahlen):
        raise ValueError(f"Textabschnitte oder Zeilenzahlen in {pfad} sind unvollständig.")
    return texte, zeilenzahlen


def lese_ausgabe(pfad: Path = DEFAULT_INPUT) -> dict[str, dict[str, int]]:
    """Liest die Lemmahäufigkeiten je Text aus der Ausgabedatei."""
    return lese_statistiken(pfad)[0]


def formatiere_antwort(
    lemma: str, texte: dict[str, dict[str, int]], zeilenzahlen: dict[str, int]
) -> str:
    """Formatiert die Häufigkeitsantwort für ein Lemma."""
    ausgabe = [f'\nErgebnisse für Lemma "{lemma}":']
    for text, haeufigkeiten in texte.items():
        absolute_haeufigkeit = finde_haeufigkeit(lemma, haeufigkeiten)
        if absolute_haeufigkeit is None:
            ausgabe.append(f"- {text}: nicht gefunden")
            continue
        relative_haeufigkeit_wert = relative_haeufigkeit(
            absolute_haeufigkeit, zeilenzahlen[text]
        )
        seltenheitsgewicht = relative_seltenheit(
            absolute_haeufigkeit, zeilenzahlen[text]
        )
        ausgabe.append(
            f"- {text}: absolut {absolute_haeufigkeit} Zeilen, "
            f"relative Häufigkeit {relative_haeufigkeit_wert:.6f} "
            f"({absolute_haeufigkeit}/{zeilenzahlen[text]}), "
            f"Seltenheitsgewicht -ln(relative Häufigkeit) {seltenheitsgewicht:.6f}"
        )
    return "\n".join(ausgabe)


def zeilenzahlen_aus_ausgabe(pfad: Path = DEFAULT_INPUT) -> dict[str, int]:
    """Liest die Gesamtzahl der lemmatisierten Zeilen je Text."""
    return lese_statistiken(pfad)[1]


def main(pfad: Path = DEFAULT_INPUT) -> None:
    """Startet die interaktive Lemma-Abfrage."""
    texte, zeilenzahlen = lese_statistiken(pfad)
    print("Lemma-Häufigkeitsabfrage")
    print("Geben Sie ein Lemma ein; mit 'ende' wird das Programm beendet.")
    while True:
        try:
            lemma = input("\nLemma: ").strip()
        except EOFError:
            print()
            break
        if lemma.lower() in {"ende", "exit", "quit"}:
            break
        if not lemma:
            print("Bitte geben Sie ein nichtleeres Lemma ein.")
            continue
        print(formatiere_antwort(lemma, texte, zeilenzahlen))


if __name__ == "__main__":
    main()
