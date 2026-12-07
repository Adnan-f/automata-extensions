"""ExtendedDFA : automate fini déterministe étendu."""

from automata.fa.dfa import DFA

from .base import ExtendedFA
from .dfa_mixins.explain import ExplainMixin
from .dfa_mixins.distinction import DistinctionMixin
from .dfa_mixins.hopcroft import HopcroftMixin
from .dfa_mixins.completeness import CompletenessMixin
from .dfa_mixins.complement import ComplementMixin
from .dfa_mixins.product import ProductMixin
from .dfa_mixins.union import UnionMixin
from .dfa_mixins.difference import DifferenceMixin
from .dfa_mixins.inclusion import InclusionMixin
from .dfa_mixins.minimization import MinimizationMixin
from .dfa_mixins.isomorphism import IsomorphismMixin
from .dfa_mixins.execution import ExecutionMixin
from .dfa_mixins.from_regex import FromRegexMixin
from .dfa_mixins.prefix import PrefixMixin
from .dfa_mixins.residual import ResidualMixin
from .dfa_mixins.syntactic_monoid import SyntacticMonoidMixin


class ExtendedDFA(
    ExplainMixin,
    DistinctionMixin,
    HopcroftMixin,
    SyntacticMonoidMixin,
    ResidualMixin,
    ExecutionMixin,
    FromRegexMixin,
    PrefixMixin,
    IsomorphismMixin,
    MinimizationMixin,
    InclusionMixin,
    DifferenceMixin,
    UnionMixin,
    ProductMixin,
    ComplementMixin,
    CompletenessMixin,
    ExtendedFA,
    DFA,
):
    """DFA d'automata-lib enrichi par les mixins de ``ExtendedFA``."""

    __slots__ = ()
