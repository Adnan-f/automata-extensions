"""HopcroftMixin : raffinement de partitions (Moore, Hopcroft) pour minimiser un DFA."""

from __future__ import annotations

from typing import FrozenSet, List

from ...utils.ordering import sort_states


class HopcroftMixin:
    """Deux autres algorithmes de minimisation, en plus de la table de paires."""

    def _refinement_input(self):
        complete = self.complete()
        return complete.induced_subautomaton(complete.accessible_states())

    def moore_partitions(self) -> List[FrozenSet[FrozenSet]]:
        """
        Les partitions successives de l'**algorithme de Moore**.

        ``P0`` sépare finals et non-finals ; ``P(k+1)`` sépare deux états de ``Pk`` dès que
        l'un de leurs successeurs (par un même symbole) est dans des blocs différents de ``Pk``.
        On s'arrête quand la partition ne change plus : la dernière est la partition de
        Myhill-Nerode. Deux états sont dans le même bloc de ``Pk`` ssi aucun mot de longueur
        au plus ``k`` ne les distingue (lien avec les rounds de ``pair_table``).

        Returns
        -------
        list of frozenset of frozenset
            ``[P0, P1, ..., Pfinale]`` sur les états accessibles de l'automate complété.

        Complexity
        ----------
        O(|Q|^2 * |Sigma|) dans le pire cas (au plus |Q| rounds).

        References
        ----------
        Moore (1956).
        """
        dfa = self._refinement_input()
        states, symbols = sort_states(dfa.states), sorted(dfa.input_symbols)

        def grouped(label):
            groups = {}
            for state in states:
                groups.setdefault(label[state], set()).add(state)
            return frozenset(frozenset(g) for g in groups.values())

        label = {s: int(s in dfa.final_states) for s in states}
        partitions = [grouped(label)]
        while True:
            signature = {s: (label[s], tuple(label[dfa.transitions[s][a]] for a in symbols)) for s in states}
            ids = {}
            refined = {s: ids.setdefault(signature[s], len(ids)) for s in states}
            if len(ids) == len(set(label.values())):
                return partitions
            label = refined
            partitions.append(grouped(label))

    def hopcroft_minimize(self):
        """
        DFA minimal complet par l'**algorithme de Hopcroft** (raffinement par « séparateurs »).

        On part de la partition {finals, non-finals} et d'une liste de blocs à traiter ; pour
        chaque séparateur ``A`` et symbole ``a``, les blocs ``Y`` coupés par l'ensemble des
        états menant dans ``A`` par ``a`` sont scindés, et l'on ne retraite que le plus petit
        morceau (d'où la complexité en ``n log n``). Le résultat est identique à
        ``residual_automaton`` (états ``q0, q1, ...`` dans l'ordre d'un BFS).

        Complexity
        ----------
        O(|Sigma| * |Q| log |Q|) (avec des structures de données adaptées ; cette version
        pédagogique utilise des ensembles Python).

        References
        ----------
        Hopcroft (1971).
        """
        dfa = self._refinement_input()
        states, symbols = sort_states(dfa.states), sorted(dfa.input_symbols)
        finals = frozenset(dfa.final_states)
        nonfinals = frozenset(states) - finals
        blocks = [b for b in (finals, nonfinals) if b]
        inverse = {a: {} for a in symbols}
        for s in states:
            for a in symbols:
                inverse[a].setdefault(dfa.transitions[s][a], set()).add(s)

        work = [min(blocks, key=len)] if len(blocks) == 2 else []
        while work:
            splitter = work.pop()
            for a in symbols:
                predecessors = set()
                for target in splitter:
                    predecessors |= inverse[a].get(target, set())
                if not predecessors:
                    continue
                refined = []
                for block in blocks:
                    inside, outside = block & predecessors, block - predecessors
                    if inside and outside:
                        inside, outside = frozenset(inside), frozenset(outside)
                        refined += [inside, outside]
                        if block in work:
                            work.remove(block)
                            work += [inside, outside]
                        else:
                            work.append(inside if len(inside) <= len(outside) else outside)
                    else:
                        refined.append(block)
                blocks = refined

        block_of = {s: b for b in blocks for s in b}
        start = block_of[dfa.initial_state]
        names, transitions, queue, head = {start: "q0"}, {}, [start], 0
        while head < len(queue):
            block = queue[head]
            head += 1
            representative = next(iter(block))
            row = {}
            for a in symbols:
                target = block_of[dfa.transitions[representative][a]]
                if target not in names:
                    names[target] = f"q{len(names)}"
                    queue.append(target)
                row[a] = names[target]
            transitions[names[block]] = row
        return self.__class__(
            states=frozenset(transitions), input_symbols=frozenset(dfa.input_symbols),
            transitions=transitions, initial_state="q0",
            final_states=frozenset(names[b] for b in names if next(iter(b)) in finals))
