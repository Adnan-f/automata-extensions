"""Ambiguïté des NFA (chemins acceptants, témoin) et quotient par bisimulation."""
import random

import pytest

from automata_extensions import parse_regex
from automata_extensions.fa import ExtendedDFA, ExtendedNFA
from tests.helpers_ext import rand_nfa, shortlex


def paths(nfa, word):
    """Oracle : énumère explicitement tous les chemins acceptants (récursion sur les symboles)."""
    def walk(state, rest):
        if not rest:
            return 1 if state in nfa.final_states else 0
        return sum(walk(t, rest[1:]) for t in nfa.transitions.get(state, {}).get(rest[0], ()))
    return walk(nfa.initial_state, word)


@pytest.mark.parametrize("seed", range(60))
def test_path_counts_and_witness_match_brute_force(seed):
    rng = random.Random(seed)
    nfa = rand_nfa(rng, rng.randint(1, 3), epsilon=False, density=0.4)
    for word in shortlex("ab", 5):
        assert nfa.count_accepting_paths(word) == paths(nfa, word), word
    witness = nfa.ambiguity_witness()
    first = next((w for w in shortlex("ab", 8) if paths(nfa, w) >= 2), None)
    if first is not None:
        assert witness == first                                      # plus court puis plus petit alphabétiquement
    elif witness is not None:
        assert len(witness) > 8 and paths(nfa, witness) >= 2        # témoin long : on vérifie au moins qu'il est valide
    assert nfa.is_unambiguous() == (witness is None)


def test_known_examples():
    assert parse_regex("a|a").to_glushkov_nfa().ambiguity_witness() == "a"
    assert parse_regex("a*a*").to_glushkov_nfa().ambiguity_witness() == "a"
    assert parse_regex("(ab)*").to_glushkov_nfa().is_unambiguous()
    assert parse_regex("a*a*").to_glushkov_nfa().count_accepting_paths("aaa") == 4      # 4 façons de couper
    dfa_as_nfa = ExtendedNFA(states={"p", "q"}, input_symbols={"a"},
                             transitions={"p": {"a": frozenset({"q"})}, "q": {"a": frozenset({"q"})}},
                             initial_state="p", final_states={"q"})
    assert dfa_as_nfa.is_unambiguous() and dfa_as_nfa.count_accepting_paths("aaa") == 1


def test_epsilon_transitions_are_refused_with_a_helpful_message(n):
    thompson = ExtendedNFA.from_regex("a|b")
    for method in (thompson.ambiguity_witness, thompson.is_unambiguous):
        with pytest.raises(ValueError, match="glushkov"):
            method()
    with pytest.raises(ValueError):
        n.count_accepting_paths("a")
    # supprimer les ε ne préserve PAS l'ambiguïté : Thompson de a|b donne alors deux chemins pour « a »,
    # alors que l'automate de Glushkov de a|b est non ambigu
    assert thompson.remove_epsilon_transitions().ambiguity_witness() == "a"
    assert parse_regex("a|b").to_glushkov_nfa().is_unambiguous()


@pytest.mark.parametrize("seed", range(60))
def test_bisimulation_quotient_preserves_the_language_and_never_grows(seed):
    rng = random.Random(seed)
    nfa = rand_nfa(rng, rng.randint(1, 5), epsilon=bool(seed % 2))
    quotient = nfa.bisimulation_quotient()
    assert quotient.determinize().is_equivalent(nfa.determinize())
    assert len(quotient.states) <= len(nfa.accessible_states())
    assert len(quotient.bisimulation_quotient().states) == len(quotient.states)       # idempotent
    for word in shortlex("ab", 5):
        assert quotient.accepts_input(word) == nfa.accepts_input(word)


@pytest.mark.parametrize("seed", range(40))
def test_bisimulation_quotient_of_a_dfa_is_the_minimal_dfa(seed):
    rng = random.Random(seed)
    from tests.helpers_ext import rand_dfa
    dfa = rand_dfa(rng, rng.randint(1, 7), alphabet="abc")
    as_nfa = ExtendedNFA(states=dfa.states, input_symbols=dfa.input_symbols,
                         transitions={s: {a: frozenset({t}) for a, t in row.items()} for s, row in dfa.transitions.items()},
                         initial_state=dfa.initial_state, final_states=dfa.final_states)
    assert len(as_nfa.bisimulation_quotient().states) == len(dfa.residuals())


def test_thompson_automaton_shrinks_and_keeps_its_language():
    thompson = ExtendedNFA.from_regex("(a|b)*abb")
    quotient = thompson.bisimulation_quotient()
    assert len(quotient.states) < len(thompson.states)
    assert quotient.determinize().is_equivalent(ExtendedDFA.from_regex("(a|b)*abb", input_symbols={"a", "b"}))
