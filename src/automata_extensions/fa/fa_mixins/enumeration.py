"""EnumerationMixin : numérotation des mots d'un langage dans l'ordre shortlex.

L'ordre *shortlex* classe les mots par longueur croissante, puis par ordre alphabétique. Pour un
langage régulier, on peut calculer le **rang** d'un mot et retrouver le **n-ième mot** sans rien
énumérer, par programmation dynamique sur l'automate (nombre de mots acceptés depuis chaque état).
"""

from __future__ import annotations

from .counterexample import _as_dfa


class EnumerationMixin:
    """``rank``, ``nth_word`` et ``count_words_up_to``."""

    @staticmethod
    def _extend_counts(dfa, counts, length):
        """Complète ``counts`` (liste de dict état -> nombre de mots acceptés de cette longueur)."""
        symbols = sorted(dfa.input_symbols)
        while len(counts) <= length:
            previous = counts[-1]
            counts.append({s: sum(previous[dfa.transitions[s][a]] for a in symbols) for s in dfa.states})
        return counts

    def _count_table(self):
        dfa = _as_dfa(self).complete()
        return dfa, [{s: 1 if s in dfa.final_states else 0 for s in dfa.states}]

    def count_words_up_to(self, max_length: int) -> int:
        """
        Nombre de mots du langage de longueur au plus ``max_length``.

        Complexity
        ----------
        O(max_length * |Q| * |Sigma|)
        """
        dfa, counts = self._count_table()
        self._extend_counts(dfa, counts, max_length)
        return sum(counts[length][dfa.initial_state] for length in range(max_length + 1))

    def rank(self, word: str) -> int:
        """
        Rang (à partir de 0) de ``word`` parmi les mots du langage, dans l'ordre shortlex : le
        nombre de mots du langage strictement plus petits.

        Raises
        ------
        ValueError
            Si le mot n'appartient pas au langage.

        Complexity
        ----------
        O(|mot| * |Q| * |Sigma|)
        """
        dfa, counts = self._count_table()
        if any(ch not in dfa.input_symbols for ch in word) or not dfa.accepts_input(word):
            raise ValueError(f"mot non accepté : {word!r}")
        size = len(word)
        self._extend_counts(dfa, counts, size)
        symbols = sorted(dfa.input_symbols)
        result = sum(counts[length][dfa.initial_state] for length in range(size))
        state = dfa.initial_state
        for position, letter in enumerate(word):
            for symbol in symbols:
                if symbol >= letter:
                    break
                result += counts[size - position - 1][dfa.transitions[state][symbol]]
            state = dfa.transitions[state][letter]
        return result

    def nth_word(self, index: int) -> str:
        """
        Le mot de rang ``index`` (à partir de 0) du langage, dans l'ordre shortlex ; réciproque
        de ``rank``.

        Raises
        ------
        IndexError
            Si ``index`` est négatif ou dépasse le cardinal d'un langage fini.

        Complexity
        ----------
        O(longueur du résultat * |Q| * |Sigma|)
        """
        if index < 0:
            raise IndexError("le rang doit être positif")
        dfa, counts = self._count_table()
        finite = dfa.is_finite()
        remaining, length = index, 0
        while True:
            self._extend_counts(dfa, counts, length)
            total = counts[length][dfa.initial_state]
            if remaining < total:
                break
            remaining -= total
            length += 1
            if finite and length > len(dfa.states):
                raise IndexError("le langage a moins de mots que ce rang")
        symbols = sorted(dfa.input_symbols)
        state, letters = dfa.initial_state, []
        for position in range(length):
            for symbol in symbols:
                target = dfa.transitions[state][symbol]
                ways = counts[length - position - 1][target]
                if remaining < ways:
                    letters.append(symbol)
                    state = target
                    break
                remaining -= ways
        return "".join(letters)
