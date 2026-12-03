"""AmbiguityMixin : ambiguïté et réduction d'un NFA.

Un NFA est *non ambigu* si tout mot accepté a **exactement un** chemin acceptant. C'est une
notion plus fine que l'équivalence de langages : deux NFA équivalents peuvent différer par
leur ambiguïté (par exemple un NFA de Thompson est souvent ambigu).
"""

from __future__ import annotations

from collections import deque
from typing import Optional

from ...utils.ordering import sort_states


class AmbiguityMixin:
    """Chemins acceptants, témoin d'ambiguïté et quotient par bisimulation."""

    def _require_epsilon_free(self) -> None:
        if any(row.get("") for row in self.transitions.values()):
            raise ValueError(
                "l'ambiguïté est définie ici pour un NFA sans ε-transition : utilisez l'automate "
                "de Glushkov (Regex.to_glushkov_nfa()) ; supprimer les ε-transitions peut modifier "
                "l'ambiguïté")

    def count_accepting_paths(self, word: str) -> int:
        """
        Nombre de chemins acceptants pour ``word`` (0 si le mot est rejeté).

        Programmation dynamique : pour chaque état, le nombre de chemins qui y mènent.

        Raises
        ------
        ValueError
            Si l'automate a des ε-transitions.

        Complexity
        ----------
        O(|mot| * |E|)
        """
        self._require_epsilon_free()
        counts = {self.initial_state: 1}
        for symbol in word:
            nxt = {}
            for state, ways in counts.items():
                for target in self.transitions.get(state, {}).get(symbol, ()):
                    nxt[target] = nxt.get(target, 0) + ways
            counts = nxt
        return sum(ways for state, ways in counts.items() if state in self.final_states)

    def ambiguity_witness(self) -> Optional[str]:
        """
        Plus court mot (puis plus petit alphabétiquement) ayant **au moins deux** chemins
        acceptants distincts, ou ``None`` si le NFA est non ambigu.

        Parcours en largeur du produit de l'automate avec lui-même, avec un drapeau « les deux
        chemins ont déjà différé » : on cherche un couple d'états finaux atteint avec le drapeau.

        Raises
        ------
        ValueError
            Si l'automate a des ε-transitions.

        Complexity
        ----------
        O(|Q|^2 * |Sigma|)
        """
        self._require_epsilon_free()
        start = (self.initial_state, self.initial_state, False)
        parent = {start: None}
        queue = deque([start])
        symbols = sorted(self.input_symbols)
        while queue:
            node = queue.popleft()
            p, q, diverged = node
            if diverged and p in self.final_states and q in self.final_states:
                word = []
                while parent[node] is not None:
                    node, symbol = parent[node]
                    word.append(symbol)
                return "".join(reversed(word))
            for symbol in symbols:
                for p2 in sort_states(self.transitions.get(p, {}).get(symbol, ())):
                    for q2 in sort_states(self.transitions.get(q, {}).get(symbol, ())):
                        child = (p2, q2, diverged or p2 != q2)
                        if child not in parent:
                            parent[child] = (node, symbol)
                            queue.append(child)
        return None

    def is_unambiguous(self) -> bool:
        """Vrai si tout mot accepté a un seul chemin acceptant (voir ``ambiguity_witness``)."""
        return self.ambiguity_witness() is None

    def bisimulation_quotient(self):
        """
        NFA réduit : on fusionne les états **bisimilaires** (même finalité et mêmes
        transitions vers des classes équivalentes, calcul par raffinement de partition).

        Le langage est conservé et le nombre d'états ne peut que diminuer ou rester égal. Pour
        un DFA complet accessible, on retrouve exactement les classes de Myhill-Nerode. Les
        ε-transitions sont d'abord supprimées.

        Complexity
        ----------
        O(|Q| * |E|)
        """
        nfa = self.remove_epsilon_transitions() if any(r.get("") for r in self.transitions.values()) else self
        nfa = nfa.induced_subautomaton(nfa.accessible_states())
        states = sort_states(nfa.states)
        label = {s: int(s in nfa.final_states) for s in states}
        while True:
            signature = {
                s: (label[s], frozenset((a, label[t]) for a, targets in nfa.transitions.get(s, {}).items()
                                        for t in targets))
                for s in states}
            ids = {}
            refined = {s: ids.setdefault(signature[s], len(ids)) for s in states}
            stable = len(ids) == len(set(label.values()))
            label = refined
            if stable:
                break
        groups = {}
        for s in states:
            groups.setdefault(label[s], set()).add(s)
        group_of = {s: frozenset(groups[label[s]]) for s in states}
        transitions = {}
        for group in set(group_of.values()):
            row = {}
            for member in group:
                for a, targets in nfa.transitions.get(member, {}).items():
                    row[a] = row.get(a, frozenset()) | frozenset(group_of[t] for t in targets)
            transitions[group] = row
        return self.__class__(
            states=frozenset(transitions), input_symbols=frozenset(nfa.input_symbols),
            transitions=transitions, initial_state=group_of[nfa.initial_state],
            final_states=frozenset(group_of[s] for s in nfa.final_states))
