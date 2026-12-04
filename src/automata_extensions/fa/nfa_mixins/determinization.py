"""DeterminizationMixin : construction des sous-ensembles (item 35), avec trace observable."""

from __future__ import annotations

from typing import TypeVar

from ...traces import DeterminizationStep, DeterminizationTrace

NFAType = TypeVar("NFAType")
DFAType = TypeVar("DFAType")


class DeterminizationMixin:
    """Détermine un NFA (avec ou sans epsilon-transitions) par construction des sous-ensembles."""

    def determinize_trace(self) -> DeterminizationTrace:
        """
        Construction des sous-ensembles **observable** : renvoie le DFA et toutes les étapes.

        Algorithme classique : l'état initial du DFA est ``ε-fermeture({q0})`` ; pour chaque sous-ensemble
        ``S`` découvert (parcours en largeur) et chaque symbole ``a`` (ordre alphabétique), on calcule
        ``move(S, a)`` puis son ``ε-fermeture``, qui est le sous-ensemble d'arrivée. L'ensemble vide est un
        sous-ensemble comme un autre (état puits implicite d'un NFA partiel). Un sous-ensemble est final
        s'il contient un état final du NFA. L'ordre des étapes ne dépend pas de la graine de hachage.

        Returns
        -------
        DeterminizationTrace
            ``trace.dfa`` est le DFA ; ``trace.steps`` les étapes ; ``str(trace)`` un déroulé lisible ;
            ``trace.to_dict()`` une version sérialisable en JSON.

        Complexity
        ----------
        O(2^|Q| * |Sigma| * |Q|) dans le pire cas.

        References
        ----------
        Hopcroft, Motwani, Ullman.

        Examples
        --------
        >>> trace = n.determinize_trace()   # n : NFA avec une ε-transition
        >>> trace.dfa.accepts_input("ab")
        True
        """
        from ..dfa import ExtendedDFA  # import tardif (dépendance circulaire sinon)

        symbols = tuple(sorted(self.input_symbols))
        finals = self._final_states_set()
        start = frozenset(self.epsilon_closure(self.initial_state))

        subsets = [start]
        seen = {start}
        transitions: dict = {}
        steps = []
        head = 0
        while head < len(subsets):
            current = subsets[head]
            row = {}
            for symbol in symbols:
                moved = frozenset(t for q in current for t in self.transitions.get(q, {}).get(symbol, ()))
                target = frozenset(self.epsilon_closure_of_set(moved))
                is_new = target not in seen
                if is_new:
                    seen.add(target)
                    subsets.append(target)
                steps.append(DeterminizationStep(head, current, symbol, moved, target, is_new))
                row[symbol] = target
            transitions[current] = row
            head += 1

        final_subsets = frozenset(s for s in subsets if s & finals)
        dfa = ExtendedDFA(
            states=frozenset(subsets),
            input_symbols=frozenset(self.input_symbols),
            transitions=transitions,
            initial_state=start,
            final_states=final_subsets,
            allow_partial=True,
        )
        return DeterminizationTrace(symbols, self.initial_state, start, tuple(subsets), tuple(steps),
                                    final_subsets, dfa)

    def determinize(self) -> "DFAType":
        """
        Construction des sous-ensembles : DFA équivalent au NFA.

        Chaque état du DFA résultat est un ``frozenset`` d'états du NFA
        (sa fermeture epsilon). Seuls les sous-ensembles accessibles depuis
        l'état initial sont construits. Réutilise ``determinize_trace`` (le DFA est
        ``determinize_trace().dfa``).

        Returns
        -------
        DFA
            Nouveau DFA équivalent, de type ``ExtendedDFA``.

        Complexity
        ----------
        O(2^|Q| * |Sigma|) dans le pire cas.

        References
        ----------
        Hopcroft, Motwani, Ullman.
        """
        return self.determinize_trace().dfa

    def to_dfa(self) -> "DFAType":
        """
        Alias de ``determinize``.

        Returns
        -------
        DFA

        Complexity
        ----------
        O(2^|Q| * |Sigma|)
        """
        return self.determinize()
