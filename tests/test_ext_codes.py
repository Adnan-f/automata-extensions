"""Théorie des codes : langages sans préfixe/suffixe, Sardinas-Patterson, Kraft."""
import itertools
import random
from fractions import Fraction

import pytest

from automata_extensions.codes import is_prefix_code, is_uniquely_decodable, kraft_sum
from automata_extensions.fa import ExtendedDFA
from tests.helpers_ext import language, rand_fa


@pytest.mark.parametrize("seed", range(80))
def test_prefix_and_suffix_free_match_brute_force(seed):
    fa = rand_fa(random.Random(seed), seed)
    words = set(language(fa, 8))                                   # exact : violation minimale de longueur <= 2n-1
    prefix_free = not any(u != v and v.startswith(u) for u in words for v in words)
    suffix_free = not any(u != v and v.endswith(u) for u in words for v in words)
    assert fa.is_prefix_free() == prefix_free
    assert fa.is_suffix_free() == suffix_free
    assert fa.is_bifix_free() == (prefix_free and suffix_free)


def test_known_languages():
    ab = {"a", "b"}
    assert ExtendedDFA.from_regex("a|ba|bba", input_symbols=ab).is_prefix_free()
    assert not ExtendedDFA.from_regex("a|ab", input_symbols=ab).is_prefix_free()
    assert ExtendedDFA.from_regex("b|ab", input_symbols=ab).is_suffix_free() is False       # b est suffixe de ab
    assert ExtendedDFA.from_regex("a(a|b)*", input_symbols=ab).is_prefix_free() is False
    assert ExtendedDFA.from_regex("()", input_symbols=ab).is_prefix_free()                  # {ε}
    assert not ExtendedDFA.from_regex("()|a", input_symbols=ab).is_prefix_free()            # ε préfixe de a
    empty = ExtendedDFA(states={"q"}, input_symbols={"a"}, transitions={"q": {"a": "q"}},
                        initial_state="q", final_states=set())
    assert empty.is_prefix_free() and empty.is_suffix_free() and empty.is_bifix_free()


def _random_words(rng):
    return {"".join(rng.choice("ab") for _ in range(rng.randint(1, 3))) for _ in range(rng.randint(1, 4))}


def _ambiguous_by_brute_force(words, max_codewords=8):
    seen = {}
    for count in range(1, max_codewords + 1):
        for seq in itertools.product(sorted(words), repeat=count):
            text = "".join(seq)
            if text in seen and seen[text] != seq:
                return True
            seen.setdefault(text, seq)
    return False


@pytest.mark.parametrize("seed", range(80))
def test_sardinas_patterson_matches_brute_force(seed):
    words = _random_words(random.Random(seed))
    assert is_uniquely_decodable(words) == (not _ambiguous_by_brute_force(words)), sorted(words)


def test_sardinas_patterson_known_examples():
    assert is_uniquely_decodable({"a", "b"})
    assert is_uniquely_decodable({"0", "01", "11"})                # code suffixe
    assert not is_uniquely_decodable({"a", "ab", "ba"})            # a·ba = ab·a
    assert not is_uniquely_decodable({"aa", "aaa"})
    assert not is_uniquely_decodable({"", "a"}) and not is_uniquely_decodable({""})
    assert is_uniquely_decodable(set())


@pytest.mark.parametrize("seed", range(60))
def test_kraft_mcmillan_and_prefix_codes(seed):
    words = _random_words(random.Random(seed))
    total = kraft_sum(words, 2)
    assert isinstance(total, Fraction)
    if is_uniquely_decodable(words):
        assert total <= 1                                           # théorème de McMillan
    if is_prefix_code(words):
        assert is_uniquely_decodable(words) and total <= 1


@pytest.mark.parametrize("seed", range(40))
def test_automaton_prefix_freeness_agrees_with_the_finite_word_test(seed):
    words = _random_words(random.Random(seed))
    dfa = ExtendedDFA.from_regex("|".join(sorted(words)), input_symbols={"a", "b"})
    assert dfa.is_prefix_free() == is_prefix_code(words)


def test_kraft_exact_values():
    assert kraft_sum({"0", "10", "11"}, 2) == 1 and kraft_sum({"0", "1", "00"}, 2) == Fraction(5, 4)
    assert kraft_sum({"a", "a"}, 3) == Fraction(1, 3)              # les doublons ne comptent qu'une fois
