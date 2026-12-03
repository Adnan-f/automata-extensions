"""rank / nth_word / count_words_up_to contre l'énumération shortlex par force brute."""
import random

import pytest

from automata_extensions.fa import ExtendedDFA
from tests.helpers_ext import language, rand_fa


@pytest.mark.parametrize("seed", range(80))
def test_rank_and_nth_word_match_brute_force_enumeration(seed):
    fa = rand_fa(random.Random(seed), seed)
    words = language(fa, 7)                                          # liste complète jusqu'à la longueur 7, en shortlex
    for length in range(8):
        assert fa.count_words_up_to(length) == sum(1 for w in words if len(w) <= length)
    for index, word in enumerate(words):
        assert fa.nth_word(index) == word and fa.rank(word) == index
    if fa.determinize().is_finite() if fa._nondeterministic else fa.is_finite():
        with pytest.raises(IndexError):
            fa.nth_word(len(words))                                  # fini : tous les mots sont de longueur < 5


def test_pdf_fixture_and_periodic_language(d):
    assert [d.nth_word(i) for i in range(6)] == ["", "b", "bb", "aaa", "bbb", "aaab"]
    assert d.rank("aaa") == 3 and d.count_words_up_to(3) == 5          # "", b, bb, aaa, bbb
    even = ExtendedDFA.from_regex("(aa)*", input_symbols={"a"})      # des longueurs sans mot : 1, 3, 5...
    assert [even.nth_word(i) for i in range(4)] == ["", "aa", "aaaa", "aaaaaa"]
    assert even.rank("aaaaaa") == 3


def test_huge_ranks_roundtrip_on_an_infinite_language():
    universal = ExtendedDFA.from_regex("(a|b)*", input_symbols={"a", "b"})
    for k in (10 ** 6, 10 ** 12, 10 ** 30 + 7):
        assert universal.rank(universal.nth_word(k)) == k
    assert universal.nth_word(0) == "" and universal.nth_word(1) == "a" and universal.nth_word(2) == "b"
    assert [universal.nth_word(i) for i in range(8)] == ["", "a", "b", "aa", "ab", "ba", "bb", "aaa"]


def test_errors():
    ab = ExtendedDFA.from_regex("ab", input_symbols={"a", "b"})
    assert ab.nth_word(0) == "ab" and ab.rank("ab") == 0
    for bad in (1, 10):
        with pytest.raises(IndexError):
            ab.nth_word(bad)
    with pytest.raises(IndexError):
        ab.nth_word(-1)
    for word in ("a", "", "abb", "z"):
        with pytest.raises(ValueError):
            ab.rank(word)
    empty = ExtendedDFA(states={"q"}, input_symbols={"a"}, transitions={"q": {"a": "q"}},
                        initial_state="q", final_states=set())
    with pytest.raises(IndexError):
        empty.nth_word(0)
    assert empty.count_words_up_to(5) == 0
