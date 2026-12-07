"""Résultats explicatifs : une réponse, un témoin et une preuve lisible (objets immuables)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, FrozenSet, Optional, Tuple


def _show(word: Optional[str]) -> str:
    return "ε" if word == "" else f"« {word} »"


@dataclass(frozen=True)
class Verdict:
    """
    Réponse à une question sur un ou plusieurs langages, avec de quoi la **vérifier**.

    Attributes
    ----------
    question : str
        La question posée, en français.
    result : bool
        La réponse. ``bool(verdict)`` vaut ``verdict.result``.
    witness : str or None
        Mot contre-exemple ou témoin, le plus court possible, ``""`` pour le mot vide (affiché ε),
        ``None`` quand rien n'est à exhiber.
    proof : str
        Explication lisible de la réponse.
    """

    question: str
    result: bool
    witness: Optional[str]
    proof: str

    def __bool__(self) -> bool:
        return self.result

    def to_dict(self) -> Dict[str, Any]:
        """Dictionnaire sérialisable en JSON (type, question, réponse, témoin, preuve)."""
        return {"type": type(self).__name__, "question": self.question, "result": self.result,
                "witness": self.witness, "proof": self.proof}

    def __str__(self) -> str:
        lines = [f"{self.question} -> {'oui' if self.result else 'non'}"]
        if self.witness is not None:
            lines.append(f"  témoin : {_show(self.witness)}")
        lines.append(f"  preuve : {self.proof}")
        return "\n".join(lines)


@dataclass(frozen=True)
class PropertyResult(Verdict):
    """Propriété d'un langage (vide, fini, universel, clos par préfixe...)."""


@dataclass(frozen=True)
class EqualityResult(Verdict):
    """
    Égalité de deux langages. Si elle est fausse, ``witness`` est un plus court mot de la
    différence symétrique et ``accepted_by`` indique qui l'accepte (``"left"`` ou ``"right"``).
    """

    accepted_by: Optional[str] = None


@dataclass(frozen=True)
class InclusionResult(Verdict):
    """
    Inclusion ``L1 ⊆ L2``. Si elle est fausse, ``witness`` est un plus court mot de ``L1 \\ L2``.
    """


@dataclass(frozen=True)
class MinimizationResult(Verdict):
    """
    Explication d'une minimisation : ``result`` vaut vrai si l'automate **était déjà minimal**.

    Attributes
    ----------
    dfa : ExtendedDFA
        Le DFA minimal (``minimize()``).
    merged : tuple of frozenset
        Classes d'états équivalents (de taille au moins 2) qui seront fusionnées.
    unreachable : frozenset
        États inaccessibles, supprimés.
    """

    dfa: Any = field(default=None, compare=False, hash=False, repr=False)
    merged: Tuple[FrozenSet, ...] = ()
    unreachable: FrozenSet = frozenset()
