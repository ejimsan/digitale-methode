#!/usr/bin/env python3
"""Repeated word input -> lemma expansion/selection -> original Module 1 search."""
import argparse
import sqlite3
import sys
from contextlib import closing
from datetime import datetime
from functools import cached_property, partial
from lzma import LZMAError
from pathlib import Path
from dictionary import DATA_DIR, indices, input_spelling, load_ebl, load_oracc, type1
from fst_database import BUNDLED_PATH, DEFAULT_PATH, VerbDatabase
from morphology import combine, generate, locate, morphology_rules, type2, type3
from display import choose_search_results, print_columns, print_final, save_json, select
from concordance import save_report, search_combinations, text_report

class LemmaPipeline:
    def __init__(self, args):
        self.args = args
        self.db, self.ebl_index = load_ebl(DATA_DIR / 'ebl_woerterbuch.jsonl.gz')
        self.oracc_heads, self.oracc_forms = load_oracc(DATA_DIR / 'oracc.jsonl.gz')
        self.parents, self.children, self.resolve = indices(self.db)
        self.verb_db = None

    @cached_property
    def type2_source(self):
        """Open the generation source only after the user picks a dictionary lemma."""
        unavailable = (None, {'source': None, 'rule_patterns': 0})
        if self.args.no_fst:
            return unavailable
        if not self.args.live_fst:
            path = self.args.fst_db or (BUNDLED_PATH if BUNDLED_PATH.is_file() else DEFAULT_PATH)
            try:
                self.verb_db = VerbDatabase(path)
            except (OSError, EOFError, LZMAError, sqlite3.Error, KeyError, ValueError) as error:
                print(f'WARNING: verb database unavailable ({path}): {error}')
            else:
                return self.verb_db.forms, {'source': 'database', 'rule_patterns': self.verb_db.patterns}
        try:
            binary, model = locate(self.args.flookup, self.args.transducer)
        except (OSError, RuntimeError) as error:
            print('WARNING:', error)
            return unavailable
        return (partial(generate, binary=binary, model=model),
                {'source': 'live BabyFST', 'rule_patterns': len(morphology_rules())})

    def close(self):
        if self.verb_db:
            self.verb_db.close()

    def expand(self, word):
        if not word or any(character in word for character in '\n\r\t'):
            raise ValueError('Enter one non-empty word, without tabs or line breaks.')
        print(f'\nINPUT: {word}')
        direct_queries = list(dict.fromkeys([word, input_spelling(word)]))
        candidates = type1(direct_queries, self.db, self.ebl_index, self.oracc_heads, self.parents)
        output = {'query': word, 'direct_queries': direct_queries,
                  'type1_candidates': candidates, 'final': []}
        if not candidates:
            print('No dictionary candidates. Try another word.')
            return output
        chosen = select(candidates, self.args.all_seeds)
        selected_o = {row['id'] for row in chosen if row['source'] == 'Oracc'}
        selected_e = {row['id'] for row in chosen if row['source'] == 'eBL'}
        matches_o, matches_e, diagnostics = {}, {}, []
        get_forms, inventory = self.type2_source
        if get_forms:
            matches_o, matches_e, diagnostics = type2(
                selected_o, selected_e, self.db, self.oracc_forms, self.resolve, get_forms)
        elif not self.args.no_fst:
            print('Type 2 unavailable without the verb database or BabyFST.')
        relations_o, relations_e = type3(selected_e | set(matches_e), self.db,
                                         self.parents, self.children, self.oracc_heads)
        final = combine(selected_o, selected_e, matches_o, matches_e, relations_o, relations_e)
        print_columns('TYPE 2 — BabyFST matches (blue)', sorted(matches_o), sorted(matches_e), 2)
        print_columns('TYPE 3 — direct relations (green)', sorted(relations_o), sorted(relations_e), 3)
        output.update({'selected': chosen, 'type2': {'Oracc': dict(matches_o), 'eBL': dict(matches_e)},
                       'type3': {'Oracc': dict(relations_o), 'eBL': dict(relations_e)},
                       'final': final, 'fst_diagnostics': diagnostics,
                       'fst_inventory': inventory})
        return output


def add_another():
    while True:
        answer = input('\nAdd another input word? [y/N]: ').strip().casefold()
        if answer in ('y', 'yes', 'j', 'ja', '是', '好'):
            return True
        if answer in ('', 'n', 'no', 'nein', '否', '不'):
            return False
        print('Please answer y or n.')


def collect_words(pipeline, args):
    words = []
    pending = list(args.words or ([args.word] if args.word else []))
    while True:
        word = pending.pop(0) if pending else input('Enter word: ').strip()
        result = pipeline.expand(word)
        if not result['final']:
            if args.words or args.single:
                raise ValueError(f'No candidates for {word!r}; no partial multi-word search was run.')
            continue
        if args.single:
            return [result]
        result['search_selected'] = choose_search_results(result['final'], args.all_results)
        words.append(result)
        if pending:
            continue
        if args.words or not add_another():
            return words


def run(args):
    with closing(LemmaPipeline(args)) as pipeline:
        words = collect_words(pipeline, args)
        if args.single:
            print_final(words[0]['final'])
            save_json(args.json, words[0])
            return words[0]
        report = search_combinations(words, pipeline.db, pipeline.oracc_heads)
    report['words'] = words
    print('\n' + text_report(report))
    default = Path(__file__).resolve().parent / 'results' / datetime.now().strftime('concordance_%Y%m%d_%H%M%S_%f')
    save_report(report, args.output or default, args.json)
    return report


def main():
    parser = argparse.ArgumentParser(description='Expand input words, select entries, search Module 1.')
    parser.add_argument('word', nargs='?', help='First word; the next words are requested interactively')
    parser.add_argument('--words', nargs='+', help='Provide all input words on the command line')
    parser.add_argument('--all-seeds', action='store_true', help='Select all Type 1 starting entries')
    parser.add_argument('--all-results', action='store_true', help='Use all final entries for each word')
    parser.add_argument('--no-fst', '--no-generation', dest='no_fst', action='store_true',
                        help='Skip Type 2 expansion')
    fst_source = parser.add_mutually_exclusive_group()
    fst_source.add_argument('--fst-db', type=Path, help='Use a different SQLite verb database')
    fst_source.add_argument('--live-fst', action='store_true',
                            help='Generate Type 2 forms with BabyFST instead of the database')
    parser.add_argument('--flookup', help='Path to flookup')
    parser.add_argument('--transducer', help='Path to the compiled BabyFST model')
    parser.add_argument('--json', help='JSON output filename')
    parser.add_argument('--output', help='Prefix for TXT/CSV/JSON concordance files')
    parser.add_argument('--single', action='store_true', help='Previous single-word expansion without concordance')
    args = parser.parse_args()
    if args.word and args.words:
        parser.error('Use either a first word or --words, not both.')
    if args.single and args.words and len(args.words) != 1:
        parser.error('--single accepts one word only.')
    try:
        run(args)
        return 0
    except (OSError, RuntimeError, ValueError, EOFError, sqlite3.Error) as error:
        print('ERROR:', error, file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print('\nCancelled.', file=sys.stderr)
        return 130


if __name__ == '__main__':
    sys.exit(main())
