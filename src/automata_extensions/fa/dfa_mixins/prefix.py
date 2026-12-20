"""PrefixMixin : clôture par préfixe (items 27-28)."""

from __future__ import annotations

from typing import TypeVar

DFAType = TypeVar("DFAType")


class PrefixMixin:
    """Test de clôture par préfixe et extraction du plus grand sous-langage préfixe-clos."""

    def is_prefix_closed(self) -> bool:
        """
        Teste si le langage est clos par préfixe.

        Un langage est préfixe-clos ssi tous ses états utiles sont finaux :
        s'il existait un état utile non final, un mot y menant serait un
        préfixe d'un mot accepté sans être lui-même accepté.

        Returns
        -------
        bool

        Complexity
        ----------
        O(|Q| + |E|)
        """
        useful = self.useful_states()
        return useful.issubset(self._final_states_set())

    def prefix_closed_sublanguage(self: DFAType) -> DFAType:
        """
        Construit le plus grand sous-langage préfixe-clos inclus dans L(self).

        Un mot est accepté si lui-même et tous ses préfixes sont acceptés
        par l'automate d'origine.

        Les transitions menant à un état non final sont redirigées
        vers un état puits non final.

        Returns
        -------
        DFA
            Nouvel automate reconnaissant le plus grand sous-langage
            préfixe-clos de L(self).

        Complexity
        ----------
        O(|Q| * |Σ|)
        """
        params = dict(self.input_parameters)

        states = set(self.states)
        alphabet = set(self.input_symbols)
        final_states = set(self.final_states)
        original_transitions = self.transitions

        if "final_states" not in params or "transitions" not in params:
            raise TypeError(
                "prefix_closed_sublanguage: nécessite un DFA."
            )

        # Création d'un état puits qui ne peut jamais être accepté.
        sink = "__prefix_rejecting_sink__"
        while sink in states:
            sink += "_"

        states.add(sink)

        transitions = {}

        for state in states:
            transitions[state] = {}

            for symbol in alphabet:
                if state == sink:
                    transitions[state][symbol] = sink
                    continue

                outgoing = original_transitions.get(state, {})

                if state in final_states and symbol in outgoing:
                    target = outgoing[symbol]

                    if target in final_states:
                        transitions[state][symbol] = target
                    else:
                        transitions[state][symbol] = sink
                else:
                    transitions[state][symbol] = sink

        params["states"] = frozenset(states)
        params["transitions"] = transitions
        params["final_states"] = frozenset(final_states)

        return self.__class__(**params)