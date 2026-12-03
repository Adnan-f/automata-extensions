"""Expressions déterministes (1-non ambiguës), hauteur d'étoile, largeur alphabétique."""
import random

import pytest

from automata_extensions import parse_regex
from automata_extensions.regex import Star, Symbol


@pytest.mark.parametrize("text,expected", [
    ("a", True), ("a|a", False), ("(a|b)*a", False), ("b*a(b*a)*", True), ("(ab)*", True),
    ("a*a", False), ("a*b*", True), ("(a|b)*", True), ("ab|ac", False), ("a(b|c)", True),
    ("(a|b)*abb", False), ("(a*b)*", True), ("a?a", False), ("a+a", False), ("(ab|a)b", False),
])
def test_known_determinism_table(text, expected):
    assert parse_regex(text).is_deterministic() is expected


def _random_regex(rng, depth):
    if depth == 0 or rng.random() < 0.25:
        return rng.choice("abc")
    op = rng.choice(["cat", "cat", "alt", "star", "opt"])
    if op == "star":
        return "(" + _random_regex(rng, depth - 1) + ")*"
    if op == "opt":
        return "(" + _random_regex(rng, depth - 1) + ")?"
    left, right = _random_regex(rng, depth - 1), _random_regex(rng, depth - 1)
    return f"({left}{right})" if op == "cat" else f"({left}|{right})"


@pytest.mark.parametrize("seed", range(120))
def test_determinism_agrees_with_the_glushkov_automaton(seed):
    tree = parse_regex(_random_regex(random.Random(seed), 4))
    glushkov = tree.to_glushkov_nfa()
    assert tree.is_deterministic() == glushkov.is_deterministic()
    if tree.is_deterministic():
        assert glushkov.is_unambiguous()                             # déterministe => non ambigu
    assert tree.alphabetic_width() == len(tree.positions()) == len(glushkov.states) - 1


def test_determinism_is_syntactic_not_semantic():
    assert not parse_regex("(a|b)*a").is_deterministic()
    assert parse_regex("b*a(b*a)*").is_deterministic()
    from automata_extensions import ExtendedDFA
    left = ExtendedDFA.from_regex("(a|b)*a", input_symbols={"a", "b"})
    right = ExtendedDFA.from_regex("b*a(b*a)*", input_symbols={"a", "b"})
    assert left.is_equivalent(right)                                 # même langage, déterminisme différent
    assert not parse_regex("a|a").is_deterministic() and parse_regex("a|a").simplify().is_deterministic()


@pytest.mark.parametrize("text,height", [("a", 0), ("a*", 1), ("a*b*", 1), ("(a*b)*", 2), ("((a*)*)*", 3),
                                          ("(a|b*)c", 1), ("(a(b*c)*|d)*", 3), ("()", 0)])
def test_star_height(text, height):
    assert parse_regex(text).star_height() == height


def test_star_height_is_iterative():
    tree = Symbol("a")
    for _ in range(3000):
        tree = Star(tree)
    assert tree.star_height() == 3000                                # aucune récursion
