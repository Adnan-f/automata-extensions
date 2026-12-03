"""DistinctionMixin : suffixe distinguant deux états d'un DFA."""

from __future__ import annotations

from collections import deque
from typing import Hashable, Optional


class DistinctionMixin:
    """Explique *pourquoi* deux états ne sont pas équivalents, par un mot."""

    def distinguishing_suffix(self, p: Hashable, q: Hashable) -> Optional[str]:
        """
        Plus court suffixe qui **distingue** les états ``p`` et ``q`` : un mot ``w`` tel qu'exactement
        un des deux états ``δ*(p, w)`` et ``δ*(q, w)`` est final. À longueur égale, le plus petit
        dans l'ordre lexicographique. ``None`` si les deux états sont équivalents.

        Parcours en largeur des couples d'états depuis ``(p, q)`` (symboles dans l'ordre) ; le premier
        couple de finalités différentes est atteint par le plus court chemin. La longueur du résultat
        est aussi le *round* de marquage de la paire dans ``pair_table``. Un DFA partiel est complété
        par un puits implicite.

        Parameters
        ----------
        p, q : state
            Deux états de l'automate.

        Returns
        -------
        str or None
            ``""`` si un seul des deux états est final.

        Raises
        ------
        ValueError
            Si ``p`` ou ``q`` n'est pas un état de l'automate.

        Complexity
        ----------
        O(|Q|^2 * |Sigma|)

        Examples
        --------
        >>> d.distinguishing_suffix("1", "2")  # d : nombre de a multiple de 3
        'a'
        """
        for state in (p, q):
            if state not in self.states:
                raise ValueError(f"état inconnu : {state!r}")
        dfa = self.complete()
        symbols = sorted(dfa.input_symbols)
        finals = dfa.final_states
        start = (p, q)
        parent = {start: None}
        queue = deque([start])
        while queue:
            node = queue.popleft()
            left, right = node
            if (left in finals) != (right in finals):
                word = []
                while parent[node] is not None:
                    node, symbol = parent[node]
                    word.append(symbol)
                return "".join(reversed(word))
            for symbol in symbols:
                child = (dfa.transitions[left][symbol], dfa.transitions[right][symbol])
                if child not in parent:
                    parent[child] = (node, symbol)
                    queue.append(child)
        return None
