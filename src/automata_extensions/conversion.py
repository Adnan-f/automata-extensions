"""Conversion des objets de langage (expression régulière, grammaire) en automate."""

from __future__ import annotations


def to_automaton(obj):
    """
    Automate reconnaissant le langage de ``obj`` : un ``Regex`` donne un DFA (dérivées de Brzozowski),
    une ``Grammar`` régulière un NFA.

    Raises
    ------
    ValueError
        Pour une grammaire non régulière (ni linéaire à droite ni à gauche).
    TypeError
        Pour tout autre type d'objet.

    Complexity
    ----------
    Celle de ``Regex.to_dfa`` ou de ``Grammar.to_nfa``.

    Examples
    --------
    >>> to_automaton(parse_regex("a*b")).accepts_input("aab")
    True
    """
    from .grammar import Grammar
    from .regex.ast import Regex

    if isinstance(obj, Regex):
        return obj.to_dfa()
    if isinstance(obj, Grammar):
        return obj.to_nfa()
    raise TypeError(f"objet non supporté pour une comparaison de langages : {type(obj).__name__} "
                    "(attendu : DFA, NFA, Regex ou Grammar)")
