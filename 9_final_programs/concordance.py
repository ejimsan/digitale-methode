"""Call original Module 1 for every candidate combination and export expressions."""
import csv
import importlib.util
import json
from collections import defaultdict
from itertools import product
from math import prod
from pathlib import Path
from dictionary import oracc_links

ORACC_ONLY = '__MODULE3_ORACC_ONLY__'
DATASETS = ('ebl_korpus', 'ebl_korpus_manuskripte', 'oracc')

def prepare_groups(words, db, oracc_heads):
    wanted = {row['lemma'] for word in words for row in word['search_selected']
              if row['source'] == 'Oracc'}
    reverse = defaultdict(list)
    for eid, record in db.items():
        for head in oracc_links(record, oracc_heads) & wanted:
            reverse[head].append(eid)
    groups = []
    for word in words:
        options = []
        for row in word['search_selected']:
            if row['source'] == 'eBL':
                variants = [(row['lemma'], tuple(sorted(oracc_links(db[row['lemma']], oracc_heads))))]
            else:
                # No guessed homograph mapping: only explicit dictionary correspondences.
                ebl_ids = sorted(reverse.get(row['lemma'], ())) or [ORACC_ONLY]
                variants = [(eid, (row['lemma'],)) for eid in ebl_ids]
            options.append({'candidate': row, 'variants': variants})
        if not options:
            raise ValueError('Every input word must have at least one selected search entry.')
        groups.append(options)
    return groups


def group_targets(groups, module):
    """Union within an input group; groups themselves remain separate."""
    ebl_targets, oracc_targets = [], []
    for group in groups:
        ebl = {eid for option in group for eid, _ in option['variants'] if eid != ORACC_ONLY}
        oracc = {key for option in group for _, heads in option['variants'] for head in heads
                 if (key := module._oracc_schluessel(head)) is not None}
        ebl_targets.append(ebl)
        oracc_targets.append(oracc)
    return ebl_targets, oracc_targets


def load_module1(root=None):
    root = Path(root) if root else Path(__file__).resolve().parent.parent
    path = root / '1_konkordanz' / 'keyword_in_context_2.py'
    if not path.is_file():
        raise FileNotFoundError(f'Module 1 not found: {path}. Keep the course folder structure.')
    spec = importlib.util.spec_from_file_location('_course_module1_concordance', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CorpusIndex:
    def __init__(self, module, groups):
        self.module = module
        self.rows = {}
        self.postings = {name: defaultdict(set) for name in DATASETS}
        self.active = {name: set() for name in DATASETS}
        self.stats = {}
        ebl_groups, oracc_groups = group_targets(groups, module)
        original_reader = module._lese_jsonl_gz
        original_reference = module._belegangabe
        for dataset in DATASETS:
            target_groups = oracc_groups if dataset == 'oracc' else ebl_groups
            wanted = set().union(*target_groups)
            scanned = retained = 0
            for number, row in enumerate(original_reader(module.DATENORDNER / f'{dataset}.jsonl.gz')):
                scanned += 1
                if dataset == 'oracc':
                    terms = module._oracc_schluessel_im_eintrag(row)
                else:
                    terms = {lemma for word in row.get('woerter', []) for lemma in word.get('lemma', [])}
                if not all(terms & targets for targets in target_groups):
                    continue
                identity = f'{dataset}:{number}'
                copy = dict(row, _module3_id=identity)
                self.rows[identity] = {'dataset': dataset, 'record': copy,
                                       'reference': original_reference(dataset, row)}
                for term in terms & wanted:
                    self.postings[dataset][term].add(identity)
                retained += 1
            self.stats[dataset] = {'scanned': scanned, 'retained': retained}
            print(f'Indexed {dataset}: {scanned} lines, {retained} potentially relevant.', flush=True)
        # Bind only this private imported module instance; no source files are changed.
        module._lese_jsonl_gz = self.read_active
        module._belegangabe = lambda dataset, row: row['_module3_id']

    def read_active(self, path):
        for identity in sorted(self.active.get(path.name.removesuffix('.jsonl.gz'), ())):
            yield self.rows[identity]['record']

    def search(self, query):
        for dataset in DATASETS:
            intersections = []
            for eid, heads in query:
                if dataset == 'oracc':
                    keys = [self.module._oracc_schluessel(head) for head in heads]
                    found = set().union(*(self.postings[dataset].get(key, set()) for key in keys))
                else:
                    found = self.postings[dataset].get(eid, set())
                intersections.append(found)
            self.active[dataset] = set.intersection(*map(set, intersections))
        return self.module.suche_belege(list(query))


def matched_forms(module, dataset, record, query):
    forms = []
    for eid, heads in query:
        keys = {key for head in heads if (key := module._oracc_schluessel(head)) is not None}
        selected = []
        for word in record.get('woerter', []):
            raw = word.get('oracc')
            matches = (isinstance(raw, str) and module._oracc_schluessel(raw) in keys
                       if dataset == 'oracc' else eid in word.get('lemma', []))
            if matches:
                selected.append(word.get('wert', ''))
        forms.append(selected)
    return forms


def search_combinations(words, db, oracc_heads, module=None):
    module = module or load_module1()
    groups = prepare_groups(words, db, oracc_heads)
    total = prod(len(group) for group in groups)
    print(f'\nSearching {total} candidate combinations in Module 1 (same line, any order).', flush=True)
    index = CorpusIndex(module, groups)
    hits, queries, cache = {}, [], {}
    calls = 0
    for number, combination in enumerate(product(*groups), 1):
        entry = {'id': number, 'candidates': [option['candidate'] for option in combination], 'hit_ids': []}
        # Multiple explicitly linked eBL homonyms remain alternatives, never silently chosen.
        for query in product(*(option['variants'] for option in combination)):
            if query not in cache:
                cache[query] = index.search(query)
                calls += 1
            for identity, left, keyword, right in cache[query]:
                source = index.rows[identity]
                record = source['record']
                if identity not in hits:
                    hits[identity] = {'id': identity, 'dataset': source['dataset'],
                                      'reference': source['reference'], 'text': record.get('text', ''),
                                      'line': record.get('zeile', ''), 'period': record.get('periode', ''),
                                      'manuscript': record.get('manuskript', ''),
                                      'manuscript_line': record.get('manuskript_zeile', ''),
                                      'atf': record.get('atf', ''),
                                      'surface_line': ' '.join(w.get('wert', '') for w in record.get('woerter', [])),
                                      'matches': [], 'kwic': []}
                hit = hits[identity]
                kwic = [source['reference'], left, keyword, right]
                if kwic not in hit['kwic']:
                    hit['kwic'].append(kwic)
                match = {'combination_id': number, 'forms': matched_forms(module, source['dataset'], record, query)}
                if match not in hit['matches']:
                    hit['matches'].append(match)
                if identity not in entry['hit_ids']:
                    entry['hit_ids'].append(identity)
        entry['hit_count'] = len(entry['hit_ids'])
        queries.append(entry)
        if number % 100 == 0 or number == total:
            print(f'  Checked {number}/{total} combinations; {len(hits)} distinct matching lines.', flush=True)
    return {'combination_count': total, 'module1_calls': calls, 'corpus_index': index.stats,
            'search_scope': 'same corpus row; all input groups required; no order or adjacency constraint',
            'queries': queries, 'hits': list(hits.values())}


def text_report(report):
    lines = ['MODULE 3 -> MODULE 1',
             'Inputs: ' + ', '.join(word['query'] for word in report['words']),
             f"Candidate combinations: {report['combination_count']}",
             f"Distinct matching lines: {len(report['hits'])}",
             'Scope: all input words in the same line; no fixed order or adjacency.', '']
    queries = {query['id']: query for query in report['queries']}
    if not report['hits']:
        lines.append('No matching corpus lines found.')
    for hit in report['hits']:
        lines.extend([f"{hit['dataset']} | {hit['reference']}",
                      'Text: ' + (hit['atf'] or hit['surface_line'])])
        for match in hit['matches']:
            query = queries[match['combination_id']]
            parts = [f"{word['query']} -> {candidate['lemma']} ({candidate['source']}): "
                     + ' / '.join(forms)
                     for word, candidate, forms in zip(report['words'], query['candidates'], match['forms'])]
            lines.append(f"  Combination {query['id']}: " + '; '.join(parts))
        lines.append('')
    return '\n'.join(lines)


def save_report(report, prefix, json_path=None):
    prefix = Path(prefix).expanduser()
    prefix.parent.mkdir(parents=True, exist_ok=True)
    json_file = Path(json_path).expanduser() if json_path else prefix.with_suffix('.json')
    json_file.parent.mkdir(parents=True, exist_ok=True)
    json_file.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf8')
    text_file = prefix.with_suffix('.txt')
    text_file.write_text(text_report(report) + '\n', encoding='utf8')
    csv_file = prefix.with_suffix('.csv')
    with csv_file.open('w', newline='', encoding='utf-8-sig') as output:
        writer = csv.writer(output)
        writer.writerow(['dataset', 'text', 'line', 'manuscript', 'manuscript_line',
                         'reference', 'combination', 'original_text', 'matched_forms'])
        for hit in report['hits']:
            for match in hit['matches']:
                writer.writerow([hit['dataset'], hit['text'], hit['line'], hit['manuscript'],
                                 hit['manuscript_line'], hit['reference'], match['combination_id'],
                                 hit['atf'] or hit['surface_line'],
                                 json.dumps(match['forms'], ensure_ascii=False)])
    print('Saved:', json_file, text_file, csv_file, sep='\n  ')
    return json_file, text_file, csv_file

