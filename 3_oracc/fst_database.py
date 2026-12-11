"""Read the verb forms precomputed by BabyFST for Type 2."""
import lzma
import shutil
import sqlite3
import tempfile
import unicodedata
from pathlib import Path

DEFAULT_PATH = Path(__file__).with_name('fst_verbs.sqlite')
BUNDLED_PATH = DEFAULT_PATH.with_suffix('.sqlite.xz')
SCHEMA_VERSION = 2
SCHEMA = '''
CREATE TABLE metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE verbs (id INTEGER PRIMARY KEY, lemma TEXT NOT NULL UNIQUE);
CREATE TABLE patterns (id INTEGER PRIMARY KEY, suffix TEXT NOT NULL UNIQUE);
CREATE TABLE surfaces (id INTEGER PRIMARY KEY, spelling TEXT NOT NULL);
CREATE TABLE generated (
    verb_id INTEGER REFERENCES verbs(id),
    pattern_id INTEGER REFERENCES patterns(id),
    surface_id INTEGER REFERENCES surfaces(id),
    PRIMARY KEY (verb_id, pattern_id, surface_id)
) WITHOUT ROWID;
'''


class VerbDatabase:
    def __init__(self, path):
        self.path = Path(path).resolve()
        self.connection = self._unpacked = None
        try:
            sqlite_file = self.path
            if self.path.suffix == '.xz':
                self._unpacked = tempfile.TemporaryDirectory(prefix='module3-fst-')
                sqlite_file = Path(self._unpacked.name) / DEFAULT_PATH.name
                with lzma.open(self.path, 'rb') as source, sqlite_file.open('wb') as destination:
                    shutil.copyfileobj(source, destination, length=1024 * 1024)
            self.connection = sqlite3.connect(sqlite_file.as_uri() + '?mode=ro', uri=True)
            if self.connection.execute('PRAGMA user_version').fetchone()[0] != SCHEMA_VERSION:
                raise ValueError('unsupported verb database version')
            self.metadata = dict(self.connection.execute('SELECT key, value FROM metadata'))
            self.patterns = int(self.metadata['rule_patterns'])
            if not self.patterns or not int(self.metadata['generated_pairs']):
                raise ValueError('empty verb database')
        except BaseException:
            self.close()
            raise

    def close(self):
        try:
            if self.connection is not None:
                self.connection.close()
        finally:
            if self._unpacked is not None:
                self._unpacked.cleanup()

    def forms(self, names):
        """Use exact BabyFST lemma spellings; leave tolerant matching to the dictionaries."""
        generated = set()
        attempted = accepted = 0
        for name in sorted({unicodedata.normalize('NFC', name) for name in names if name}):
            verb = self.connection.execute('SELECT id FROM verbs WHERE lemma = ?', (name,)).fetchone()
            if verb is None:
                continue
            attempted += self.patterns
            patterns = set()
            for pattern, spelling in self.connection.execute('''
                SELECT g.pattern_id, s.spelling FROM generated AS g
                JOIN surfaces AS s ON s.id = g.surface_id WHERE g.verb_id = ?
            ''', verb):
                patterns.add(pattern)
                generated.add(spelling)
            accepted += len(patterns)
        return generated, attempted, accepted

