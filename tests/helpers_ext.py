"""Outils communs aux tests des extensions : automates aléatoires et énumération de mots."""
import itertools
import random

from automata_extensions.fa import ExtendedDFA, ExtendedNFA


def rand_dfa(rng, size, alphabet="ab"):
    st = [str(i) for i in range(size)]
    return ExtendedDFA(states=set(st), input_symbols=set(alphabet),
                       transitions={s: {a: rng.choice(st) for a in alphabet} for s in st},
                       initial_state="0", final_states={s for s in st if rng.random() < 0.4})


def rand_nfa(rng, size, alphabet="ab", epsilon=True, density=0.25):
    st = [str(i) for i in range(size)]
    trans = {}
    for s in st:
        row = {}
        for a in list(alphabet) + ([""] if epsilon else []):
            targets = {t for t in st if rng.random() < density}
            if targets:
                row[a] = frozenset(targets)
        trans[s] = row
    return ExtendedNFA(states=set(st), input_symbols=set(alphabet), transitions=trans,
                       initial_state="0", final_states={s for s in st if rng.random() < 0.4})


def rand_fa(rng, seed, size=None, **kw):
    size = size or rng.randint(1, 4)
    return (rand_nfa if seed % 2 else rand_dfa)(rng, size, **kw)


def shortlex(alphabet, max_len):
    for length in range(max_len + 1):
        for letters in itertools.product(sorted(alphabet), repeat=length):
            yield "".join(letters)


def language(fa, max_len, alphabet="ab"):
    return [w for w in shortlex(alphabet, max_len) if fa.accepts_input(w)]
