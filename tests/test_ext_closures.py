"""Clôtures (préfixes, suffixes, facteurs, sous-mots, sur-mots, décalages) contre leurs définitions."""
import random

import pytest

from automata_extensions.fa import ExtendedDFA, ExtendedGNFA, ExtendedNFA
from tests.helpers_ext import rand_fa, shortlex

WORDS = list(shortlex("ab", 4))


def _moves(fa, state):
    for symbol, target in fa.transitions.get(state, {}).items():
        for t in (target if fa._nondeterministic else {target}):
            yield symbol, t


def _reach(fa, start_nodes, step):
    seen, stack = set(start_nodes), list(start_nodes)
    while stack:
        node = stack.pop()
        for nxt in step(node):
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    return seen


def in_subsequence_closure(fa, s):
    """Oracle : s est sous-mot d'un mot de L (on peut lire des lettres « en trop »)."""
    def step(node):
        q, i = node
        for a, t in _moves(fa, q):
            yield (t, i)                                   # lettre de w absente de s (ou ε)
            if a and i < len(s) and a == s[i]:
                yield (t, i + 1)
    return any(q in fa.final_states and i == len(s) for q, i in _reach(fa, [(fa.initial_state, 0)], step))


def in_supersequence_closure(fa, s):
    """Oracle : s contient comme sous-mot un mot de L (on peut sauter des lettres de s)."""
    def step(node):
        q, i = node
        if i < len(s):
            yield (q, i + 1)                               # lettre de s ignorée
        for a, t in _moves(fa, q):
            if a == "":
                yield (t, i)
            elif i < len(s) and a == s[i]:
                yield (t, i + 1)
    return any(q in fa.final_states and i == len(s) for q, i in _reach(fa, [(fa.initial_state, 0)], step))


def _small(n):
    """Longueurs ≤ n-1 suffisent pour atteindre un état ou rejoindre un final."""
    return list(shortlex("ab", max(n - 1, 0)))


@pytest.mark.parametrize("seed", range(60))
def test_prefixes_suffixes_factors_match_definitions(seed):
    rng = random.Random(seed)
    fa = rand_fa(rng, seed)
    n = len(fa.states)
    pref, suff, fact = fa.prefixes(), fa.suffixes(), fa.factors()
    ext = _small(n)
    for s in WORDS:
        assert pref.accepts_input(s) == any(fa.accepts_input(s + v) for v in ext), ("prefixes", s)
        assert suff.accepts_input(s) == any(fa.accepts_input(u + s) for u in ext), ("suffixes", s)
        assert fact.accepts_input(s) == any(fa.accepts_input(u + s + w) for u in ext for w in ext), ("factors", s)


@pytest.mark.parametrize("seed", range(60))
def test_subsequences_and_supersequences_match_independent_oracles(seed):
    rng = random.Random(seed)
    fa = rand_fa(rng, seed)
    down, up = fa.subsequences(), fa.supersequences()
    for s in WORDS:
        assert down.accepts_input(s) == in_subsequence_closure(fa, s), ("subsequences", s)
        assert up.accepts_input(s) == in_supersequence_closure(fa, s), ("supersequences", s)


@pytest.mark.parametrize("seed", range(60))
def test_cyclic_shift_matches_definition(seed):
    rng = random.Random(seed)
    fa = rand_fa(rng, seed)
    cyc = fa.cyclic_shift()
    for s in WORDS:
        expected = any(fa.accepts_input(s[i:] + s[:i]) for i in range(len(s) + 1))
        assert cyc.accepts_input(s) == expected, s


def test_pdf_style_examples(d):
    assert type(d.prefixes()) is ExtendedNFA
    ab = ExtendedDFA.from_regex("ab", input_symbols={"a", "b"})
    assert [w for w in shortlex("ab", 3) if ab.prefixes().accepts_input(w)] == ["", "a", "ab"]
    assert [w for w in shortlex("ab", 3) if ab.suffixes().accepts_input(w)] == ["", "b", "ab"]
    assert [w for w in shortlex("ab", 3) if ab.factors().accepts_input(w)] == ["", "a", "b", "ab"]
    assert [w for w in shortlex("ab", 3) if ab.cyclic_shift().accepts_input(w)] == ["ab", "ba"]
    assert [w for w in shortlex("ab", 3) if ab.subsequences().accepts_input(w)] == ["", "a", "b", "ab"]
    assert ab.supersequences().accepts_input("bab") and not ab.supersequences().accepts_input("ba")


def test_closure_inclusions_and_idempotence(d):
    base = d.determinize() if d._nondeterministic else d
    for name in ("prefixes", "suffixes", "factors", "subsequences", "supersequences"):
        image = getattr(d, name)().determinize()
        assert base.is_included_in(image), name                              # L est inclus dans son image
        again = getattr(image, name)().determinize()
        assert again.is_equivalent(image), name                              # l'opération est idempotente
    assert d.prefixes().determinize().is_included_in(d.factors().determinize())


def test_empty_language_and_gnfa_and_immutability(d):
    empty = ExtendedDFA(states={"q"}, input_symbols={"a"}, transitions={"q": {"a": "q"}},
                        initial_state="q", final_states=set())
    for name in ("prefixes", "suffixes", "factors", "subsequences", "supersequences", "cyclic_shift"):
        assert getattr(empty, name)().determinize().is_empty(), name
        with pytest.raises(TypeError):
            getattr(ExtendedGNFA.from_dfa(d), name)()
    before = d.input_parameters
    d.cyclic_shift()
    assert d.input_parameters == before


def test_cyclic_shift_size_is_quadratic(d):
    assert len(d.cyclic_shift().states) == 2 * len(d.useful_states()) ** 2 + 1
