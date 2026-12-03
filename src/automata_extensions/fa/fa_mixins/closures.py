"""ClosureMixin : opérations de clôture des langages réguliers (préfixes, suffixes, facteurs...).

Chaque méthode renvoie un **NFA** (souvent avec des ε-transitions) reconnaissant l'image du
langage ; on peut ensuite le déterminiser. Les langages réguliers sont clos par toutes ces
opérations, ce qui est précisément ce que ces constructions démontrent.
"""

from __future__ import annotations


def _fresh(base: str, taken) -> str:
    name = base
    while name in taken:
        name += "_"
    return name


def _table(fa, keep):
    """Transitions de ``fa`` restreintes à ``keep``, en NFA : état -> symbole -> frozenset."""
    table = {}
    for state in keep:
        row = {}
        for symbol, target in fa.transitions.get(state, {}).items():
            targets = frozenset(t for t in (target if fa._nondeterministic else {target}) if t in keep)
            if targets:
                row[symbol] = targets
        table[state] = row
    return table


class ClosureMixin:
    """Préfixes, suffixes, facteurs, sous-mots, sur-mots et décalages circulaires d'un langage."""

    def _closure_parts(self):
        """(états utiles, table NFA restreinte) ou ``None`` si le langage est vide."""
        from automata.fa.gnfa import GNFA

        if isinstance(self, GNFA):
            raise TypeError("opération non définie pour un GNFA")
        useful = self.useful_states()
        if not useful:
            return None
        return useful, _table(self, useful)

    def _empty_language_nfa(self):
        from ..nfa import ExtendedNFA

        return ExtendedNFA(states=frozenset({"q0"}), input_symbols=frozenset(self.input_symbols),
                           transitions={"q0": {}}, initial_state="q0", final_states=frozenset())

    def prefixes(self):
        """
        NFA de ``Pref(L) = {u : il existe v avec uv dans L}``.

        On élague l'automate (états utiles) et on rend **tous** ses états finaux : un préfixe
        est un mot qui mène à un état d'où l'on peut encore atteindre un final.

        Complexity
        ----------
        O(|Q| + |E|)
        """
        from ..nfa import ExtendedNFA

        parts = self._closure_parts()
        if parts is None:
            return self._empty_language_nfa()
        useful, table = parts
        return ExtendedNFA(states=frozenset(useful), input_symbols=frozenset(self.input_symbols),
                           transitions=table, initial_state=self.initial_state, final_states=frozenset(useful))

    def suffixes(self):
        """
        NFA de ``Suff(L) = {v : il existe u avec uv dans L}``.

        Un nouvel état initial est relié par ε à tous les états utiles : on peut « commencer
        au milieu » d'un mot accepté.

        Complexity
        ----------
        O(|Q| + |E|)
        """
        from ..nfa import ExtendedNFA

        parts = self._closure_parts()
        if parts is None:
            return self._empty_language_nfa()
        useful, table = parts
        start = _fresh("__suffix_start__", useful)
        table = dict(table)
        table[start] = {"": frozenset(useful)}
        return ExtendedNFA(states=frozenset(useful | {start}), input_symbols=frozenset(self.input_symbols),
                           transitions=table, initial_state=start,
                           final_states=frozenset(self._final_states_set() & useful))

    def factors(self):
        """
        NFA de ``Fact(L) = {u : il existe x, y avec xuy dans L}`` (facteurs ou sous-chaînes
        contiguës).

        Combine les deux constructions précédentes : départ n'importe où, arrivée n'importe où.

        Complexity
        ----------
        O(|Q| + |E|)
        """
        from ..nfa import ExtendedNFA

        parts = self._closure_parts()
        if parts is None:
            return self._empty_language_nfa()
        useful, table = parts
        start = _fresh("__factor_start__", useful)
        table = dict(table)
        table[start] = {"": frozenset(useful)}
        return ExtendedNFA(states=frozenset(useful | {start}), input_symbols=frozenset(self.input_symbols),
                           transitions=table, initial_state=start, final_states=frozenset(useful))

    def subsequences(self):
        """
        NFA de la **clôture vers le bas** de ``L`` pour l'ordre des sous-mots (``u`` est un
        sous-mot de ``w`` si l'on obtient ``u`` en effaçant des lettres de ``w``, pas
        forcément contiguës).

        Chaque transition ``p --a--> q`` reçoit en plus une ε-transition ``p --> q``. Que cette
        clôture soit toujours régulière, même pour un langage quelconque, est le lemme de Higman.

        Complexity
        ----------
        O(|Q| + |E|)
        """
        from ..nfa import ExtendedNFA

        parts = self._closure_parts()
        if parts is None:
            return self._empty_language_nfa()
        useful, table = parts
        new = {}
        for state, row in table.items():
            skipped = set(row.get("", ()))
            for symbol, targets in row.items():
                skipped |= targets
            new[state] = {**row, "": frozenset(skipped)}
        return ExtendedNFA(states=frozenset(useful), input_symbols=frozenset(self.input_symbols),
                           transitions=new, initial_state=self.initial_state,
                           final_states=frozenset(self._final_states_set() & useful))

    def supersequences(self):
        """
        NFA de la **clôture vers le haut** de ``L`` : les mots contenant, comme sous-mot, un mot
        de ``L`` (on peut insérer n'importe quelles lettres n'importe où).

        Chaque état reçoit une boucle sur chaque symbole de l'alphabet.

        Complexity
        ----------
        O(|Q| * |Sigma| + |E|)
        """
        from ..nfa import ExtendedNFA

        parts = self._closure_parts()
        if parts is None:
            return self._empty_language_nfa()
        useful, table = parts
        new = {}
        for state, row in table.items():
            row = dict(row)
            for symbol in self.input_symbols:
                row[symbol] = frozenset(row.get(symbol, frozenset()) | {state})
            new[state] = row
        return ExtendedNFA(states=frozenset(useful), input_symbols=frozenset(self.input_symbols),
                           transitions=new, initial_state=self.initial_state,
                           final_states=frozenset(self._final_states_set() & useful))

    def cyclic_shift(self):
        """
        NFA du **décalage circulaire** ``Cyc(L) = {vu : uv dans L}``.

        Construction à deux phases par état « de jonction » ``q`` : on lit ``v`` en partant de
        ``q`` jusqu'à un état final, on saute (ε) à l'état initial, puis on lit ``u`` de l'état
        initial jusqu'à ``q``. Le mot lu est ``vu`` et ``uv`` est accepté par l'automate d'origine.
        La taille est quadratique : 2·|Q|² + 1 états.

        Complexity
        ----------
        O(|Q|^2 + |Q| * |E|)

        References
        ----------
        Hopcroft, Motwani, Ullman — propriétés de clôture des langages réguliers.
        """
        from ..nfa import ExtendedNFA

        parts = self._closure_parts()
        if parts is None:
            return self._empty_language_nfa()
        useful, table = parts
        finals = self._final_states_set() & useful
        start = "__cyclic_start__"
        trans = {start: {"": frozenset((q, 1, q) for q in useful)}}
        states = {start}
        for q in useful:
            for s in useful:
                for phase in (1, 2):
                    node = (q, phase, s)
                    states.add(node)
                    trans[node] = {sym: frozenset((q, phase, t) for t in targets)
                                   for sym, targets in table[s].items()}
            for s in finals:                                   # fin de v : saut vers le début de u
                row = trans[(q, 1, s)]
                row[""] = frozenset(row.get("", frozenset()) | {(q, 2, self.initial_state)})
        return ExtendedNFA(states=frozenset(states), input_symbols=frozenset(self.input_symbols),
                           transitions=trans, initial_state=start,
                           final_states=frozenset((q, 2, q) for q in useful))
