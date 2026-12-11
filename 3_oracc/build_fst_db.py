#!/usr/bin/env python3
"""Run BabyFST in bulk and rebuild the read-only database for Module 3."""
import argparse
import gzip
import hashlib
import json
import lzma
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unicodedata
from contextlib import closing
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from dictionary import DATA_DIR, flat, oracc_head
from fst_database import BUNDLED_PATH, DEFAULT_PATH, SCHEMA, SCHEMA_VERSION
from morphology import locate, morphology_rules

EBL_DICTIONARY = 'ebl_woerterbuch.jsonl.gz'
ORACC = 'oracc.jsonl.gz'


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as source:
        for block in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def json_lines(path):
    with gzip.open(path, 'rt', encoding='utf-8') as source:
        for line in source:
            yield json.loads(line)


def verb_inventory(data, lexicon):
    """Use official BabyFST verbs, course verb headwords and explicit eBL aliases."""
    with ZipFile(lexicon) as archive, archive.open('akkadian_verbs_new.lexc') as entries:
        pattern = re.compile(r'^([^\s:!+]+)\+V\+')
        fst = {match[1] for line in entries if (match := pattern.match(line.decode('utf-8').lstrip()))}
    if not fst:
        raise ValueError('no BabyFST verb lemmas found in the lexicon')

    ebl, oracc = set(), set()
    paths = [data / EBL_DICTIONARY, data / ORACC]
    for record in json_lines(paths[0]):
        if 'V' in (record.get('pos') or []):
            ebl.add(flat(record.get('lemma')))
            ebl.update(flat(word.get('lemma')) for word in record.get('oraccWords') or []
                       if isinstance(word, dict))

    for row in json_lines(paths[1]):
        for word in row.get('woerter', []):
            citation = word.get('oracc') or ''
            if citation.rpartition(']')[2].split('/')[0] == 'V':
                oracc.add(oracc_head(citation))

    def valid(text):
        return bool(text.strip()) and not any(c in text for c in '\n\r\t\0')

    verbs = sorted({unicodedata.normalize('NFC', name) for name in fst | ebl | oracc
                    if valid(name) and '+' not in name})
    return verbs, paths, {'babyfst': len(fst), 'ebl_with_aliases': len(ebl - {''}),
                          'oracc': len(oracc - {''})}


def fst_rows(requests, binary, model):
    """Read one complete result block per request from one running flookup process."""
    command = [str(binary), '-i', str(model)]
    with tempfile.TemporaryFile() as batch, tempfile.TemporaryFile() as errors:
        for request in requests():
            batch.write((request + '\n').encode('utf-8'))
        batch.seek(0)
        with subprocess.Popen(command, stdin=batch, stdout=subprocess.PIPE, stderr=errors,
                              text=True, encoding='utf-8') as process:
            try:
                for request in requests():
                    results = set()
                    seen = False
                    while (line := process.stdout.readline()) and line.strip():
                        source, sep, answer = line.rstrip('\r\n').partition('\t')
                        if not sep or source != request:
                            raise RuntimeError(f'unexpected flookup result for {request!r}')
                        seen = True
                        if answer and answer not in ('?', '???') and not answer.endswith('+?'):
                            results.add(answer)
                    if not seen or not line:
                        errors.seek(0)
                        detail = errors.read(800).decode('utf-8', errors='replace').strip()
                        raise RuntimeError(f'incomplete flookup results for {request!r}: {detail}')
                    yield request, results
                if process.stdout.read().strip() or process.wait():
                    raise RuntimeError('flookup returned unexpected extra output or failed')
            finally:
                if process.poll() is None:
                    process.kill()


def fill_generated(connection, verbs, binary, model):
    patterns = morphology_rules()
    verb_ids = {name: i for i, name in enumerate(verbs, 1)}
    pattern_ids = {tag: i for i, tag in enumerate(patterns, 1)}
    connection.executemany('INSERT INTO verbs(lemma, id) VALUES (?, ?)', verb_ids.items())
    connection.executemany('INSERT INTO patterns(suffix, id) VALUES (?, ?)', pattern_ids.items())

    def requests():
        return (name + pattern for name in verbs for pattern in patterns)

    surfaces, surface_rows, generated_rows, productive_verbs = {}, [], [], set()
    accepted = pairs = 0

    def flush():
        connection.executemany('INSERT INTO surfaces VALUES (?, ?)', surface_rows)
        connection.executemany('INSERT INTO generated VALUES (?, ?, ?)', generated_rows)
        surface_rows.clear()
        generated_rows.clear()

    print(f'Generating {len(verbs):,} verb spellings × {len(patterns)} patterns…', flush=True)
    for analysis, results in fst_rows(requests, binary, model):
        if not results:
            continue
        name, tag = analysis.split('+V', 1)
        verb_id, pattern_id = verb_ids[name], pattern_ids['+V' + tag]
        productive_verbs.add(verb_id)
        accepted += 1
        pairs += len(results)
        for spelling in sorted(results):
            if spelling not in surfaces:
                surfaces[spelling] = len(surfaces) + 1
                surface_rows.append((surfaces[spelling], spelling))
            generated_rows.append((verb_id, pattern_id, surfaces[spelling]))
        if len(generated_rows) >= 20_000:
            flush()
    flush()
    if not pairs:
        raise RuntimeError('the model returned no generated forms; database was not replaced')
    return {'verb_spellings': len(verbs), 'productive_spellings': len(productive_verbs),
            'rule_patterns': len(patterns), 'attempted_analyses': len(verbs) * len(patterns),
            'successful_analyses': accepted, 'generated_pairs': pairs,
            'distinct_generated_spellings': len(surfaces)}


def publish_database(database, target):
    if target.suffix == '.xz':
        print('Compressing the database for distribution…', flush=True)
        packed = database.with_suffix('.sqlite.xz')
        with database.open('rb') as source, lzma.open(packed, 'wb', preset=6) as destination:
            shutil.copyfileobj(source, destination, length=1024 * 1024)
        packed.replace(target)
    else:
        database.replace(target)


def build(args):
    binary, model = locate(args.flookup, args.transducer)
    verbs, paths, sources = verb_inventory(args.data, args.lexicon)
    info = {'model_sha256': sha256(model), 'lexicon_sha256': sha256(args.lexicon),
            'course_snapshot_sha256': {path.name: sha256(path) for path in paths},
            'inventory_source_counts': sources}
    target = args.output.resolve()
    if target in {Path(p).resolve() for p in (binary, model, args.lexicon, *paths)}:
        raise ValueError('database output must not overwrite an input file')
    with tempfile.TemporaryDirectory(prefix='.fst-build-', dir=target.parent) as folder:
        database = Path(folder) / DEFAULT_PATH.name
        with closing(sqlite3.connect(database)) as conn, conn:
            conn.execute('PRAGMA foreign_keys = ON')
            conn.execute(f'PRAGMA user_version = {SCHEMA_VERSION}')
            conn.executescript(SCHEMA)
            info.update(fill_generated(conn, verbs, binary, model))
            conn.executemany('INSERT INTO metadata VALUES (?, ?)',
                             ((key, json.dumps(value, ensure_ascii=False)) for key, value in info.items()))
            if conn.execute('PRAGMA quick_check').fetchone() != ('ok',):
                raise RuntimeError('SQLite integrity check failed')
        publish_database(database, target)
    print(json.dumps(info, ensure_ascii=False, indent=2))
    print(f'Database saved to {target}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lexicon', type=Path, required=True, help='Official BabyFST src/lexc.zip')
    parser.add_argument('--data', type=Path, default=DATA_DIR, help='Course daten directory')
    parser.add_argument('--output', type=Path, default=BUNDLED_PATH,
                        help='Database filename (.sqlite.xz for distribution, .sqlite for raw SQLite)')
    parser.add_argument('--flookup', help='Path to flookup')
    parser.add_argument('--transducer', help='Path to the compiled BabyFST model')
    try:
        build(parser.parse_args())
        return 0
    except (OSError, ValueError, RuntimeError, sqlite3.Error, BadZipFile, KeyError) as error:
        print(f'ERROR: {error}', file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print('Build cancelled.', file=sys.stderr)
        return 130


if __name__ == '__main__':
    sys.exit(main())
