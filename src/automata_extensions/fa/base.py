"""ExtendedFA : couche commune à ExtendedDFA / ExtendedNFA / ExtendedGNFA.

Règle du projet : tout algorithme qui ne dépend que de ``states``,
``transitions``, ``initial_state`` et ``final_states`` est écrit ici (via des
mixins) ; seuls les algorithmes spécifiques au déterminisme ou aux
ε-transitions vont dans ``dfa.py`` / ``nfa.py`` / ``gnfa.py``.
"""

from __future__ import annotations

from typing import Any, Dict

from automata.fa.fa import FA

from .fa_mixins.pumping import PumpingMixin
from .fa_mixins.enumeration import EnumerationMixin
from .fa_mixins.code_properties import CodePropertiesMixin
from .fa_mixins.closures import ClosureMixin
from .fa_mixins.brzozowski import BrzozowskiMixin
from .fa_mixins.equations_fa import EquationsMixin
from .fa_mixins.scc import SCCMixin
from .fa_mixins.accessibility import AccessibilityMixin
from .fa_mixins.cycle import CycleMixin
from .fa_mixins.graph import GraphMixin
from .fa_mixins.language_operations import LanguageOperationsMixin
from .fa_mixins.morphism import MorphismMixin
from .fa_mixins.regex import RegexMixin
from .fa_mixins.regex_arden import ArdenMixin
from .fa_mixins.regex_optimum import RegexOptimumMixin
from .fa_mixins.reverse import ReverseMixin
from .fa_mixins.traversal import TraversalMixin
from .fa_mixins.grammar_fa import GrammarMixin
from .fa_mixins.determinism import DeterminismMixin
from .fa_mixins.quotient_fa import QuotientMixin
from .fa_mixins.word import WordMixin
from .fa_mixins.animation import AnimationMixin
from .fa_mixins.visualisation import VisualisationMixin
from .fa_mixins.counterexample import CounterexampleMixin

class ExtendedFA(
    EnumerationMixin,
    CodePropertiesMixin,
    PumpingMixin,
    ClosureMixin,
    EquationsMixin,
    SCCMixin,
    BrzozowskiMixin,
    CounterexampleMixin,
    AnimationMixin,
    VisualisationMixin,
    QuotientMixin,
    DeterminismMixin,
    WordMixin,
    GrammarMixin,
    RegexOptimumMixin,
    ArdenMixin,
    RegexMixin,
    LanguageOperationsMixin,
    ReverseMixin,
    MorphismMixin,
    CycleMixin,
    AccessibilityMixin,
    TraversalMixin,
    GraphMixin,
    FA,
):
    """
    Base commune des automates finis étendus.

    Les mixins sont placés *avant* ``FA`` dans la liste des parents
    (leur ordre détermine la priorité des méthodes, cf. MRO).
    """

    __slots__ = ()  # aucun état propre : tout l'état vient de DFA/NFA/GNFA

    # True pour les classes dont les transitions associent un symbole à un
    # *ensemble* d'états cibles (NFA). Sert à distinguer ce cas d'un DFA dont
    # les états eux-mêmes seraient des frozenset (ex. après minimize()) :
    # tester isinstance(target, frozenset) serait ambigu dans ce second cas.
    _nondeterministic = False

    @property
    def input_parameters(self) -> Dict[str, Any]:
        """
        Attributs publics permettant de reconstruire l'automate.

        automata-lib ne lit que ``self.__slots__`` de la classe la plus dérivée ;
        avec des sous-classes déclarant ``__slots__ = ()`` on obtiendrait un
        dictionnaire vide. On parcourt donc tout le MRO.

        Returns
        -------
        dict
            Nom d'attribut -> valeur (états, alphabet, transitions, ...).

        Complexity
        ----------
        O(|MRO| + nombre d'attributs)
        """
        params: Dict[str, Any] = {}
        for klass in type(self).__mro__:
            slots = klass.__dict__.get("__slots__", ())
            if isinstance(slots, str):
                slots = (slots,)
            for name in slots:
                if not name.startswith("_") and name not in params:
                    params[name] = getattr(self, name)
        return params