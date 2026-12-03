"""Moore et Hopcroft contre la table de paires (et contre residual_automaton)."""
import random

import pytest

from automata_extensions.fa import ExtendedDFA
from tests.helpers_ext import rand_dfa


def _accessible(dfa):
    complete = dfa.complete()
    return complete.induced_subautomaton(complete.accessible_states())


@pytest.mark.parametrize("seed", range(60))
def test_moore_rounds_follow_the_pair_table(seed):
    rng = random.Random(seed)
    dfa = rand_dfa(rng, rng.randint(1, 8), alphabet="abc")
    partitions = dfa.moore_partitions()
    acc = _accessible(dfa)
    table = acc.pair_table()
    for k, partition in enumerate(partitions):
        block_of = {s: b for b in partition for s in b}
        assert set(block_of) == set(acc.states)
        for pair, mark in table.items():
            p, q = tuple(pair)
            same = block_of[p] == block_of[q]
            assert same == (mark is None or mark > k), (k, pair, mark)    # P_k : mots de longueur <= k
    counts = [len(p) for p in partitions]
    assert counts == sorted(set(counts))                                    # raffinement strict
    assert set(partitions[-1]) == set(acc.equivalence_classes())


@pytest.mark.parametrize("seed", range(60))
def test_hopcroft_equals_residual_automaton(seed):
    rng = random.Random(seed)
    dfa = rand_dfa(rng, rng.randint(1, 10), alphabet="abc")
    hop, res = dfa.hopcroft_minimize(), dfa.residual_automaton()
    assert hop.transitions == res.transitions and hop.final_states == res.final_states
    assert hop.is_isomorphic_to(res) and hop.is_equivalent(dfa) and hop.is_minimal()


def test_hopcroft_on_a_large_automaton_matches_the_table_filling_classes():
    rng = random.Random(7)
    big = rand_dfa(rng, 60, alphabet="ab")
    hop = big.hopcroft_minimize()
    assert len(hop.states) == len(big.residuals()) and hop.is_equivalent(big)


def test_degenerate_cases_and_unreachable_states():
    one = ExtendedDFA(states={"q"}, input_symbols={"a"}, transitions={"q": {"a": "q"}},
                      initial_state="q", final_states={"q"})
    assert len(one.hopcroft_minimize().states) == 1 and len(one.moore_partitions()) == 1
    nothing = ExtendedDFA(states={"p", "q"}, input_symbols={"a"}, transitions={"p": {"a": "q"}, "q": {"a": "p"}},
                          initial_state="p", final_states=set())
    assert len(nothing.hopcroft_minimize().states) == 1
    ghost = ExtendedDFA(states={"s", "x", "ghost"}, input_symbols={"a"},
                        transitions={"s": {"a": "x"}, "x": {"a": "x"}, "ghost": {"a": "s"}},
                        initial_state="s", final_states={"x"})
    assert ghost.hopcroft_minimize().is_equivalent(ghost) and len(ghost.hopcroft_minimize().states) == 2


def test_pdf_fixture(d):
    assert [len(p) for p in d.moore_partitions()] == [2, 3]
    assert d.hopcroft_minimize().transitions == d.residual_automaton().transitions
