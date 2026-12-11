"""Search intertextual parallels across the local eBL and Oracc snapshots."""

from __future__ import annotations

import argparse
import gzip
import heapq
import json
import math
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable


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
RELATED_LEMMA_WEIGHT = 0.25


def read_jsonl(path: Path) -> Iterable[dict[str, Any]]:
    """Read JSONL records and identify malformed rows by file and line."""
    with gzip.open(path, "rt", encoding="utf-8") as source:
        for line_number, raw in enumerate(source, 1):
            if not raw.strip():
                continue
            try:
                record = json.loads(raw)
            except json.JSONDecodeError as error:
                raise ValueError(
                    f"Ungültiges JSON in {path}, Zeile {line_number}"
                ) from error
            if not isinstance(record, dict):
                raise ValueError(
                    f"JSON-Zeile in {path}, Zeile {line_number} ist kein Objekt."
                )
            yield record


def normalize(value: object) -> str:
    return " ".join(
        unicodedata.normalize("NFC", str(value or "")).casefold().split()
    )


def _oracc_key(value: str) -> tuple[str, str] | None:
    match = re.match(r"^\s*([^\[]+)\[([^\]]+)\]", value)
    if not match:
        return None
    return normalize(match.group(1)), normalize(match.group(2))


def _flatten(value: object) -> str:
    if isinstance(value, list):
        return " ".join(str(part) for part in value).strip()
    return str(value or "").strip()


def _dictionary_refs(value: object) -> Iterable[tuple[str, str]]:
    if isinstance(value, dict):
        if value.get("lemma"):
            yield _flatten(value["lemma"]), str(value.get("homonym") or "")
        else:
            for nested in value.values():
                yield from _dictionary_refs(nested)
    elif isinstance(value, list):
        for nested in value:
            yield from _dictionary_refs(nested)


def _dictionary_data(
    path: Path,
) -> tuple[dict[tuple[str, str], set[str]], dict[str, set[str]]]:
    oracc_to_ebl: dict[tuple[str, str], set[str]] = defaultdict(set)
    entries: dict[str, dict[str, Any]] = {}
    for record in read_jsonl(path):
        lemma_id = record.get("_id")
        if not isinstance(lemma_id, str) or not lemma_id:
            continue
        entries[lemma_id] = record
        for correspondence in record.get("oraccWords") or []:
            if not isinstance(correspondence, dict):
                continue
            lemma = correspondence.get("lemma")
            guide_word = correspondence.get("guideWord")
            if isinstance(lemma, str) and isinstance(guide_word, str):
                oracc_to_ebl[(normalize(lemma), normalize(guide_word))].add(
                    lemma_id
                )

    identities: dict[str, set[str]] = defaultdict(set)
    for lemma_id, record in entries.items():
        identities[normalize(lemma_id)].add(lemma_id)
        lemma = _flatten(record.get("lemma"))
        homonym = str(record.get("homonym") or "").strip()
        if lemma:
            identities[normalize(f"{lemma} {homonym}".strip())].add(lemma_id)

    relations: dict[str, set[str]] = defaultdict(set)
    for lemma_id, record in entries.items():
        for field in ("derived", "derivedFrom"):
            for lemma, homonym in _dictionary_refs(record.get(field)):
                reference = normalize(f"{lemma} {homonym}".strip())
                for related in identities.get(reference, ()):
                    if related != lemma_id:
                        relations[lemma_id].add(related)
                        relations[related].add(lemma_id)
    return oracc_to_ebl, relations


def _word_lemmas(
    word: dict[str, Any],
    dataset: str,
    oracc_to_ebl: dict[tuple[str, str], set[str]],
) -> tuple[list[str], float]:
    explicit = word.get("lemma")
    if isinstance(explicit, list):
        lemmata = list(
            dict.fromkeys(
                lemma
                for lemma in explicit
                if isinstance(lemma, str) and lemma.strip()
            )
        )
    else:
        lemmata = []

    if dataset != "oracc":
        return lemmata, 1.0
    mapping_quality = ORACC_WEIGHT.get(word.get("zuordnung"), 1.0)
    if lemmata:
        return lemmata, mapping_quality

    citation = word.get("oracc")
    key = _oracc_key(citation) if isinstance(citation, str) else None
    if key is None:
        return [], 0.0
    linked = sorted(oracc_to_ebl.get(key, ()))
    if not linked:
        return [], 0.0
    return linked, 1.0 if len(linked) == 1 else 0.5


def _line_features(
    record: dict[str, Any],
    dataset: str,
    oracc_to_ebl: dict[tuple[str, str], set[str]],
    relations: dict[str, set[str]],
    expand_related: bool,
) -> tuple[dict[str, float], list[set[str]], set[str]]:
    weights: dict[str, float] = {}
    word_features: list[set[str]] = []
    direct_lemmas: set[str] = set()
    for word in record.get("woerter", []):
        if not isinstance(word, dict):
            word_features.append(set())
            continue
        state_weight = STATE_WEIGHT.get(word.get("zustand"), 1.0)
        lemmata, mapping_weight = _word_lemmas(word, dataset, oracc_to_ebl)
        base_weight = state_weight * mapping_weight
        features: set[str] = set()
        if base_weight > 0:
            for lemma in lemmata:
                features.add(lemma)
                direct_lemmas.add(lemma)
                weights[lemma] = max(weights.get(lemma, 0.0), base_weight)
                if expand_related:
                    for related in relations.get(lemma, ()):
                        features.add(related)
                        weights[related] = max(
                            weights.get(related, 0.0),
                            base_weight * RELATED_LEMMA_WEIGHT,
                        )
        word_features.append(features)
    return weights, word_features, direct_lemmas


def _new_statistics() -> dict[str, Any]:
    return {
        "lines": 0,
        "texts": set(),
        "words": 0,
        "annotated_words": 0,
        "lemmatized_lines": 0,
        "complete_lines": 0,
        "statuses": Counter(),
        "periods": Counter(),
        "genres": Counter(),
    }


def _add_metadata_count(counter: Counter[str], value: object) -> None:
    if isinstance(value, list):
        for item in value:
            if item:
                counter[str(item)] += 1
    elif value:
        counter[str(value)] += 1


def _update_statistics(
    stats: dict[str, Any],
    record: dict[str, Any],
    dataset: str,
    oracc_to_ebl: dict[tuple[str, str], set[str]],
) -> None:
    words = record.get("woerter", [])
    if not isinstance(words, list):
        words = []
    stats["lines"] += 1
    text = record.get("text")
    if text:
        stats["texts"].add(str(text))
    stats["words"] += len(words)
    annotated = 0
    for word in words:
        if not isinstance(word, dict):
            stats["statuses"]["unbekannt"] += 1
            continue
        state = word.get("zustand")
        stats["statuses"][str(state or "unbekannt")] += 1
        lemmata, mapping_quality = _word_lemmas(word, dataset, oracc_to_ebl)
        if lemmata and mapping_quality > 0:
            annotated += 1
    stats["annotated_words"] += annotated
    if annotated:
        stats["lemmatized_lines"] += 1
    if words and annotated == len(words):
        stats["complete_lines"] += 1
    _add_metadata_count(stats["periods"], record.get("periode"))
    _add_metadata_count(stats["genres"], record.get("genre"))


class CorpusIndex:
    """In-memory lemma-to-line postings index for the three snapshots."""

    def __init__(self) -> None:
        self.rows: list[dict[str, Any]] = []
        self.postings: dict[str, set[int]] = defaultdict(set)
        self.lemmatized_lines = 0
        self.statistics: dict[str, dict[str, Any]] = {}

    @classmethod
    def build(
        cls, data_dir: Path = DATA_DIR, expand_related: bool = False
    ) -> CorpusIndex:
        index = cls()
        dictionary_path = data_dir / "ebl_woerterbuch.jsonl.gz"
        if not dictionary_path.is_file():
            raise FileNotFoundError(f"Wörterbuchdatei fehlt: {dictionary_path}")
        oracc_to_ebl, relations = _dictionary_data(dictionary_path)

        for dataset, filename in DATASETS.items():
            path = data_dir / filename
            if not path.is_file():
                raise FileNotFoundError(f"Korpusdatei fehlt: {path}")
            stats = _new_statistics()
            for record in read_jsonl(path):
                _update_statistics(stats, record, dataset, oracc_to_ebl)
                weights, word_features, direct_lemmas = _line_features(
                    record, dataset, oracc_to_ebl, relations, expand_related
                )
                row_id = len(index.rows)
                index.rows.append(
                    {
                        "dataset": dataset,
                        "record": record,
                        "weights": weights,
                        "word_features": word_features,
                        "direct_lemmas": direct_lemmas,
                    }
                )
                for lemma in weights:
                    index.postings[lemma].add(row_id)
                index.lemmatized_lines += bool(weights)
            index.statistics[dataset] = stats

        if not index.lemmatized_lines:
            raise ValueError("In den Korpusdateien wurden keine Lemmata gefunden.")
        return index

    def find_query(
        self,
        dataset: str,
        text: str,
        line: str,
        manuscript: str | None = None,
    ) -> int:
        matches = []
        for row_id, item in enumerate(self.rows):
            record = item["record"]
            if item["dataset"] != dataset or record.get("text") != text:
                continue
            if str(record.get("zeile", "")) != str(line):
                continue
            if manuscript is not None and record.get("manuskript") != manuscript:
                continue
            matches.append(row_id)
        if not matches:
            raise ValueError("Keine Zeile passt zu Korpus, Text, Zeile und Manuskript.")
        if len(matches) > 1:
            raise ValueError("Mehrere Zeilen passen; bitte --manuskript angeben.")
        return matches[0]

    @staticmethod
    def _same_text(source: dict[str, Any], other: dict[str, Any]) -> bool:
        if not source["record"].get("text"):
            return False
        if source["record"].get("text") != other["record"].get("text"):
            return False
        if source["dataset"] in EBL_DATASETS and other["dataset"] in EBL_DATASETS:
            return True
        return source["dataset"] == other["dataset"]

    def _candidate_ids(self, query_weights: dict[str, float]) -> set[int]:
        if not query_weights:
            return set()
        return set().union(
            *(self.postings.get(lemma, set()) for lemma in query_weights)
        )

    def _score_pair(
        self,
        query_id: int | None,
        query_weights: dict[str, float],
        candidate_id: int,
        minimum_shared: int,
    ) -> dict[str, Any] | None:
        candidate = self.rows[candidate_id]
        candidate_weights = candidate["weights"]
        shared = sorted(query_weights.keys() & candidate_weights.keys())
        if len(shared) < minimum_shared:
            return None

        total_lines = self.lemmatized_lines
        rarity_sum = sum(
            -math.log(len(self.postings[lemma]) / total_lines)
            * query_weights[lemma]
            * candidate_weights[lemma]
            for lemma in shared
        )
        joint_rows = set.intersection(*(self.postings[lemma] for lemma in shared))
        combination_rarity = -math.log(len(joint_rows) / total_lines)
        evidence = sum(
            query_weights[lemma] * candidate_weights[lemma] for lemma in shared
        )
        score = rarity_sum + combination_rarity * evidence / len(shared)
        query = self.rows[query_id] if query_id is not None else None
        exact_shared = (
            sorted(
                lemma
                for lemma in shared
                if query is not None
                and lemma in query["direct_lemmas"]
                and lemma in candidate["direct_lemmas"]
            )
            if query is not None
            else shared
        )
        return {
            "source": query,
            "target": candidate,
            "shared": shared,
            "exact_shared": exact_shared,
            "related_shared": sorted(set(shared) - set(exact_shared)),
            "score": score,
        }

    def search_line(
        self,
        query_id: int,
        minimum_shared: int = 2,
        limit: int = 20,
        target_dataset: str | None = None,
        target_text: str | None = None,
    ) -> list[dict[str, Any]]:
        query = self.rows[query_id]
        query_weights = query["weights"]
        if len(query_weights) < minimum_shared:
            raise ValueError(
                "Die Ausgangszeile enthält nicht genug gewichtete Lemmata."
            )
        hits = []
        for candidate_id in self._candidate_ids(query_weights):
            candidate = self.rows[candidate_id]
            if target_dataset and candidate["dataset"] != target_dataset:
                continue
            if target_text and candidate["record"].get("text") != target_text:
                continue
            if self._same_text(query, candidate):
                continue
            hit = self._score_pair(
                query_id, query_weights, candidate_id, minimum_shared
            )
            if hit is not None:
                hits.append(hit)
        return sorted(hits, key=_hit_sort_key)[:limit]

    def compare_texts(
        self,
        source_dataset: str,
        source_text: str,
        target_dataset: str,
        target_text: str,
        minimum_shared: int = 2,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        if source_dataset == target_dataset and source_text == target_text:
            raise ValueError("Quell- und Zieltext müssen verschieden sein.")
        heap: list[tuple[float, int, dict[str, Any]]] = []
        sequence = 0
        found_source = False
        for query_id, query in enumerate(self.rows):
            if (
                query["dataset"] != source_dataset
                or query["record"].get("text") != source_text
            ):
                continue
            found_source = True
            query_weights = query["weights"]
            if len(query_weights) < minimum_shared:
                continue
            for candidate_id in self._candidate_ids(query_weights):
                candidate = self.rows[candidate_id]
                if (
                    candidate["dataset"] != target_dataset
                    or candidate["record"].get("text") != target_text
                    or self._same_text(query, candidate)
                ):
                    continue
                hit = self._score_pair(
                    query_id, query_weights, candidate_id, minimum_shared
                )
                if hit is None:
                    continue
                entry = (hit["score"], sequence, hit)
                sequence += 1
                if len(heap) < limit:
                    heapq.heappush(heap, entry)
                elif hit["score"] > heap[0][0]:
                    heapq.heapreplace(heap, entry)
        if not found_source:
            raise ValueError(f"Quelltext {source_text!r} wurde nicht gefunden.")
        if not any(
            item["dataset"] == target_dataset
            and item["record"].get("text") == target_text
            for item in self.rows
        ):
            raise ValueError(f"Zieltext {target_text!r} wurde nicht gefunden.")
        return sorted((entry[2] for entry in heap), key=_hit_sort_key)

    def search_lemmas(
        self, lemmata: list[str], limit: int = 100
    ) -> list[dict[str, Any]]:
        query_weights = {lemma: 1.0 for lemma in dict.fromkeys(lemmata)}
        if not query_weights or any(not lemma.strip() for lemma in query_weights):
            raise ValueError("Mindestens ein nichtleeres Lemma ist erforderlich.")
        posting_sets = [self.postings.get(lemma, set()) for lemma in query_weights]
        if any(not posting for posting in posting_sets):
            return []
        candidate_ids = set.intersection(*(set(posting) for posting in posting_sets))
        hits = []
        for candidate_id in candidate_ids:
            hit = self._score_pair(None, query_weights, candidate_id, len(query_weights))
            if hit is not None:
                hits.append(hit)
        return sorted(hits, key=_hit_sort_key)[:limit]


def _citation(item: dict[str, Any]) -> str:
    record = item["record"]
    parts = [item["dataset"], str(record.get("text", "")), f"Z. {record.get('zeile', '')}"]
    if record.get("periode"):
        parts.append(str(record["periode"]))
    if record.get("manuskript"):
        parts.append(str(record["manuskript"]))
    if record.get("manuskript_zeile"):
        parts.append(f"Ms.-Z. {record['manuskript_zeile']}")
    return " | ".join(part for part in parts if part)


def _hit_sort_key(hit: dict[str, Any]) -> tuple[Any, ...]:
    source = _citation(hit["source"]) if hit["source"] else ""
    return (
        -hit["score"],
        _citation(hit["target"]),
        source,
    )


def _kwic(item: dict[str, Any], lemmata: set[str], context: int) -> list[str]:
    record = item["record"]
    words = record.get("woerter", [])
    features = item["word_features"]
    results = []
    for index, word in enumerate(words):
        if not isinstance(word, dict) or not (features[index] & lemmata):
            continue
        start = max(0, index - context)
        end = min(len(words), index + context + 1)
        left = " ".join(
            str(part.get("wert", ""))
            for part in words[start:index]
            if isinstance(part, dict)
        )
        keyword = str(word.get("wert", ""))
        right = " ".join(
            str(part.get("wert", ""))
            for part in words[index + 1 : end]
            if isinstance(part, dict)
        )
        results.append(f"{left} [[{keyword}]] {right}".strip())
    return results or [str(record.get("atf", ""))]


def print_hits(
    hits: list[dict[str, Any]], context: int, query_description: str = ""
) -> None:
    if query_description:
        print(query_description)
    if not hits:
        print("Keine passenden Zeilen gefunden.")
        return
    for number, hit in enumerate(hits, 1):
        print(
            f"\n{number:>3}. {hit['score']:.4f} | "
            f"{_citation(hit['target'])}"
        )
        print("     Gemeinsame Lemmata: " + ", ".join(hit["shared"]))
        if hit["related_shared"]:
            print("     Über Wortfamilie: " + ", ".join(hit["related_shared"]))
        if hit["source"]:
            print("     Ausgang: " + _citation(hit["source"]))
            for line in _kwic(hit["source"], set(hit["shared"]), context):
                print("       " + line)
        for line in _kwic(hit["target"], set(hit["shared"]), context):
            print("       " + line)


def print_overview(index: CorpusIndex) -> None:
    print("Korpusübersicht")
    for dataset, stats in index.statistics.items():
        word_count = stats["words"]
        line_count = stats["lines"]
        annotated_percent = (
            100 * stats["annotated_words"] / word_count if word_count else 0
        )
        complete_percent = (
            100 * stats["complete_lines"] / line_count if line_count else 0
        )
        print(f"\n{dataset}")
        print(f"  Texte: {len(stats['texts'])}; Zeilen: {line_count}; Wörter: {word_count}")
        print(
            f"  Lemmatisierte Wörter: {stats['annotated_words']} "
            f"({annotated_percent:.1f} %)"
        )
        print(
            f"  Vollständig lemmatisierte Zeilen: {stats['complete_lines']} "
            f"({complete_percent:.1f} %)"
        )
        if stats["periods"]:
            print("  Perioden: " + ", ".join(sorted(stats["periods"])))
        if stats["genres"]:
            print("  Gattungen: " + ", ".join(sorted(stats["genres"])))
        else:
            print("  Gattungen: in diesem Snapshot nicht vorhanden")
        if stats["statuses"]:
            status_text = ", ".join(
                f"{name}: {count}"
                for name, count in sorted(stats["statuses"].items())
            )
            print("  Erhaltungszustand: " + status_text)


def _add_data_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--daten",
        type=Path,
        default=DATA_DIR,
        help="Ordner mit den Snapshot-Dateien (Standard: ./daten)",
    )


def _add_search_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--minimum-shared", type=int, default=2)
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--kontext", type=int, default=5)
    parser.add_argument(
        "--expand-related",
        action="store_true",
        help="Ein Schritt in derived/derivedFrom, mit geringerem Gewicht",
    )
    _add_data_argument(parser)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    line = commands.add_parser("line", help="Eine Zeile im Gesamtkorpus suchen")
    line.add_argument("--dataset", choices=DATASETS, default="ebl_korpus")
    line.add_argument("--text", required=True)
    line.add_argument("--line", required=True)
    line.add_argument("--manuskript")
    _add_search_arguments(line)

    compare = commands.add_parser(
        "compare", help="Zwei ausgewählte Texte miteinander vergleichen"
    )
    compare.add_argument("--source-dataset", choices=DATASETS, default="ebl_korpus")
    compare.add_argument("--source-text", required=True)
    compare.add_argument("--target-dataset", choices=DATASETS, default="oracc")
    compare.add_argument("--target-text", required=True)
    _add_search_arguments(compare)

    lemma = commands.add_parser(
        "lemma", help="Konkordanz nach einem oder mehreren Lemmata"
    )
    lemma.add_argument("--lemma", nargs="+", required=True)
    lemma.add_argument("--limit", type=int, default=100)
    lemma.add_argument("--kontext", type=int, default=5)
    lemma.add_argument(
        "--expand-related",
        action="store_true",
        help="Ein Schritt in derived/derivedFrom, mit geringerem Gewicht",
    )
    _add_data_argument(lemma)

    overview = commands.add_parser("overview", help="Korpus- und Annotationszahlen")
    _add_data_argument(overview)
    return parser.parse_args()


def run(args: argparse.Namespace) -> None:
    if args.command == "overview":
        print_overview(CorpusIndex.build(args.daten))
        return
    if args.limit < 1:
        raise ValueError("--limit muss mindestens 1 sein.")
    if args.kontext < 0:
        raise ValueError("--kontext darf nicht negativ sein.")

    index = CorpusIndex.build(args.daten, expand_related=args.expand_related)
    if args.command == "line":
        if args.minimum_shared < 2:
            raise ValueError("--minimum-shared muss mindestens 2 sein.")
        query_id = index.find_query(
            args.dataset, args.text, args.line, args.manuskript
        )
        query = index.rows[query_id]
        if not query["weights"]:
            raise ValueError("Die Ausgangszeile enthält keine verwendbaren Lemmata.")
        hits = index.search_line(
            query_id, args.minimum_shared, args.limit
        )
        print_hits(hits, args.kontext, "Ausgang: " + _citation(query))
    elif args.command == "compare":
        if args.minimum_shared < 2:
            raise ValueError("--minimum-shared muss mindestens 2 sein.")
        hits = index.compare_texts(
            args.source_dataset,
            args.source_text,
            args.target_dataset,
            args.target_text,
            args.minimum_shared,
            args.limit,
        )
        print_hits(
            hits,
            args.kontext,
            f"Vergleich: {args.source_text} -> {args.target_text}",
        )
    else:
        lemmata = [lemma.strip() for lemma in args.lemma]
        hits = index.search_lemmas(lemmata, args.limit)
        print_hits(hits, args.kontext, "Konkordanz: " + " AND ".join(lemmata))


def main() -> int:
    try:
        run(parse_args())
    except (OSError, ValueError) as error:
        print(f"Fehler: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
