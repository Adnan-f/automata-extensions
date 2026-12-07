"""Résultats explicatifs et comparaisons unifiées DFA / NFA / Regex / Grammar, contre des oracles indépendants."""

import dataclasses
import itertools
import json
import random

import pytest

import automata_extensions
from automata_extensions import (EqualityResult, InclusionResult, MinimizationResult, PropertyResult, Verdict,
                                 check_equivalence, check_inclusion, parse_regex)
from automata_extensions.fa import ExtendedDFA, ExtendedNFA
from automata_extensions.grammar import Grammar
from automata_extensions.regex import Regex

# ------------------------------------------------------------------ générateurs d'objets de langage


def random_dfa(rng, size=None, partial=False):
    size = size or rng.randint(1, 4)
    states = [str(i) for i in range(size)]
    return ExtendedDFA(states=set(states), input_symbols={"a", "b"},
                       transitions={s: {a: rng.choice(states) for a in "ab" if not (partial and rng.random() < 0.25)}
                                    for s in states},
                       initial_state="0", final_states={s for s in states if rng.random() < 0.4}, allow_partial=partial)


def random_nfa(rng):
    states = [str(i) for i in range(rng.randint(1, 4))]
    transitions = {}
    for s in states:
        row = {}
        for a in ("a", "b", ""):
            targets = frozenset(t for t in states if rng.random() < 0.25)
            if targets:
                row[a] = targets
        transitions[s] = row
    return ExtendedNFA(states=set(states), input_symbols={"a", "b"}, transitions=transitions, initial_state="0",
                       final_states={s for s in states if rng.random() < 0.4})


def random_regex(rng, depth=3):
    if depth == 0 or rng.random() < 0.25:
        return rng.choice("ab")
    op = rng.choice(["cat", "cat", "alt", "star", "opt"])
    if op in ("star", "opt"):
        return "(" + random_regex(rng, depth - 1) + (")*" if op == "star" else ")?")
    left, right = random_regex(rng, depth - 1), random_regex(rng, depth - 1)
    return f"({left}{right})" if op == "cat" else f"({left}|{right})"


def random_grammar(rng):
    names = ["S", "A", "B"][:rng.randint(1, 3)]
    lines = []
    for name in names:
        options = {rng.choice(["a", "b", f"a{rng.choice(names)}", f"b{rng.choice(names)}", "ε"])
                   for _ in range(rng.randint(1, 3))}
        lines.append(f"{name} -> " + " | ".join(sorted(options)))
    grammar = Grammar.from_string("\n".join(lines))
    return grammar.reverse() if rng.random() < 0.4 else grammar


def random_object(rng):
    kind = rng.choice(["dfa", "nfa", "regex", "grammar"])
    return {"dfa": lambda: random_dfa(rng), "nfa": lambda: random_nfa(rng),
            "regex": lambda: parse_regex(random_regex(rng)), "grammar": lambda: random_grammar(rng)}[kind]()


def member(obj, word):
    """Oracle d'appartenance, **propre à chaque type** (indépendant des conversions testées)."""
    if isinstance(obj, Regex):
        node = obj
        for letter in word:
            node = node.derivative(letter)
        return node.nullable()
    if isinstance(obj, Grammar):
        return obj.generates(word)
    return all(c in obj.input_symbols for c in word) and obj.accepts_input(word)


def shortlex(max_len, alphabet="ab"):
    for length in range(max_len + 1):
        for letters in itertools.product(alphabet, repeat=length):
            yield "".join(letters)


WORDS = list(shortlex(8))

# --------------------------------------------------------------------------- égalité / inclusion


@pytest.mark.parametrize("seed", range(120))
def test_equivalence_across_every_pair_of_types(seed):
    rng = random.Random(seed)
    left, right = random_object(rng), random_object(rng)
    verdict = check_equivalence(left, right)
    assert isinstance(verdict, EqualityResult) and bool(verdict) == verdict.result == (verdict.witness is None)
    differing = [w for w in WORDS if member(left, w) != member(right, w)]
    if verdict.result:
        assert not differing                                       # aucun mot ne les sépare (jusqu'à 8)
        assert verdict.accepted_by is None
    else:
        w = verdict.witness
        assert member(left, w) != member(right, w)                  # le témoin sépare vraiment
        assert verdict.accepted_by == ("left" if member(left, w) else "right")
        if differing:
            assert w == differing[0]                                # plus court, puis plus petit alphabétiquement
        else:
            assert len(w) > 8
    assert check_equivalence(right, left).result == verdict.result and bool(verdict.proof)


@pytest.mark.parametrize("seed", range(120))
def test_inclusion_across_every_pair_of_types(seed):
    rng = random.Random(1000 + seed)
    left, right = random_object(rng), random_object(rng)
    verdict = check_inclusion(left, right)
    assert isinstance(verdict, InclusionResult) and bool(verdict) == verdict.result == (verdict.witness is None)
    outside = [w for w in WORDS if member(left, w) and not member(right, w)]
    if verdict.result:
        assert not outside
    else:
        w = verdict.witness
        assert member(left, w) and not member(right, w)
        assert (w == outside[0]) if outside else len(w) > 8
    both = check_inclusion(left, right).result and check_inclusion(right, left).result
    assert both == check_equivalence(left, right).result            # double inclusion = égalité


@pytest.mark.parametrize("seed", range(60))
def test_methods_on_regex_and_grammar_agree_with_the_functions(seed):
    rng = random.Random(2000 + seed)
    regex, other = parse_regex(random_regex(rng)), random_object(rng)
    grammar = random_grammar(rng)
    for owner in (regex, grammar):
        assert owner.is_equivalent(other) == check_equivalence(owner, other).result
        assert owner.is_included_in(other) == check_inclusion(owner, other).result
        assert owner.distinguishing_word(other) == check_equivalence(owner, other).witness
    dfa = random_dfa(rng)
    assert dfa.distinguishing_word(regex) == check_equivalence(dfa, regex).witness      # les automates acceptent aussi Regex
    assert dfa.distinguishing_word(grammar) == check_equivalence(dfa, grammar).witness


def test_documented_examples():
    grammar = Grammar.from_string("S -> aS | b")
    assert check_equivalence(grammar, parse_regex("a*b")).result
    verdict = check_equivalence(parse_regex("(a|b)*a"), parse_regex("(a|b)*"))
    assert (verdict.result, verdict.witness, verdict.accepted_by) == (False, "", "right")
    assert verdict.proof == "Le mot vide est accepté par le second langage mais pas par le premier."
    assert str(verdict) == ("Les deux langages sont-ils égaux ? -> non\n  témoin : ε\n  preuve : Le mot vide est accepté "
                            "par le second langage mais pas par le premier.")
    assert check_inclusion(parse_regex("a+"), parse_regex("aa+")).witness == "a"
    assert parse_regex("a*b").distinguishing_word(parse_regex("a*bb|a*b")) == "bb"
    assert grammar.to_regex() == "a*b" and parse_regex("(a|b)*").is_equivalent(parse_regex("(a*b*)*"))


def test_different_alphabets_and_empty_languages():
    only_a = parse_regex("a*")
    over_ab = ExtendedDFA.from_regex("a*", input_symbols={"a", "b"})
    assert check_equivalence(only_a, over_ab).result                 # b est rejeté des deux côtés
    assert check_equivalence(only_a, parse_regex("(a|b)*")).witness == "b"
    empty = ExtendedDFA(states={"q"}, input_symbols={"a"}, transitions={"q": {"a": "q"}}, initial_state="q",
                        final_states=set())
    assert check_inclusion(empty, parse_regex("a")).result and not check_inclusion(parse_regex("a"), empty).result
    assert check_equivalence(empty, empty).result


def test_errors_are_clear_and_operands_are_untouched(d):
    nonregular = Grammar.from_string("S -> aSb | ε")
    for call in (lambda: check_equivalence(nonregular, d), lambda: check_inclusion(d, nonregular),
                 lambda: nonregular.is_equivalent(d), lambda: nonregular.to_regex(),
                 lambda: d.distinguishing_word(nonregular)):
        with pytest.raises(ValueError, match="pas régulière"):
            call()
    for bad in ("a*b", 42, None):
        with pytest.raises(TypeError, match="DFA, NFA, Regex ou Grammar|non support"):
            check_equivalence(d, bad)
    before = d.input_parameters
    check_equivalence(d, parse_regex("a*")); check_inclusion(d, parse_regex("a*"))
    assert d.input_parameters == before


@pytest.mark.parametrize("seed", range(40))
def test_grammar_to_regex_denotes_the_same_language(seed):
    grammar = random_grammar(random.Random(3000 + seed))
    if grammar.to_nfa().is_empty():
        return
    assert check_equivalence(grammar, parse_regex(grammar.to_regex())).result


# ----------------------------------------------------------------------------- objets résultats


def test_result_objects_are_immutable_serialisable_and_printable():
    ok = check_equivalence(parse_regex("a*"), parse_regex("a*"))
    assert ok.result and ok.witness is None and ok.accepted_by is None
    assert str(ok).splitlines()[0] == "Les deux langages sont-ils égaux ? -> oui" and "témoin" not in str(ok)
    bad = check_inclusion(parse_regex("a+"), parse_regex("aa+"))
    data = bad.to_dict()
    assert json.loads(json.dumps(data)) == data and data["type"] == "InclusionResult" and data["witness"] == "a"
    with pytest.raises(dataclasses.FrozenInstanceError):
        bad.result = True
    assert issubclass(EqualityResult, Verdict) and issubclass(PropertyResult, Verdict)
    assert not Verdict("q", False, None, "p") and Verdict("q", True, "", "p").witness == ""
    assert "témoin : ε" in str(Verdict("q", False, "", "p"))
    assert {"Verdict", "PropertyResult", "EqualityResult", "InclusionResult", "MinimizationResult",
            "check_equivalence", "check_inclusion"} <= set(automata_extensions.__all__)


# ---------------------------------------------------------------------------- explain_minimization


def reachable(dfa):
    seen, stack = {dfa.initial_state}, [dfa.initial_state]
    while stack:
        s = stack.pop()
        for t in dfa.transitions.get(s, {}).values():
            if t not in seen:
                seen.add(t); stack.append(t)
    return seen


def final_after(dfa, state, word):
    for letter in word:
        state = dfa.transitions.get(state, {}).get(letter)
        if state is None:
            return False
    return state in dfa.final_states


@pytest.mark.parametrize("seed", range(60))
def test_explain_minimization_matches_independent_oracles(seed):
    rng = random.Random(4000 + seed)
    dfa = random_dfa(rng, rng.randint(2, 7), partial=bool(seed % 3 == 0))
    result = dfa.explain_minimization()
    assert isinstance(result, MinimizationResult) and result.result == dfa.is_minimal()
    assert result.unreachable == frozenset(set(dfa.states) - reachable(dfa))
    assert result.dfa.is_equivalent(dfa) and not bool(result.witness)
    same = lambda p, q: all(final_after(dfa, p, w) == final_after(dfa, q, w) for w in WORDS)
    for group in result.merged:
        assert len(group) >= 2
        members = [s for s in group if s in dfa.states]
        for p, q in itertools.combinations(members, 2):
            assert same(p, q), (p, q)                               # fusionnés : indistinguables
    merged_states = {s for g in result.merged for s in g}
    live = [s for s in reachable(dfa) if s not in merged_states]
    for p, q in itertools.combinations(live, 2):
        assert not same(p, q), (p, q)                                # états non fusionnés : bien distinguables
    assert result.proof.splitlines()[0].startswith(f"Automate de {len(dfa.states)} états")


def test_explain_minimization_text_on_a_redundant_automaton(d):
    assert d.explain_minimization().result and "minimal : oui" in d.explain_minimization().proof
    bloated = ExtendedDFA(states={"s", "x", "y", "ghost"}, input_symbols={"a"},
                          transitions={"s": {"a": "x"}, "x": {"a": "y"}, "y": {"a": "x"}, "ghost": {"a": "s"}},
                          initial_state="s", final_states={"x", "y"})
    result = bloated.explain_minimization()
    assert not result.result and result.unreachable == frozenset({"ghost"})
    assert result.merged == (frozenset({"x", "y"}),)
    text = result.proof
    assert "États inaccessibles (supprimés) : {ghost}." in text and "{x,y}" in text
    assert "Automate minimal : 2 états." in text and "distingués par le mot vide" in text
