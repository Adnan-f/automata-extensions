"""L* d'Angluin : le DFA appris est le DFA minimal, quelle que soit la politique de contre-exemples."""
import random

import pytest

from automata_extensions.fa import ExtendedDFA
from automata_extensions.fa.fa_mixins.counterexample import _as_dfa, _extend_alphabet
from automata_extensions.learning import LearningResult, learn_dfa, learn_from_automaton
from tests.helpers_ext import rand_fa


def random_counterexample_oracle(target, rng):
    """Enseignant « difficile » : renvoie un contre-exemple choisi au hasard (pas le plus court)."""
    target_dfa = _as_dfa(target).complete()

    def equivalence(hypothesis):
        symbols = sorted(set(hypothesis.input_symbols) | set(target_dfa.input_symbols))
        h, t = _extend_alphabet(_as_dfa(hypothesis), symbols), _extend_alphabet(target_dfa, symbols)
        start = (h.initial_state, t.initial_state)
        parent, order = {start: None}, [start]
        for node in order:                                         # BFS à ordre de symboles aléatoire
            letters = symbols[:]
            rng.shuffle(letters)
            for a in letters:
                nxt = (h.transitions[node[0]][a], t.transitions[node[1]][a])
                if nxt not in parent:
                    parent[nxt] = (node, a)
                    order.append(nxt)
        bad = [n for n in order if (n[0] in h.final_states) != (n[1] in t.final_states)]
        if not bad:
            return None
        node, word = rng.choice(bad), []
        while parent[node] is not None:
            node, a = parent[node]
            word.append(a)
        return "".join(reversed(word))

    return equivalence


@pytest.mark.parametrize("seed", range(50))
def test_learned_dfa_is_equivalent_and_minimal(seed):
    rng = random.Random(seed)
    target = rand_fa(rng, seed, size=rng.randint(1, 5), epsilon=True) if seed % 2 else rand_fa(rng, seed, size=rng.randint(1, 5))
    result = learn_from_automaton(target)
    assert isinstance(result, LearningResult)
    assert result.dfa.distinguishing_word(target) is None
    minimal = len(_as_dfa(target).residuals())
    assert len(result.dfa.states) == minimal
    assert 1 <= result.equivalence_queries <= minimal
    assert result.membership_queries >= 1 and result.table_size[0] >= minimal


@pytest.mark.parametrize("seed", range(40))
def test_learning_is_correct_with_non_shortest_counterexamples(seed):
    rng = random.Random(1000 + seed)
    target = rand_fa(rng, seed, size=rng.randint(2, 5))
    result = learn_dfa(_as_dfa(target).input_symbols, target.accepts_input, random_counterexample_oracle(target, rng))
    assert result.dfa.distinguishing_word(target) is None
    assert len(result.dfa.states) == len(_as_dfa(target).residuals())


def test_known_languages():
    # états minimaux sur {a,b} : a* a 2 états (boucle a + puits pour b), b*ab* en a 3 (avant a, après, puits)
    for regex, states in [("(a|b)*abb", 4), ("(ab)*", 3), ("a*", 2), ("(a|b)*", 1), ("b*ab*", 3)]:
        target = ExtendedDFA.from_regex(regex, input_symbols={"a", "b"})
        learned = learn_from_automaton(target)
        assert learned.dfa.is_equivalent(target) and len(learned.dfa.states) == states, regex
        assert len(target.residuals()) == states, regex                    # même nombre par un autre algorithme


def test_degenerate_targets_and_plain_functions():
    empty = ExtendedDFA(states={"q"}, input_symbols={"a", "b"}, transitions={"q": {"a": "q", "b": "q"}},
                        initial_state="q", final_states=set())
    assert len(learn_from_automaton(empty).dfa.states) == 1
    unary = ExtendedDFA.from_regex("(aa)*", input_symbols={"a"})
    assert len(learn_from_automaton(unary).dfa.states) == 2
    # langage donné par une fonction : nombre pair de a et se termine par b
    member = lambda w: w.count("a") % 2 == 0 and w.endswith("b")
    result = learn_dfa("ab", member, lambda h: next((w for w in _words(8) if h.accepts_input(w) != member(w)), None))
    # états minimaux : (parité paire, finit par b) final, (paire, autre), (impaire : les deux cas sont équivalents)
    assert len(result.dfa.states) == 3
    assert all(result.dfa.accepts_input(w) == member(w) for w in _words(9))


def _words(max_len):
    import itertools
    for n in range(max_len + 1):
        for t in itertools.product("ab", repeat=n):
            yield "".join(t)


def test_result_dfa_is_complete_with_canonical_names():
    result = learn_from_automaton(ExtendedDFA.from_regex("(a|b)*abb", input_symbols={"a", "b"}))
    assert result.dfa.is_complete() and result.dfa.initial_state == "q0"
    assert result.dfa.states == {f"q{i}" for i in range(4)}
