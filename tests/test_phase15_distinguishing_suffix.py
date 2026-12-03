"""distinguishing_suffix(p, q) : plus court suffixe séparant deux états, contre un oracle explicite."""

import itertools
import random

import pytest

from automata_extensions.fa import ExtendedDFA, ExtendedNFA


def random_dfa(rng, size, partial=False, alphabet="ab"):
    states = [str(i) for i in range(size)]
    transitions = {}
    for s in states:
        row = {a: rng.choice(states) for a in alphabet if not (partial and rng.random() < 0.25)}
        transitions[s] = row
    return ExtendedDFA(states=set(states), input_symbols=set(alphabet), transitions=transitions,
                       initial_state="0", final_states={s for s in states if rng.random() < 0.4},
                       allow_partial=partial)


def final_after(dfa, state, word):
    """Oracle : suit les transitions à la main ; une transition manquante mène à un puits non final."""
    for letter in word:
        state = dfa.transitions.get(state, {}).get(letter)
        if state is None:
            return False
    return state in dfa.final_states


def shortlex(alphabet, max_len):
    for length in range(max_len + 1):
        for letters in itertools.product(sorted(alphabet), repeat=length):
            yield "".join(letters)


def brute_force(dfa, p, q, max_len=8):
    return next((w for w in shortlex(dfa.input_symbols, max_len)
                 if final_after(dfa, p, w) != final_after(dfa, q, w)), None)


@pytest.mark.parametrize("seed", range(60))
def test_matches_brute_force_on_every_pair(seed):
    rng = random.Random(seed)
    dfa = random_dfa(rng, rng.randint(1, 6), partial=bool(seed % 3 == 0))
    for p in dfa.states:
        for q in dfa.states:
            assert dfa.distinguishing_suffix(p, q) == brute_force(dfa, p, q), (p, q)


@pytest.mark.parametrize("seed", range(40))
def test_length_equals_the_pair_table_round(seed):
    rng = random.Random(100 + seed)
    dfa = random_dfa(rng, rng.randint(2, 8))
    table = dfa.pair_table()
    for pair, mark in table.items():
        p, q = tuple(pair)
        suffix = dfa.distinguishing_suffix(p, q)
        assert (suffix is None) == (mark is None)
        if mark is not None:
            assert len(suffix) == mark


def test_larger_automaton_agrees_with_the_pair_table():
    dfa = random_dfa(random.Random(5), 30)
    for pair, mark in dfa.pair_table().items():
        p, q = tuple(pair)
        assert (dfa.distinguishing_suffix(p, q) is None) == (mark is None)


def test_pdf_fixture(d):
    assert d.distinguishing_suffix("0", "1") == ""            # un seul des deux états est final
    assert d.distinguishing_suffix("1", "2") == "a"
    assert d.distinguishing_suffix("0", "0") is None
    assert d.distinguishing_suffix("2", "1") == "a"           # symétrique


def test_equivalent_states_and_lexicographic_tie_break():
    twins = ExtendedDFA(states={"s", "x", "y"}, input_symbols={"a", "b"},
                        transitions={"s": {"a": "x", "b": "y"}, "x": {"a": "x", "b": "x"}, "y": {"a": "y", "b": "y"}},
                        initial_state="s", final_states={"x", "y"})
    assert twins.distinguishing_suffix("x", "y") is None
    assert twins.distinguishing_suffix("s", "x") == ""
    # deux suffixes de même longueur distinguent : « a » et « b » ; on veut le plus petit
    split = ExtendedDFA(states={"p", "q", "f", "g"}, input_symbols={"a", "b"},
                        transitions={"p": {"a": "f", "b": "f"}, "q": {"a": "g", "b": "g"},
                                     "f": {"a": "f", "b": "f"}, "g": {"a": "g", "b": "g"}},
                        initial_state="p", final_states={"f"})
    assert split.distinguishing_suffix("p", "q") == "a"


def test_errors_immutability_and_scope(d):
    before = d.input_parameters
    for bad in (("0", "zzz"), ("zzz", "0"), ("__trap__", "0")):
        with pytest.raises(ValueError):
            d.distinguishing_suffix(*bad)
    d.distinguishing_suffix("0", "1")
    assert d.input_parameters == before
    assert not hasattr(ExtendedNFA, "distinguishing_suffix")  # méthode propre aux DFA


def test_partial_dfa_uses_an_implicit_sink():
    partial = ExtendedDFA(states={"s", "t", "u"}, input_symbols={"a"},
                          transitions={"s": {"a": "u"}, "t": {}, "u": {"a": "u"}},
                          initial_state="s", final_states={"u"}, allow_partial=True)
    assert partial.distinguishing_suffix("s", "t") == "a"      # s -a-> u (final), t -a-> puits implicite
    assert partial.distinguishing_suffix("t", "s") == "a"
    assert partial.distinguishing_suffix("s", "u") == ""       # u est final, pas s
    assert partial.distinguishing_suffix("t", "t") is None
