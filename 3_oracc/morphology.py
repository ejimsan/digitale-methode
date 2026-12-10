"""BabyFST analysis/generation, Type 2/3 expansion and type priority."""
import os
import re
import shutil
import subprocess
import unicodedata
from collections import defaultdict
from itertools import product
from pathlib import Path
from dictionary import derived_lists, flat, input_spelling, normalized, oracc_head, oracc_links

def locate(binary=None, model=None):
    """Explicit paths > environment settings > standard installation locations."""
    binary = binary or os.environ.get('BABYFST_FLOOKUP') or shutil.which('flookup')
    if not binary:
        binary = next((p for p in ('/opt/homebrew/bin/flookup', '/usr/local/bin/flookup')
                       if Path(p).is_file()), None)
    if binary:
        binary = shutil.which(str(binary)) or str(Path(binary).expanduser())
    model = model or os.environ.get('BABYFST_TRANSDUCER')
    folder = Path.home() / 'BabyFST_runtime' / 'BabyFST' / 'compiled'
    preferred = folder / 'babyfst-2020.foma'
    models = ([Path(model).expanduser()] if model else
              [preferred] + sorted(folder.glob('*.foma')) + sorted(folder.glob('*.bin')))
    model = next((p for p in models if p.is_file()), None)
    if not binary or not Path(binary).is_file() or not model:
        raise RuntimeError('BabyFST not found. Set --flookup and --transducer, or install '
                           'flookup and a model in ~/BabyFST_runtime/BabyFST/compiled/.')
    return binary, model


def lookup(requests, binary, model, inverse=False):
    """Keep input/output pairs intact; never guess an answer from broken output."""
    requests = list(dict.fromkeys(requests))
    if any('\n' in value or '\r' in value or '\t' in value for value in requests):
        raise ValueError('Enter one word, without tabs or line breaks.')
    result = defaultdict(list)
    for offset in range(0, len(requests), 500):
        batch = requests[offset:offset + 500]
        command = [str(binary)] + (['-i'] if inverse else []) + [str(model)]
        try:
            process = subprocess.run(command, input='\n'.join(batch) + '\n',
                                     text=True, encoding='utf-8', capture_output=True,
                                     timeout=120)
        except subprocess.TimeoutExpired as error:
            raise RuntimeError('BabyFST timed out after 120 seconds.') from error
        if process.returncode:
            raise RuntimeError('BabyFST failed: ' + process.stderr[-800:].strip())
        known = set(batch)
        for line in process.stdout.splitlines():
            if not line.strip():
                continue
            columns = line.split('\t')
            if len(columns) != 2 or columns[0].strip() not in known:
                raise RuntimeError('Unexpected flookup output. Expected input<TAB>output; '
                                   'check the executable and model.')
            source, answer = (column.strip() for column in columns)
            if not answer or answer in ('+?', '?', '???') or answer.endswith('+?'):
                continue
            if answer not in result[source]:
                result[source].append(answer)
    return dict(result)


def analyze(word, binary, model):
    """Submit the input itself, not dictionary forms; retain every FST analysis."""
    word = unicodedata.normalize('NFC', word).strip()
    # eBL keyboard input is converted before analysis; retain literal alternatives.
    lowercase = word.casefold()
    converted = input_spelling(word)
    # No hyphen removal, syllable joining, or dictionary-based spelling guesses.
    requests = list(dict.fromkeys([word, lowercase, converted]))
    results = lookup(requests, binary, model)
    analyses = sorted({a for values in results.values() for a in values})
    lemmas = defaultdict(list)
    for analysis in analyses:
        # BabyFST example: parāsu+V+G+ActPart+Sg+Nom.
        lemma = re.split(r'[+<\[]', analysis, maxsplit=1)[0].strip()
        if lemma:
            lemmas[lemma].append(analysis)
    return {'submitted': requests, 'analyses': analyses, 'lemmas': dict(lemmas)}


def fst_generate(analyses, binary, model):
    """The same interface in the reverse direction: tags -> surface forms."""
    return lookup(analyses, binary, model, inverse=True)


def morphology_rules():
    """The same 324 non-finite tag patterns as v11; FST accepts or rejects each."""
    stems = ('G', 'Gt', 'Gtn', 'D', 'Dt', 'Dtn', 'Š', 'Št', 'Štn', 'N', 'Nt', 'Ntn')
    categories = ('Inf', 'ActPart', 'Vadj')
    numbers = ('Sg', 'Pl', 'Du')
    cases = ('Nom', 'Gen', 'Acc')
    return [f'+V+{stem}+{category}+{number}+{case}'
            for stem, category, number, case in product(stems, categories, numbers, cases)]


def generate(names, binary, model):
    requests = sorted({name + suffix for name in names if name for suffix in morphology_rules()})
    generated = fst_generate(requests, binary, model) if requests else {}
    forms = {form for values in generated.values() for form in values}
    return forms, len(requests), len(generated)


def type2(selected_o, selected_e, bases, db, oracc_forms, resolve, binary, model):
    """Generate selected non-finite forms; keep the existing two search scopes."""
    matches_o = defaultdict(list)
    matches_e = defaultdict(list)
    diagnostics = []
    oracc_index = defaultdict(set)
    for head, forms in oracc_forms.items():
        oracc_index[normalized(oracc_head(head))].add(head)
        for form in forms:
            oracc_index[normalized(form)].add(head)

    for source, seeds in (('Oracc', selected_o), ('eBL', selected_e)):
        for seed in sorted(seeds):
            names = set(bases.get((source, seed), ()))
            if source == 'Oracc':
                names.add(oracc_head(seed))
            else:
                record = db[seed]
                names.add(flat(record.get('lemma')))
                names.update(flat(word.get('lemma')) for word in record.get('oraccWords') or []
                             if isinstance(word, dict))
            generated, attempted, accepted = generate(names, binary, model)
            if source == 'Oracc':
                for form in sorted(generated):
                    for match in sorted(oracc_index.get(normalized(form), ())):
                        matches_o[match].append({'seed': seed, 'generated': form})
            else:
                # Match in the original scope, then add siblings from THAT small list.
                for number, references in derived_lists(record):
                    members = sorted({child for word, homonym in references
                                      for child in resolve(word, homonym)})
                    evidence = []
                    for child in members:
                        target = db[child]
                        spellings = {normalized(flat(target.get('lemma')))}
                        spellings.update(normalized(flat(form.get('lemma')))
                                         for form in target.get('forms') or []
                                         if isinstance(form, dict))
                        for form in sorted(generated):
                            if normalized(form) in spellings:
                                evidence.append({'seed': seed, 'generated': form,
                                                 'matched_entry': child, 'derived_list': number})
                    if evidence:
                        for child in members:
                            matches_e[child].extend(evidence)
            diagnostics.append({'source': source, 'seed': seed, 'attempted_analyses': attempted,
                                'successful_analyses': accepted, 'generated': len(generated)})
    return matches_o, matches_e, diagnostics


def type3(seeds, db, parents, children, oracc_heads):
    """One hop from a fixed seed set; new Type 3 entries never become seeds."""
    matches_e = defaultdict(list)
    matches_o = defaultdict(list)
    for seed in sorted(seeds):
        for relation, graph in (('parent', parents), ('child', children)):
            for target in sorted(graph.get(seed, ())):
                matches_e[target].append({'seed': seed, 'relation': relation})
    for eid in matches_e:
        for head in sorted(oracc_links(db[eid], oracc_heads)):
            matches_o[head].append({'ebl': eid, 'basis': 'explicit eBL oraccWords + existing Oracc citation'})
    return matches_o, matches_e


def combine(selected_o, selected_e, type2_o, type2_e, type3_o, type3_e):
    """Later assignments win, implementing Type 1 > Type 2 > Type 3."""
    final = {}
    groups = ((3, 'Oracc', type3_o), (3, 'eBL', type3_e),
              (2, 'Oracc', type2_o), (2, 'eBL', type2_e),
              (1, 'Oracc', selected_o), (1, 'eBL', selected_e))
    for number, source, items in groups:
        for lemma in items:
            final[(source, lemma)] = {'source': source, 'lemma': lemma, 'type': number,
                                      'color': {1: 'black', 2: 'blue', 3: 'green'}[number]}
    return sorted(final.values(), key=lambda row: (row['type'], row['source'], row['lemma']))
