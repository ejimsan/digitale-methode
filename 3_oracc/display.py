"""Numbered choices, terminal colours and small display/export helpers."""
import json
import os
import sys
from pathlib import Path

COLORS = {1: '\033[30m', 2: '\033[34m', 3: '\033[32m'}
RESET = '\033[0m'

def select(candidates, automatic):
    print('\nTYPE 1 — select lemmas (source in parentheses)')
    for number, candidate in enumerate(candidates, 1):
        label = f" {number:>3}. {candidate['name']} ({candidate['source']})"
        if candidate.get('matched_by'):
            label += ' [' + ' + '.join(candidate['matched_by']) + ']'
        print(label + (' [upward]' if candidate.get('upward') else ''))
    if automatic:
        return candidates[:]
    while True:
        answer = input('Choose numbers, e.g. 1,3 (Enter = all): ').strip()
        if not answer:
            return candidates[:]
        try:
            numbers = list(dict.fromkeys(int(value.strip()) for value in answer.split(',')))
            if numbers and all(1 <= number <= len(candidates) for number in numbers):
                return [candidates[number - 1] for number in numbers]
        except ValueError:
            pass
        print('Please enter listed numbers.')


def colored(text, number):
    if sys.stdout.isatty() and not os.environ.get('NO_COLOR'):
        return COLORS[number] + text + RESET
    return text


def print_columns(title, left, right, number):
    print('\n' + title)
    print('Oracc and eBL are separate lists; rows do not indicate a correspondence.')
    print(f'{"Oracc":<44} | eBL')
    for index in range(max(len(left), len(right), 1)):
        a = left[index] if index < len(left) else ''
        b = right[index] if index < len(right) else ''
        print(colored(f'{a:<44} | {b}', number))


def save_json(filename, output):
    if filename:
        path = Path(filename).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding='utf8')
        print('JSON:', path)


def print_final(rows):
    print('\nFINAL — deduplicated lemmas (Type 1 > Type 2 > Type 3)')
    for row in rows:
        print(colored(f" Type {row['type']}  {row['lemma']} ({row['source']})", row['type']))


def choose_search_results(rows, automatic=False):
    """The SECOND selection chooses which final Type 1/2/3 entries enter Module 1."""
    print('\nFINAL — select entries for concordance search (Enter = all)')
    for number, row in enumerate(rows, 1):
        label = f" {number:>3}. Type {row['type']}  {row['lemma']} ({row['source']})"
        print(colored(label, row['type']))
    if automatic:
        numbers = list(range(1, len(rows) + 1))
    else:
        while True:
            answer = input('Search entry numbers, e.g. 1,3 or 2-5 (Enter = all): ').strip()
            if not answer:
                numbers = list(range(1, len(rows) + 1))
                break
            try:
                numbers = []
                for part in answer.split(','):
                    bounds = part.strip().split('-')
                    if len(bounds) == 1:
                        numbers.append(int(bounds[0]))
                    elif len(bounds) == 2:
                        start, end = map(int, bounds)
                        if not 1 <= start <= end <= len(rows):
                            raise ValueError
                        numbers.extend(range(start, end + 1))
                    else:
                        raise ValueError
                numbers = list(dict.fromkeys(numbers))
                if numbers and all(1 <= number <= len(rows) for number in numbers):
                    break
            except ValueError:
                pass
            print('Please enter listed numbers, optionally using ranges.')
    return [dict(rows[number - 1], number=number) for number in numbers]
