"""Traces observables d'algorithmes : objets immuables, lisibles et sérialisables."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, FrozenSet, List, Tuple

from .utils.ordering import natural_key, state_label


def _labels(states) -> List[str]:
    """Libellés triés (ordre naturel) d'un ensemble d'états, stables d'une exécution à l'autre."""
    return sorted((state_label(s) for s in states), key=natural_key)


@dataclass(frozen=True)
class DeterminizationStep:
    """
    Une étape de la construction des sous-ensembles : lecture d'un symbole depuis un sous-ensemble.

    Attributes
    ----------
    index : int
        Numéro (ordre de découverte) du sous-ensemble ``subset`` que l'on développe.
    subset : frozenset
        Sous-ensemble ``S`` d'états du NFA (un état du DFA).
    symbol : str
        Symbole lu.
    moved : frozenset
        ``move(S, a)`` : états atteints depuis ``S`` par ``a``, **avant** la fermeture ε.
    target : frozenset
        ``ε-fermeture(move(S, a))`` : sous-ensemble d'arrivée.
    is_new : bool
        Vrai si ``target`` est découvert à cette étape (il sera développé plus tard).
    """

    index: int
    subset: FrozenSet
    symbol: str
    moved: FrozenSet
    target: FrozenSet
    is_new: bool


@dataclass(frozen=True)
class DeterminizationTrace:
    """
    Déroulé complet de la déterminisation d'un NFA par construction des sous-ensembles.

    Les étapes sont ordonnées de façon **reproductible** : sous-ensembles dans l'ordre de découverte
    (parcours en largeur), symboles dans l'ordre alphabétique.

    Attributes
    ----------
    alphabet : tuple of str
        Symboles, triés.
    nfa_initial : state
        État initial du NFA.
    start : frozenset
        ``ε-fermeture({état initial})`` : état initial du DFA.
    subsets : tuple of frozenset
        Sous-ensembles créés, dans l'ordre de découverte (``subsets[0] == start``).
    steps : tuple of DeterminizationStep
        Une étape par couple (sous-ensemble, symbole).
    final_subsets : frozenset of frozenset
        Sous-ensembles contenant au moins un état final du NFA.
    dfa : ExtendedDFA
        Le DFA obtenu (c'est celui que renvoie ``determinize``).
    """

    alphabet: Tuple[str, ...]
    nfa_initial: Any
    start: FrozenSet
    subsets: Tuple[FrozenSet, ...]
    steps: Tuple[DeterminizationStep, ...]
    final_subsets: FrozenSet[FrozenSet]
    dfa: Any

    def name(self, subset: FrozenSet) -> str:
        """Nom court du sous-ensemble dans la trace : ``S0`` (départ), ``S1``, ..."""
        return f"S{self.subsets.index(subset)}"

    def table(self) -> List[Tuple[str, str, str, str]]:
        """Lignes ``(sous-ensemble, symbole, move, ε-fermeture)`` sous forme de textes, une par étape."""
        fmt = lambda s: "{" + ",".join(_labels(s)) + "}"
        return [(f"{self.name(st.subset)} = {fmt(st.subset)}", st.symbol, fmt(st.moved), fmt(st.target))
                for st in self.steps]

    def to_dict(self) -> Dict[str, Any]:
        """
        Représentation **sérialisable en JSON** (listes, dictionnaires, chaînes et booléens).

        Les états sont remplacés par leur libellé (``state_label``) et les ensembles par des listes
        triées en ordre naturel.

        Complexity
        ----------
        O(taille de la trace)
        """
        sub = lambda s: _labels(s)
        return {
            "alphabet": list(self.alphabet),
            "nfa_initial": state_label(self.nfa_initial),
            "start": sub(self.start),
            "subsets": [{"name": f"S{i}", "states": sub(s)} for i, s in enumerate(self.subsets)],
            "steps": [{"index": st.index, "subset": sub(st.subset), "symbol": st.symbol,
                       "moved": sub(st.moved), "target": sub(st.target), "new": st.is_new}
                      for st in self.steps],
            "final_subsets": [f"S{i}" for i, s in enumerate(self.subsets) if s in self.final_subsets],
            "transitions": {f"S{i}": {st.symbol: self.name(st.target) for st in self.steps if st.index == i}
                            for i in range(len(self.subsets))},
        }

    def __str__(self) -> str:
        fmt = lambda s: "{" + ",".join(_labels(s)) + "}"
        lines = [f"Déterminisation : alphabet {{{', '.join(self.alphabet)}}}, {len(self.subsets)} sous-ensembles",
                 f"départ : ε-fermeture({{{state_label(self.nfa_initial)}}}) = {fmt(self.start)}"]
        for i, subset in enumerate(self.subsets):
            mark = "  [final]" if subset in self.final_subsets else ""
            lines.append(f"S{i} = {fmt(subset)}{mark}")
            for st in (s for s in self.steps if s.index == i):
                new = "  (nouveau)" if st.is_new else ""
                lines.append(f"    {st.symbol} : move = {fmt(st.moved)}  ->  ε-fermeture = {fmt(st.target)} = "
                             f"{self.name(st.target)}{new}")
        return "\n".join(lines)
