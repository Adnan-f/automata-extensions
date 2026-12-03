"""PumpingMixin : lemme de pompage rendu constructif.

Le lemme de pompage dit qu'un langage régulier admet une longueur ``p`` telle que tout mot
``w`` du langage de longueur au moins ``p`` se découpe en ``w = xyz`` avec ``|xy| <= p``,
``|y| >= 1`` et ``x y^k z`` dans le langage pour tout ``k >= 0``. Ici le découpage est
**calculé** à partir de l'automate : ``y`` est la boucle de l'exécution.
"""

from __future__ import annotations

from typing import Tuple

from .counterexample import _as_dfa


class PumpingMixin:
    """Longueur de pompage, découpage ``xyz`` d'un mot accepté et vérification."""

    def _pumping_dfa(self):
        return _as_dfa(self).residual_automaton()

    def pumping_length(self) -> int:
        """
        Plus petite longueur de pompage « naturelle » : le nombre d'états du DFA minimal complet.

        Tout mot de cette longueur ou plus passe deux fois par le même état dans ses ``p``
        premiers pas (principe des tiroirs).

        Complexity
        ----------
        O(|Q|^2 * |Sigma|)
        """
        return len(self._pumping_dfa().states)

    def pumping_decomposition(self, word: str) -> Tuple[str, str, str]:
        """
        Découpage ``(x, y, z)`` d'un mot **accepté** avec ``|xy| <= p``, ``|y| >= 1`` et
        ``x y^k z`` accepté pour tout ``k >= 0``.

        On suit l'exécution dans le DFA minimal complet et on s'arrête au premier état déjà
        visité : ``y`` est la boucle entre les deux visites.

        Parameters
        ----------
        word : str
            Mot du langage. S'il est plus court que ``p``, un découpage peut ne pas exister.

        Returns
        -------
        tuple of str
            ``(x, y, z)`` avec ``x + y + z == word``.

        Raises
        ------
        ValueError
            Si le mot n'est pas accepté, contient un symbole inconnu, ou si l'exécution ne
            répète aucun état (mot trop court).

        Complexity
        ----------
        O(|mot|) après la construction du DFA minimal.
        """
        if not self.accepts_input(word):
            raise ValueError(f"mot non accepté : {word!r}")
        dfa = self._pumping_dfa()
        state, seen = dfa.initial_state, {dfa.initial_state: 0}
        for position, symbol in enumerate(word, start=1):
            state = dfa.transitions[state][symbol]
            if state in seen:
                start = seen[state]
                return word[:start], word[start:position], word[position:]
            seen[state] = position
        raise ValueError("aucun état répété : mot plus court que la longueur de pompage")

    def verify_pumping(self, x: str, y: str, z: str, up_to: int = 5) -> bool:
        """
        Vérifie ``y != ''`` et que ``x y^k z`` est accepté pour ``k = 0, 1, ..., up_to``.

        Complexity
        ----------
        O(up_to * |mot|)
        """
        return y != "" and all(self.accepts_input(x + y * k + z) for k in range(up_to + 1))
