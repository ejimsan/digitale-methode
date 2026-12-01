"""Find cross-text parallels in the local eBL and Oracc JSONL corpora."""

from __future__ import annotations

import argparse
import gzip
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Iterable


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "daten"
DATASETS = {
    "ebl_korpus": "ebl_korpus.jsonl.gz",
    "ebl_korpus_manuskripte": "ebl_korpus_manuskripte.jsonl.gz",
    "oracc": "oracc.jsonl.gz",
}
EBL_DATASETS = {"ebl_korpus", "ebl_korpus_manuskripte"}
STATE_WEIGHT = {"erhalten": 1.0, "beschädigt": 0.5, "ergänzt": 0.25}
ORACC_WEIGHT = {"eindeutig": 1.0, "mehrdeutig": 0.5, "keine": 0.0}


def read_jsonl(path: Path) -> Iterable[dict]:
    """Yield JSON rows and identify malformed records with their source line."""
    with gzip.open(path, "rt", encoding="utf-8") as source:
        for line_number, raw in enumerate(source, 1):
            if not raw.strip():
                continue
            try:
                yield json.loads(raw)
            except json.JSONDecodeError as error:
                raise ValueError(f"Invalid JSON in {path}, line {line_number}") from error


def lemma_weights(record: dict, dataset: str) -> dict[str, float]:
    """Map each eBL lemma to the strongest evidence found in this line."""
    weights: dict[str, float] = {}
    for word in record.get("woerter", []):
        state = STATE_WEIGHT.get(word.get("zustand"), 1.0)
        mapping = ORACC_WEIGHT.get(word.get("zuordnung"), 1.0) if dataset == "oracc" else 1.0
        weight = state * mapping
        for lemma in word.get("lemma", []):
            if isinstance(lemma, str) and lemma and weight > 0:
                weights[lemma] = max(weights.get(lemma, 0.0), weight)
    return weights


class CorpusIndex:
    """In-memory lemma-to-line postings index for all three datasets."""

    def __init__(self) -> None:
        self.rows: list[dict] = []
        self.postings: dict[str, set[int]] = defaultdict(set)
        self.lemma_weights: list[dict[str, float]] = []
        self.lemmatized_lines = 0

    @classmethod
    def build(cls, data_dir: Path = DATA_DIR) -> CorpusIndex:
        index = cls()
        for dataset, filename in DATASETS.items():
            path = data_dir / filename
            if not path.is_file():
                raise FileNotFoundError(f"Corpus file not found: {path}")
            count = 0
            for record in read_jsonl(path):
                weights = lemma_weights(record, dataset)
                row_id = len(index.rows)
                index.rows.append({"dataset": dataset, "record": record})
                index.lemma_weights.append(weights)
                for lemma in weights:
                    index.postings[lemma].add(row_id)
                index.lemmatized_lines += bool(weights)
                count += 1
            print(f"Indexiert {dataset}: {count} Zeilen", flush=True)
        if not index.lemmatized_lines:
            raise ValueError("In den Korpusdateien wurden keine Lemmata gefunden.")
        return index

    def find_query(
        self, dataset: str, text: str, line: str, manuscript: str | None = None
    ) -> dict:
        """Find exactly one source line; manuscript distinguishes duplicate witnesses."""
        matches = []
        for item in self.rows:
            record = item["record"]
            if item["dataset"] != dataset or record.get("text") != text:
                continue
            if str(record.get("zeile", "")) != str(line):
                continue
            if manuscript is not None and record.get("manuskript") != manuscript:
                continue
            matches.append(item)
        if not matches:
            raise ValueError("Keine Zeile passt zu Korpus, Text, Zeile und Manuskript.")
        if len(matches) > 1:
            raise ValueError("Mehrere Zeilen passen; geben Sie --manuskript genauer an.")
        return matches[0]

    def search(self, query: dict, minimum_shared: int = 2, limit: int = 20) -> list[dict]:
        """Rank other texts by rare shared lemmas and rare shared combinations."""
        if minimum_shared < 2:
            raise ValueError("minimum_shared muss mindestens 2 sein.")
        source = query["record"]
        source_dataset = query["dataset"]
        query_weights = lemma_weights(source, source_dataset)
        if len(query_weights) < minimum_shared:
            raise ValueError("Die Eingabezeile enthält nicht genug gewichtete Lemmata.")
        possible = set().union(*(self.postings.get(lemma, set()) for lemma in query_weights))
        total_lines = self.lemmatized_lines
        results = []
        for row_id in possible:
            item = self.rows[row_id]
            record = item["record"]
            if self._same_text(source_dataset, source, item["dataset"], record):
                continue
            other_weights = self.lemma_weights[row_id]
            shared = sorted(query_weights.keys() & other_weights.keys())
            if len(shared) < minimum_shared:
                continue
            rarity_sum = sum(
                -math.log(len(self.postings[lemma]) / total_lines)
                * query_weights[lemma]
                * other_weights[lemma]
                for lemma in shared
            )
            joint_rows = set.intersection(*(self.postings[lemma] for lemma in shared))
            combination_rarity = -math.log(len(joint_rows) / total_lines)
            evidence = sum(query_weights[lemma] * other_weights[lemma] for lemma in shared)
            score = rarity_sum + combination_rarity * evidence / len(shared)
            results.append({
                "dataset": item["dataset"],
                "record": record,
                "shared": shared,
                "score": score,
            })
        results.sort(key=lambda hit: (-hit["score"], hit["dataset"],
                                      hit["record"].get("text", ""),
                                      hit["record"].get("zeile", "")))
        return results[:limit]

    @staticmethod
    def _same_text(source_dataset: str, source: dict, other_dataset: str, other: dict) -> bool:
        if not source.get("text") or source.get("text") != other.get("text"):
            return False
        if source_dataset in EBL_DATASETS and other_dataset in EBL_DATASETS:
            return True
        return source_dataset == other_dataset


def citation(hit: dict) -> str:
    """Format a compact reference for reconstructed, manuscript, or Oracc lines."""
    record = hit["record"]
    parts = [hit["dataset"], str(record.get("text", "")), f"Z. {record.get('zeile', '')}"]
    if record.get("manuskript"):
        parts.append(str(record["manuskript"]))
    return " | ".join(part for part in parts if part)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", choices=DATASETS, default="ebl_korpus")
    parser.add_argument("--text", required=True, help="Textkennung, z. B. L 1.0.5.0 Standard Babylonian I")
    parser.add_argument("--line", required=True, help="Zeilennummer innerhalb des Textes")
    parser.add_argument("--manuskript", help="Bei Manuskriptzeilen nötige Tafelkennung")
    parser.add_argument("--minimum-shared", type=int, default=2)
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--daten", type=Path, default=DATA_DIR, help="Ordner mit den .jsonl.gz-Dateien")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.limit < 1:
        raise ValueError("--limit muss mindestens 1 sein.")
    index = CorpusIndex.build(args.daten)
    query = index.find_query(args.dataset, args.text, args.line, args.manuskript)
    results = index.search(query, args.minimum_shared, args.limit)
    print(f"\nAusgangszeile: {citation(query)}")
    print(f"Parallelen (mindestens {args.minimum_shared} gemeinsame Lemmata): {len(results)}")
    for number, hit in enumerate(results, 1):
        forms = " ".join(hit["shared"])
        print(f"{number:>3}. {hit['score']:.4f} | {citation(hit)} | {forms}")
        print(f"     {hit['record'].get('atf', '')}")
    if not results:
        print("Keine passenden Zeilen in anderen Texten gefunden.")


if __name__ == "__main__":
    main()