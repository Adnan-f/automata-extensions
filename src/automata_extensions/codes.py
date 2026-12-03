"""Théorie des codes sur des ensembles **finis** de mots : Sardinas-Patterson et inégalité de Kraft."""

from __future__ import annotations

from fractions import Fraction
from typing import Iterable


def is_prefix_code(words: Iterable[str]) -> bool:
    """
    Vrai si aucun mot n'est préfixe strict d'un autre.

    Complexity
    ----------
    O(m^2 * L) pour m mots de longueur au plus L.
    """
    code = set(words)
    return not any(u != v and v.startswith(u) for u in code for v in code)


def is_uniquely_decodable(words: Iterable[str]) -> bool:
    """
    Teste, par l'**algorithme de Sardinas-Patterson**, si l'ensemble de mots est un code :
    toute concaténation de mots admet une factorisation **unique**.

    On calcule les « suffixes pendants » ``S1`` (``u^-1 v`` pour ``u`` préfixe strict de ``v``),
    puis ``S(n+1) = C^-1 S(n) ∪ S(n)^-1 C`` ; l'ensemble n'est pas un code ssi le mot vide
    finit par apparaître. Un ensemble contenant le mot vide n'est jamais un code.

    Complexity
    ----------
    O(m * s * L) par itération, au plus 2^s itérations (s = nombre de suffixes possibles).

    References
    ----------
    Sardinas & Patterson (1953).
    """
    code = set(words)
    if "" in code:
        return False
    pending = {v[len(u):] for u in code for v in code if u != v and v.startswith(u)}
    seen = set()
    while pending:
        if "" in pending:
            return False
        key = frozenset(pending)
        if key in seen:
            return True
        seen.add(key)
        pending = ({s[len(w):] for w in code for s in pending if s.startswith(w)}
                   | {w[len(s):] for s in pending for w in code if w.startswith(s)})
    return True


def kraft_sum(words: Iterable[str], alphabet_size: int) -> Fraction:
    """
    Somme de Kraft ``sum(k^-|w|)`` (exacte, en fraction). Un code uniquement déchiffrable
    sur ``k`` lettres vérifie ``kraft_sum <= 1`` (McMillan) ; la réciproque donne l'existence
    d'un code préfixe de mêmes longueurs.

    Complexity
    ----------
    O(m)
    """
    return sum((Fraction(1, alphabet_size ** len(w)) for w in set(words)), Fraction(0))
