"""CodePropertiesMixin : langages préfixes, suffixes (théorie des codes)."""

from __future__ import annotations

from .counterexample import _as_dfa


class CodePropertiesMixin:
    """Un langage est *sans préfixe* si aucun de ses mots n'est préfixe strict d'un autre."""

    def is_prefix_free(self) -> bool:
        """
        Teste si aucun mot du langage n'est préfixe **strict** d'un autre mot du langage
        (le langage est un *code préfixe* ; le décodage est alors instantané).

        Dans le DFA élagué, c'est vrai ssi aucun état final n'a de transition sortante (elle
        mènerait forcément à un état utile, donc à un mot plus long du langage).

        Complexity
        ----------
        O(|Q| + |E|) après déterminisation éventuelle.
        """
        trimmed = _as_dfa(self).trim()
        if trimmed.is_empty():
            return True
        return not any(trimmed.transitions.get(f, {}) for f in trimmed.final_states)

    def is_suffix_free(self) -> bool:
        """
        Teste si aucun mot du langage n'est suffixe strict d'un autre (langage préfixe du miroir).

        Complexity
        ----------
        O(2^|Q|) dans le pire cas (déterminisation du miroir).
        """
        return _as_dfa(self.reverse()).is_prefix_free()

    def is_bifix_free(self) -> bool:
        """Teste si le langage est à la fois sans préfixe et sans suffixe (code *bifixe*)."""
        return self.is_prefix_free() and self.is_suffix_free()
