"""Local dictionary data, eBL input conventions, explicit links and Type 1."""
import gzip
import json
import re
import unicodedata
from collections import defaultdict, deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA_DIR = HERE.parent / 'daten'

def input_spelling(value):
    """eBL dictionary keyboard conventions (not syllabic transliteration cleanup)."""
    value = unicodedata.normalize('NFC', str(value or '')).casefold().strip()
    # Triple vowels must be replaced before double vowels for pasted ASCII input.
    replacements = [('sz', 'š'), ('s,', 'ṣ'), ('ş', 'ṣ'), ('t,', 'ṭ'),
                    ('aaa', 'â'), ('eee', 'ê'), ('iii', 'î'), ('uuu', 'û'),
                    ('āa', 'â'), ('ēe', 'ê'), ('īi', 'î'), ('ūu', 'û'),
                    ('aa', 'ā'), ('ee', 'ē'), ('ii', 'ī'), ('uu', 'ū'),
                    ('h,', 'ḫ')]
    for original, replacement in replacements:
        value = value.replace(original, replacement)
    return unicodedata.normalize('NFC', value)


def search_key(value):
    """eBL-like non-precise dictionary comparison; never use for relation identity."""
    value = input_spelling(value)
    return ''.join(character for character in unicodedata.normalize('NFD', value)
                   if unicodedata.category(character) != 'Mn')


def key(value):
    """Use a tolerant spelling for comparison, without changing display names."""
    value = unicodedata.normalize('NFC', str(value or '')).casefold()
    replacements = [('sz', 'š'), ('s,', 'ṣ'), ('t,', 'ṭ'), ('h,', 'ḫ'),
                    ('ā', 'a'), ('ē', 'e'), ('ī', 'i'), ('ū', 'u')]
    for original, replacement in replacements:
        value = value.replace(original, replacement)
    return value.strip()


def flat(value):
    """eBL sometimes stores a lemma as a list of words."""
    return ' '.join(map(str, value)).strip() if isinstance(value, list) else str(value or '').strip()


def oracc_head(citation):
    """parāsu[cut (off)]V -> parāsu."""
    return str(citation or '').split('[', 1)[0].strip()


def load_ebl(path):
    entries = {}
    index = defaultdict(list)
    with gzip.open(path, 'rt', encoding='utf8') as source:
        for line in source:
            record = json.loads(line)
            eid = record.get('_id')
            if not eid:
                continue
            entries[eid] = record
            fields = [('headword', [record.get('lemma')]),
                      ('forms', record.get('forms') or []),
                      ('oraccWords', record.get('oraccWords') or [])]
            for field, items in fields:
                for item in items:
                    if isinstance(item, dict):
                        item = item.get('lemma') or item.get('citationForm') or item.get('word')
                    name = flat(item)
                    if name:
                        index[key(name)].append((eid, field, name))
    return entries, index


def load_oracc(path):
    heads = defaultdict(set)
    forms = defaultdict(lambda: defaultdict(lambda: {'count': 0, 'examples': []}))
    with gzip.open(path, 'rt', encoding='utf8') as source:
        for line in source:
            record = json.loads(line)
            for word in record.get('woerter', []):
                lemma = word.get('oracc') or ''
                surface = word.get('wert') or ''
                if not lemma or not surface:
                    continue
                heads[key(oracc_head(lemma))].add(lemma)
                occurrence = forms[lemma][surface]
                occurrence['count'] += 1
                if len(occurrence['examples']) < 2:
                    occurrence['examples'].append(f"{record.get('text', '')}:{record.get('zeile', '')}")
    return heads, forms


def normalized(value):
    """Dictionary comparison: ignore case, vowel length and trailing homonym."""
    return re.sub(r'\s+(?:[ivx]+|\d+)$', '', key(value)).strip()


def refs(obj):
    """Read lemma/homonym references, including nested eBL lists."""
    if isinstance(obj, dict):
        if obj.get('lemma'):
            yield flat(obj['lemma']), str(obj.get('homonym') or '')
        else:
            for value in obj.values():
                yield from refs(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from refs(value)


def derived_lists(record):
    """Keep each outer derived list separate, with its original one-based index."""
    derived = record.get('derived') or []
    if not isinstance(derived, list):
        derived = [derived]
    # Older snapshots can contain one flat list instead of a list of lists.
    if derived and all(isinstance(item, dict) and item.get('lemma') for item in derived):
        derived = [derived]
    for number, group in enumerate(derived, 1):
        references = list(dict.fromkeys(refs(group)))
        if references:
            yield number, references


def indices(db):
    """Resolve local eBL references and build direct parent/child relations."""
    heads = defaultdict(set)
    aliases = defaultdict(set)
    for eid, record in db.items():
        homonym = str(record.get('homonym') or '')
        heads[(normalized(flat(record.get('lemma'))), homonym)].add(eid)
        for word in record.get('oraccWords') or []:
            if isinstance(word, dict) and word.get('lemma'):
                aliases[(normalized(word['lemma']), homonym)].add(eid)

    def resolve(word, homonym):
        identity = (normalized(word), homonym)
        return heads.get(identity, set()) or aliases.get(identity, set())

    parents = defaultdict(set)
    children = defaultdict(set)
    for eid, record in db.items():
        for word, homonym in refs(record.get('derivedFrom')):
            for parent in resolve(word, homonym) - {eid}:
                parents[eid].add(parent)
                children[parent].add(eid)
        for word, homonym in refs(record.get('derived')):
            for child in resolve(word, homonym) - {eid}:
                children[eid].add(child)
                parents[child].add(eid)
    return parents, children, resolve


def oracc_links(record, oracc_heads):
    """Use explicit eBL correspondences and check their guidewords."""
    result = set()
    for word in record.get('oraccWords') or []:
        if not isinstance(word, dict) or not word.get('lemma'):
            continue
        for candidate in oracc_heads.get(key(word['lemma']), ()):
            guide = word.get('guideWord')
            match = re.search(r'\[([^]]+)\]', candidate)
            if guide and (not match or key(match.group(1)) != key(guide)):
                continue
            result.add(candidate)
    return result


def upward(seeds, parents):
    """Trace all upstream entries; keep shortest paths and stop cycles."""
    paths = {}
    queue = deque((eid, [eid]) for eid in sorted(seeds))
    while queue:
        eid, path = queue.popleft()
        if eid in paths and len(paths[eid]) <= len(path):
            continue
        paths[eid] = path
        for parent in sorted(parents.get(eid, ())):
            if parent not in path:
                queue.append((parent, path + [parent]))
    return paths


def initial(lemmas, db, ebl_index, oracc_heads, tolerant=False):
    """Match lemma names and dictionary variants; optionally ignore diacritics."""
    ebl = set()
    oracc = set()
    bases = defaultdict(set)
    compare = search_key if tolerant else normalized
    for lemma in lemmas:
        query = compare(lemma)
        matched_e = set()
        matched_o = set()
        for spelling, rows in ebl_index.items():
            if compare(spelling) == query:
                matched_e.update(eid for eid, _, _ in rows)
        for spelling, heads in oracc_heads.items():
            if compare(spelling) == query:
                matched_o.update(heads)
        for eid, record in db.items():
            if oracc_links(record, oracc_heads) & matched_o:
                matched_e.add(eid)
        for eid in matched_e:
            bases[('eBL', eid)].add(lemma)
        for head in matched_o:
            bases[('Oracc', head)].add(lemma)
        ebl.update(matched_e)
        oracc.update(matched_o)
    return ebl, oracc, bases


def type1(lemmas, db, ebl_index, oracc_heads, parents, direct_queries=()):
    fst_e, fst_o, bases = initial(lemmas, db, ebl_index, oracc_heads)
    literal_e, literal_o, _ = initial(direct_queries, db, ebl_index, oracc_heads, tolerant=True)
    direct_e = fst_e | literal_e
    direct_o = fst_o | literal_o
    paths = upward(direct_e, parents)
    literal_paths = upward(literal_e, parents)
    fst_paths = upward(fst_e, parents)
    linked_o = set(direct_o)
    # Backfill Oracc only when there is no direct Oracc lemma match.
    if not direct_o:
        for eid in paths:
            linked_o.update(oracc_links(db[eid], oracc_heads))
    candidates = [{'source': 'Oracc', 'id': head, 'name': head}
                  for head in sorted(linked_o)]
    for eid, path in sorted(paths.items(), key=lambda item: (len(item[1]), item[0])):
        candidates.append({'source': 'eBL', 'id': eid, 'name': eid,
                           'upward': len(path) > 1, 'path': path})
    for candidate in candidates:
        candidate['fst_lemmas'] = sorted(bases.get((candidate['source'], candidate['id']), ()))
        eid = candidate['id']
        if candidate['source'] == 'eBL':
            direct_match, fst_match = eid in literal_paths, eid in fst_paths
        else:
            direct_match, fst_match = eid in literal_o, eid in fst_o
            if not direct_match and not fst_match:
                # Oracc backfill inherits the route through its linked eBL entry.
                linked_entries = [linked for linked in paths
                                  if eid in oracc_links(db[linked], oracc_heads)]
                direct_match = any(linked in literal_paths for linked in linked_entries)
                fst_match = any(linked in fst_paths for linked in linked_entries)
        candidate['matched_by'] = ([name for name, found in
                                    (('direct', direct_match), ('FST', fst_match)) if found])
    return candidates, bases

