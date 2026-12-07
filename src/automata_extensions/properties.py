"""Vérification de propriétés de langages, avec témoin et preuve (voir ``results``)."""

from __future__ import annotations

from .fa.fa_mixins.counterexample import _as_dfa, _extend_alphabet
from .results import EqualityResult, InclusionResult


def _accepts(dfa, word: str) -> bool:
    """Acceptation tolérante : un symbole inconnu de l'alphabet fait rejeter le mot."""
    return all(symbol in dfa.input_symbols for symbol in word) and dfa.accepts_input(word)


def check_equivalence(left, right) -> EqualityResult:
    """
    Les langages de ``left`` et ``right`` sont-ils égaux ? Chacun peut être un DFA, un NFA, un ``Regex``
    ou une ``Grammar`` régulière (de types différents si l'on veut). Les alphabets peuvent différer.

    Si la réponse est non, ``witness`` est le plus court mot (puis le plus petit alphabétiquement) que
    l'un des deux langages contient et pas l'autre, et ``accepted_by`` dit lequel.

    Raises
    ------
    ValueError
        Si une grammaire n'est pas régulière.
    TypeError
        Si un argument n'est pas un DFA, NFA, Regex ou Grammar.

    Complexity
    ----------
    O(n1 * n2 * |Sigma|) pour deux DFA de n1 et n2 états (plus la déterminisation éventuelle).

    Examples
    --------
    >>> check_equivalence(parse_regex("(a|b)*a"), parse_regex("(a|b)*")).witness
    ''
    """
    a, b = _as_dfa(left), _as_dfa(right)
    word = a.distinguishing_word(b)
    if word is None:
        proof = (f"Les deux langages sont égaux : le produit synchronisé des automates déterministes "
                 f"({len(a.states)} et {len(b.states)} états) n'atteint aucun couple d'états de finalités "
                 "différentes.")
        return EqualityResult("Les deux langages sont-ils égaux ?", True, None, proof, None)
    side = "left" if _accepts(a, word) else "right"
    owner, other = ("le premier", "le second") if side == "left" else ("le second", "le premier")
    shown = "le mot vide" if word == "" else f"le mot « {word} »"
    proof = f"{shown[0].upper() + shown[1:]} est accepté par {owner} langage mais pas par {other}."
    return EqualityResult("Les deux langages sont-ils égaux ?", False, word, proof, side)


def check_inclusion(left, right) -> InclusionResult:
    """
    ``L(left) ⊆ L(right)`` ? Mêmes types d'arguments que ``check_equivalence``.

    Si la réponse est non, ``witness`` est un plus court mot de ``L(left) \\ L(right)``.

    Complexity
    ----------
    O(n1 * n2 * |Sigma|)

    Examples
    --------
    >>> check_inclusion(parse_regex("a+"), parse_regex("aa+")).witness
    'a'
    """
    a, b = _as_dfa(left), _as_dfa(right)
    alphabet = frozenset(a.input_symbols) | frozenset(b.input_symbols)
    ea, eb = _extend_alphabet(a, alphabet), _extend_alphabet(b, alphabet)
    difference = ea.product(eb, is_final=lambda s1, s2: s1 in ea.final_states and s2 not in eb.final_states)
    word = difference.shortest_word()
    if word is None:
        proof = ("Tout mot du premier langage est dans le second : la différence L1 \\ L2 est vide "
                 f"(produit de {len(ea.states)} et {len(eb.states)} états complétés).")
        return InclusionResult("Le premier langage est-il inclus dans le second ?", True, None, proof)
    shown = "Le mot vide" if word == "" else f"Le mot « {word} »"
    proof = f"{shown} est dans le premier langage mais pas dans le second."
    return InclusionResult("Le premier langage est-il inclus dans le second ?", False, word, proof)
