"""automata_extensions : extension pédagogique de automata-lib 9.2.0.

Les classes principales s'importent directement ::

    from automata_extensions import ExtendedDFA, ExtendedNFA

Modules : ``fa`` (automates), ``regex`` (AST, dérivées, positions), ``grammar``
(grammaires régulières, arbres de dérivation), ``algebra`` (monoïdes),
``exercises`` (exercices corrigés), ``utils`` (correctifs, rendu Graphviz).
"""

from .utils.patches import patch_cached_method

# Appliqué dès l'import : corrige aussi les DFA/NFA purs d'automata-lib.
patch_cached_method()

from .fa import ExtendedDFA, ExtendedFA, ExtendedGNFA, ExtendedNFA  # noqa: E402
from .grammar import Grammar  # noqa: E402
from .regex import parse as parse_regex  # noqa: E402
from .properties import (check_empty, check_finite, check_universal, check_prefix_closed,  # noqa: E402
                         check_suffix_closed, check_star_free, check_equivalence, check_inclusion)  # noqa: E402
from .results import (EqualityResult, InclusionResult, MinimizationResult,  # noqa: E402
                      PropertyResult, Verdict)
from .traces import DeterminizationStep, DeterminizationTrace  # noqa: E402

__version__ = "0.2.0"

__all__ = ["check_empty", "check_finite", "check_universal", "check_prefix_closed", "check_suffix_closed", "check_star_free", "Verdict", "PropertyResult", "EqualityResult", "InclusionResult", "MinimizationResult", "check_equivalence", "check_inclusion", "DeterminizationStep", "DeterminizationTrace", "ExtendedFA", "ExtendedDFA", "ExtendedNFA", "ExtendedGNFA", "Grammar",
           "parse_regex", "__version__"]
