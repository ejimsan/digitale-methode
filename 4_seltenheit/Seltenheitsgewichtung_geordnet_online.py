"""Erstellt die Seltenheitsauswertung direkt aus der öffentlichen eBL-API."""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

import Seltenheitsgewichtung_geordnet as offline


API_BASE_URL = "https://www.ebl.lmu.de/api"
API_TIMEOUT = 120
DEFAULT_OUTPUT = Path(__file__).resolve().parent / "Seltenheitsgewichtung_online.txt"
DEFAULT_GRAPHICS = Path(__file__).resolve().parent
OUTPUT_GRAPHIC = "erra_theodizee_onlin.svg"
API_CHAPTERS = (
    (offline.TEXTS[0][0], offline.TEXTS[0][1], "1", "5", "I"),
    (offline.TEXTS[1][0], offline.TEXTS[1][1], "2", "1", "-"),
)
API_STAGE = "Standard Babylonian"


def kapitel_url(
    api_basis_url: str, kategorie: str, index: str, kapitelname: str
) -> str:
    """Erstellt die eBL-API-URL für ein Textkapitel."""
    return (
        f"{api_basis_url.rstrip('/')}/texts/L/{kategorie}/{index}/chapters/"
        f"{quote(API_STAGE, safe='')}/{quote(kapitelname, safe='')}"
    )


def lese_kapitel(url: str, timeout: float = API_TIMEOUT) -> dict:
    """Lädt ein Kapitel als JSON und meldet HTTP-, Verbindungs- und JSON-Fehler."""
    anfrage = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "digitale-methode/1.0",
        },
    )
    try:
        with urlopen(anfrage, timeout=timeout) as antwort:
            kapitel = json.load(antwort)
    except HTTPError as fehler:
        raise RuntimeError(
            f"eBL-API antwortet mit HTTP {fehler.code} für {url}"
        ) from fehler
    except URLError as fehler:
        raise RuntimeError(
            f"eBL-API unter {url} nicht erreichbar: {fehler.reason}"
        ) from fehler
    except TimeoutError as fehler:
        raise RuntimeError(
            f"Zeitüberschreitung beim Abruf der eBL-API: {url}"
        ) from fehler
    except json.JSONDecodeError as fehler:
        raise ValueError(f"Ungültige JSON-Antwort der eBL-API für {url}") from fehler

    if not isinstance(kapitel, dict) or not isinstance(kapitel.get("lines"), list):
        raise ValueError(f"Unerwartetes Kapitel-Format von der eBL-API: {url}")
    return kapitel


def manuskriptzeilen_aus_kapitel(kapitel: dict, text_id: str) -> list[dict]:
    """Liest Lemmata aus Zeilenvarianten und fasst Varianten derselben Zeile zusammen."""
    lemmas_nach_manuskriptzeile: dict[tuple[str, int, str], set[str]] = defaultdict(set)

    for zeile in kapitel["lines"]:
        zeilennummer = zeile.get("number")
        if not isinstance(zeilennummer, str):
            raise ValueError("eBL-API-Kapitelzeile hat keine gültige Zeilennummer.")
        varianten = zeile.get("variants", [])
        if not isinstance(varianten, list):
            raise ValueError(f"Ungültige Varianten in Kapitelzeile {zeilennummer}.")

        for variante in varianten:
            manuskriptzeilen = variante.get("manuscripts", [])
            if not isinstance(manuskriptzeilen, list):
                raise ValueError(f"Ungültige Manuskriptzeilen in Kapitelzeile {zeilennummer}.")
            for manuskriptzeile in manuskriptzeilen:
                manuskript_id = manuskriptzeile.get("manuscriptId")
                manuskript_zeile = manuskriptzeile.get("number")
                if (
                    not isinstance(manuskript_id, int)
                    or isinstance(manuskript_id, bool)
                    or not isinstance(manuskript_zeile, str)
                ):
                    raise ValueError(
                        f"Ungültige Manuskriptkennung in Kapitelzeile {zeilennummer}."
                    )

                tokens = manuskriptzeile.get("atfTokens", [])
                if not isinstance(tokens, list):
                    raise ValueError(
                        f"Ungültige ATF-Tokens in Kapitelzeile {zeilennummer}."
                    )
                lemmata = lemmas_nach_manuskriptzeile[
                    (zeilennummer, manuskript_id, manuskript_zeile)
                ]
                for token in tokens:
                    if not isinstance(token, dict):
                        raise ValueError(
                            f"Ungültiges ATF-Token in Kapitelzeile {zeilennummer}."
                        )
                    token_lemmas = token.get("uniqueLemma", []) or []
                    if not isinstance(token_lemmas, list):
                        raise ValueError(
                            f"Ungültige Lemmaliste in Kapitelzeile {zeilennummer}."
                        )
                    lemmata.update(
                        lemma
                        for lemma in token_lemmas
                        if isinstance(lemma, str) and lemma
                    )

    return [
        {
            "text": text_id,
            "woerter": [{"lemma": [lemma]} for lemma in sorted(lemmata)],
        }
        for lemmata in lemmas_nach_manuskriptzeile.values()
        if lemmata
    ]


def lade_eintraege(
    api_basis_url: str = API_BASE_URL, timeout: float = API_TIMEOUT
) -> list[dict]:
    """Lädt beide Kapitel und wandelt deren API-Daten in Manuskriptzeilen um."""
    eintraege = []
    for titel, text_id, kategorie, index, kapitelname in API_CHAPTERS:
        url = kapitel_url(api_basis_url, kategorie, index, kapitelname)
        print(f"Lade {titel} von der eBL-API ...", file=sys.stderr, flush=True)
        kapitel = lese_kapitel(url, timeout)
        zeilen = manuskriptzeilen_aus_kapitel(kapitel, text_id)
        if not zeilen:
            raise ValueError(f"Die eBL-API lieferte keine Lemmata für {titel}.")
        print(f"  {len(zeilen)} lemmatisierte Manuskriptzeilen", file=sys.stderr)
        eintraege.extend(zeilen)
    return eintraege


def main(
    api_basis_url: str = API_BASE_URL,
    ausgabe: Path = DEFAULT_OUTPUT,
    grafik_verzeichnis: Path = DEFAULT_GRAPHICS,
    timeout: float = API_TIMEOUT,
) -> None:
    """Schreibt Textausgabe und SVG aus live geladenen eBL-Manuskriptzeilen."""
    statistiken = offline.zaehle_lemmahaeufigkeiten(
        lade_eintraege(api_basis_url, timeout)
    )
    ausgabe.parent.mkdir(parents=True, exist_ok=True)
    ausgabe.write_text(
        "\n".join(offline.berechne_ausgabe(statistiken)),
        encoding="utf-8",
        newline="\n",
    )
    grafik_verzeichnis.mkdir(parents=True, exist_ok=True)
    offline.schreibe_svg(
        grafik_verzeichnis / OUTPUT_GRAPHIC,
        statistiken,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-basis-url", default=API_BASE_URL)
    parser.add_argument("--ausgabe", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--grafik-verzeichnis", type=Path, default=DEFAULT_GRAPHICS)
    parser.add_argument("--timeout", type=float, default=API_TIMEOUT)
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    main(
        args.api_basis_url,
        args.ausgabe,
        args.grafik_verzeichnis,
        args.timeout,
    )
