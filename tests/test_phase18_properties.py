"""check_empty / finite / universal / prefix_closed / suffix_closed / star_free : réponses, témoins et preuves."""

import dataclasses
import json
import random
import re

import pytest

import automata_extensions
from automata_extensions import (PropertyResult, check_empty, check_finite, check_prefix_closed, check_star_free,
                                 check_suffix_closed, check_universal, parse_regex)
from automata_extensions.fa import ExtendedDFA
from automata_extensions.fa.fa_mixins.counterexample import _as_dfa
from automata_extensions.grammar import Grammar
from tests.helpers_language import alphabet_of, member, random_dfa, random_grammar, random_object, shortlex

SEEDS = range(150)


def words_of(obj, max_len):
    return [w for w in shortlex(alphabet_of(obj), max_len)]


# ------------------------------------------------------------------------------------------- vide


@pytest.mark.parametrize("seed", SEEDS)
def test_empty_matches_brute_force(seed):
    obj = random_object(random.Random(seed))
    verdict = check_empty(obj)
    members = [w for w in words_of(obj, 8) if member(obj, w)]
    assert isinstance(verdict, PropertyResult) and bool(verdict) == verdict.result
    if members:
        assert not verdict.result and verdict.witness == members[0]          # plus court puis alphabétique
    elif verdict.result:
        assert verdict.witness is None
    else:
        assert member(obj, verdict.witness) and len(verdict.witness) > 8      # témoin long mais valide


# ------------------------------------------------------------------------------------------ fini


@pytest.mark.parametrize("seed", SEEDS)
def test_finite_matches_pumping_oracle_and_witness_is_exact(seed):
    obj = random_object(random.Random(500 + seed))
    dfa = _as_dfa(obj)
    p = len(dfa.residuals())                                                # nombre d'états du DFA minimal complet
    n_trim = len(dfa.trim().states)
    if p > 8 or n_trim > 8:
        pytest.skip("automate trop gros pour la force brute")
    verdict = check_finite(obj)
    alphabet = alphabet_of(obj)
    infinite = any(member(obj, w) for w in shortlex(alphabet, 2 * p - 1, min_len=p))   # lemme de pompage
    assert verdict.result == (not infinite)
    if infinite:
        expected = next(w for w in shortlex(alphabet, 2 * n_trim + 1, min_len=n_trim) if member(obj, w))
        assert verdict.witness == expected                                   # plus court mot d'au moins n lettres
        assert "x yᵏ z" in verdict.proof and len(verdict.witness) >= n_trim
    else:
        accepted = [w for w in shortlex(alphabet, p + 1) if member(obj, w)]
        numbers = re.search(r"contient (\d+) mots, de longueur au plus (\d+)", verdict.proof) \
            or re.search(r"\((0) mot\)", verdict.proof)
        assert verdict.witness is None
        if accepted:
            assert (int(numbers.group(1)), int(numbers.group(2))) == (len(accepted), max(map(len, accepted)))
        else:
            assert numbers.group(1) == "0"


# --------------------------------------------------------------------------------------- universel


@pytest.mark.parametrize("seed", SEEDS)
def test_universal_matches_brute_force(seed):
    obj = random_object(random.Random(1000 + seed))
    verdict = check_universal(obj)
    rejected = [w for w in words_of(obj, 8) if not member(obj, w)]
    if rejected:
        assert not verdict.result and verdict.witness == rejected[0]
    elif verdict.result:
        assert verdict.witness is None
    else:
        assert not member(obj, verdict.witness)
    assert verdict.result == _as_dfa(obj).is_universal()                      # recoupe la méthode booléenne existante


# ---------------------------------------------------------------------------------- clos par préfixe


def extension(obj, word, bound=8):
    return next((v for v in shortlex(alphabet_of(obj), bound) if member(obj, word + v)), None)


@pytest.mark.parametrize("seed", SEEDS)
def test_prefix_closed_matches_brute_force(seed):
    obj = random_object(random.Random(1500 + seed))
    verdict = check_prefix_closed(obj)
    members = [w for w in words_of(obj, 9) if member(obj, w)]
    violations = sorted({w[:i] for w in members for i in range(len(w)) if not member(obj, w[:i])},
                        key=lambda u: (len(u), u))
    if violations:
        assert not verdict.result                                            # une violation visible ⇒ pas clos
    if not verdict.result:
        w = verdict.witness
        assert not member(obj, w) and extension(obj, w) is not None          # hors du langage, mais préfixe d'un mot
        assert f"« {w + extension(obj, w)} »" in verdict.proof or len(w) + len(extension(obj, w)) > 7
        if violations and len(w) + len(extension(obj, w)) <= 9:
            assert w == violations[0]                                        # exactement le plus court
    else:
        assert verdict.witness is None
    if isinstance(obj, ExtendedDFA):
        assert verdict.result == obj.is_prefix_closed()                      # recoupe la méthode booléenne existante


# ---------------------------------------------------------------------------------- clos par suffixe


@pytest.mark.parametrize("seed", SEEDS)
def test_suffix_closed_matches_brute_force(seed):
    obj = random_object(random.Random(2000 + seed))
    verdict = check_suffix_closed(obj)
    members = [w for w in words_of(obj, 9) if member(obj, w)]
    violations = [w[i:] for w in members for i in range(1, len(w) + 1) if not member(obj, w[i:])]
    violations += [""] if (members and not member(obj, "")) else []
    if violations:
        assert not verdict.result
    if not verdict.result:
        v = verdict.witness
        assert not member(obj, v)
        prefix = next((x for x in shortlex(alphabet_of(obj), 8) if member(obj, x + v)), None)
        assert prefix is not None                                            # v est bien suffixe d'un mot du langage
        if violations and len(prefix) + len(v) <= 9:
            assert len(v) == min(map(len, violations))                       # de longueur minimale
    else:
        assert verdict.witness is None
    reverse = _as_dfa(obj).reverse()                                         # lien avec le miroir
    assert verdict.result == check_prefix_closed(reverse).result


# ------------------------------------------------------------------------------------- sans étoile


def power_orbit_stationary(dfa, word):
    """Oracle : la transformation f_w vérifie-t-elle f^n = f^(n+1) (apériodique) ? (formulation par les puissances)."""
    order = sorted(dfa.states, key=lambda s: int(s[1:]))
    f = {s: s for s in order}
    for letter in word:
        f = {s: dfa.transitions[f[s]][letter] for s in order}
    n = len(order)
    g = dict(f)
    for _ in range(n - 1):
        g = {s: f[g[s]] for s in order}                                       # g = f^n
    return all(f[g[s]] == g[s] for s in order)                                # f^(n+1) = f^n


KNOWN = [("a*", True), ("(aa)*", False), ("(ab)*", True), ("a*b*", True), ("(a|b)*abb", True),
         ("(a|b)*a(a|b)", True), ("(aa|b)*", False), ("b*(ab*ab*)*", False), ("(a|b)*", True), ("()", True),
         ("a|b", True), ("(aaa)*", False)]


@pytest.mark.parametrize("text,expected", KNOWN)
def test_star_free_known_languages(text, expected):
    verdict = check_star_free(parse_regex(text))
    assert verdict.result is expected and (verdict.witness is None) == expected


@pytest.mark.parametrize("seed", SEEDS)
def test_star_free_matches_the_existing_method_and_an_independent_witness_check(seed):
    obj = random_object(random.Random(3000 + seed))
    dfa = _as_dfa(obj)
    minimal = dfa.residual_automaton()
    if len(minimal.states) > 8:
        pytest.skip("automate trop gros pour la force brute")
    verdict = check_star_free(obj)
    assert verdict.result == dfa.is_star_free()                              # recoupe la méthode existante (monoïde)
    alphabet = sorted(minimal.input_symbols)
    first = next((w for w in shortlex(alphabet, 7) if not power_orbit_stationary(minimal, w)), None)
    if verdict.result:
        assert first is None and verdict.witness is None
    else:
        assert not power_orbit_stationary(minimal, verdict.witness)          # le témoin est bien non apériodique
        if first is not None:
            assert verdict.witness == first                                  # et c'est le plus court, puis le plus petit
        else:
            assert len(verdict.witness) > 7


# ------------------------------------------------------------------ cas limites, types, objets résultats


def test_empty_and_universal_languages_on_every_check():
    empty = ExtendedDFA(states={"q"}, input_symbols={"a", "b"}, transitions={"q": {"a": "q", "b": "q"}},
                        initial_state="q", final_states=set())
    assert check_empty(empty).result and check_finite(empty).result and "0 mot" in check_finite(empty).proof
    assert not check_universal(empty).result and check_universal(empty).witness == ""
    assert check_prefix_closed(empty).result and check_suffix_closed(empty).result and check_star_free(empty).result
    full = parse_regex("(a|b)*")
    assert check_universal(full).result and check_prefix_closed(full).result and check_suffix_closed(full).result
    assert not check_finite(full).result and check_finite(full).witness == "a"
    assert not check_empty(full).result and check_empty(full).witness == ""


def test_documented_examples_and_texts():
    assert check_empty(parse_regex("ab")).witness == "ab"
    assert check_finite(parse_regex("a*")).witness == "a"
    assert check_universal(parse_regex("(a|b)*a")).witness == ""
    assert check_prefix_closed(parse_regex("()|ab")).witness == "a" and check_suffix_closed(parse_regex("()|ab")).witness == "b"
    assert check_star_free(parse_regex("(aa)*")).witness == "a" and check_star_free(parse_regex("(ab)*")).result
    assert str(check_prefix_closed(parse_regex("()|ab"))).splitlines()[0] == "Le langage est-il clos par préfixe ? -> non"
    assert check_prefix_closed(parse_regex("()|ab")).proof == (
        "Le mot « a » n'est pas dans le langage, mais c'est un préfixe de « ab » qui, lui, y est.")
    assert check_suffix_closed(parse_regex("()|ab")).proof == (
        "Le mot « b » n'est pas dans le langage, mais c'est un suffixe de « ab » qui, lui, y est.")


def test_proof_texts_when_the_witness_is_the_empty_word():
    assert check_universal(parse_regex("(a|b)*a")).proof == "Le mot vide n'est pas accepté."
    assert check_empty(parse_regex("()")).proof == "Le mot vide est accepté : il mène de l'état initial à un état final."
    assert str(check_empty(parse_regex("()"))) == (
        "Le langage est-il vide ? -> non\n  témoin : ε\n  preuve : Le mot vide est accepté : il mène de l'état "
        "initial à un état final.")
    only_b = parse_regex("b")                      # ε est un préfixe de « b » qui n'est pas dans le langage
    assert check_prefix_closed(only_b).witness == "" and check_prefix_closed(only_b).proof == (
        "Le mot vide n'est pas dans le langage, mais c'est un préfixe de « b » qui, lui, y est.")
    assert check_suffix_closed(only_b).proof == (
        "Le mot vide n'est pas dans le langage, mais c'est un suffixe de « b » qui, lui, y est.")


def test_every_check_accepts_every_type_and_rejects_bad_input(d):
    nonregular = Grammar.from_string("S -> aSb | ε")
    right_linear = Grammar.from_string("S -> aS | b")
    for check in (check_empty, check_finite, check_universal, check_prefix_closed, check_suffix_closed, check_star_free):
        assert isinstance(check(right_linear), PropertyResult) and isinstance(check(d), PropertyResult)
        with pytest.raises(ValueError, match="pas régulière"):
            check(nonregular)
        with pytest.raises(TypeError):
            check("a*b")
    before = d.input_parameters
    for check in (check_finite, check_prefix_closed, check_suffix_closed, check_star_free):
        check(d)
    assert d.input_parameters == before


def test_result_objects_and_exports():
    result = check_finite(parse_regex("a*"))
    data = result.to_dict()
    assert json.loads(json.dumps(data)) == data and data["type"] == "PropertyResult" and data["witness"] == "a"
    with pytest.raises(dataclasses.FrozenInstanceError):
        result.result = True
    assert {"check_empty", "check_finite", "check_universal", "check_prefix_closed", "check_suffix_closed",
            "check_star_free"} <= set(automata_extensions.__all__)
