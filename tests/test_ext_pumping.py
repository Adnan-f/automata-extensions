"""Lemme de pompage constructif : les propriétés annoncées sont vérifiées sur tous les mots acceptés."""
import random

import pytest

from automata_extensions.fa import ExtendedDFA
from tests.helpers_ext import language, rand_fa


def test_pumping_length_is_the_minimal_complete_dfa_size(d):
    assert d.pumping_length() == 3
    assert ExtendedDFA.from_regex("(a|b)*abb").pumping_length() == 4
    assert ExtendedDFA.from_regex("ab", input_symbols={"a", "b"}).pumping_length() == 4     # q0, q1, q2, puits


def test_pumping_decomposition_example(d):
    x, y, z = d.pumping_decomposition("baaba")
    assert (x + y + z, y) == ("baaba", "b") and x == ""            # boucle b sur l'état initial
    assert d.verify_pumping(x, y, z) and d.accepts_input("aaa") and d.verify_pumping("", "b", "aaa")


@pytest.mark.parametrize("seed", range(60))
def test_every_accepted_word_pumps_as_promised(seed):
    rng = random.Random(seed)
    fa = rand_fa(rng, seed)
    p = fa.pumping_length()
    for word in language(fa, 8):
        try:
            x, y, z = fa.pumping_decomposition(word)
        except ValueError:
            assert len(word) < p                                   # seuls les mots courts peuvent échouer
            continue
        assert x + y + z == word and y != "" and len(x + y) <= p
        assert fa.verify_pumping(x, y, z, up_to=4)


@pytest.mark.parametrize("seed", range(40))
def test_long_words_always_decompose(seed):
    fa = rand_fa(random.Random(seed), seed)
    p = fa.pumping_length()
    for word in language(fa, 8):
        if len(word) >= p:
            x, y, z = fa.pumping_decomposition(word)               # ne doit jamais lever
            assert len(x + y) <= p


def test_errors_and_verification(d):
    with pytest.raises(ValueError):
        d.pumping_decomposition("a")                               # non accepté
    with pytest.raises(ValueError):
        d.pumping_decomposition("z")
    assert not d.verify_pumping("", "", "aaa")                     # y vide
    assert not d.verify_pumping("", "a", "aa")                     # a^k aa : k=0 -> "aa" rejeté
    assert d.verify_pumping("", "aaa", "")
    plus = ExtendedDFA.from_regex("a+", input_symbols={"a"})      # alphabet unaire : 2 états, pas de puits
    assert plus.pumping_length() == 2
    with pytest.raises(ValueError):
        plus.pumping_decomposition("")                             # le mot vide n'est pas dans a+
    assert plus.pumping_decomposition("aa") == ("a", "a", "")      # un mot plus court que p peut quand même boucler


def test_pumping_length_ignores_redundant_states_and_counts_the_sink():
    # le DFA des « a multiple de 3 » écrit avec 6 états (chaque état dupliqué) : p reste 3
    bloated = ExtendedDFA(
        states={"0", "1", "2", "0b", "1b", "2b"}, input_symbols={"a", "b"},
        transitions={"0": {"a": "1", "b": "0b"}, "0b": {"a": "1b", "b": "0"},
                     "1": {"a": "2", "b": "1b"}, "1b": {"a": "2b", "b": "1"},
                     "2": {"a": "0", "b": "2b"}, "2b": {"a": "0b", "b": "2"}},
        initial_state="0", final_states={"0", "0b"})
    assert len(bloated.states) == 6 and bloated.pumping_length() == 3
    # DFA partiel : la transition manquante mène à un puits implicite, compté dans p
    partial = ExtendedDFA(states={"s", "t"}, input_symbols={"a", "b"}, transitions={"s": {"a": "t"}, "t": {}},
                          initial_state="s", final_states={"t"}, allow_partial=True)
    assert partial.pumping_length() == 3


@pytest.mark.parametrize("seed", range(40))
def test_pumping_length_equals_the_number_of_nerode_classes(seed):
    from automata_extensions.fa.fa_mixins.counterexample import _as_dfa
    fa = rand_fa(random.Random(seed), seed)
    dfa = _as_dfa(fa)
    assert fa.pumping_length() == len(dfa.residuals())            # autre algorithme (classes d'équivalence)
