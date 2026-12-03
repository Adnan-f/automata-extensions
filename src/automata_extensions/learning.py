"""Apprentissage actif d'automates : l'algorithme **L*** d'Angluin.

L'apprenant ne connaît pas le langage ``L`` mais peut poser deux types de questions à un
« enseignant » : une question d'**appartenance** (« ce mot est-il dans L ? ») et une question
d'**équivalence** (« cet automate reconnaît-il L ? », qui renvoie un contre-exemple s'il se
trompe). L* trouve le DFA **minimal** de ``L`` avec un nombre polynomial de questions.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, Iterable, Optional, Tuple

from .fa.dfa import ExtendedDFA


@dataclass(frozen=True)
class LearningResult:
    """Résultat d'un apprentissage : le DFA et les statistiques de questions."""

    dfa: ExtendedDFA
    membership_queries: int
    equivalence_queries: int
    table_size: Tuple[int, int]            # (nombre de lignes S, nombre de colonnes E)


def learn_dfa(alphabet: Iterable[str],
              membership: Callable[[str], bool],
              equivalence: Callable[[ExtendedDFA], Optional[str]]) -> LearningResult:
    """
    Apprend le DFA minimal d'un langage régulier par l'algorithme L* d'Angluin.

    Tableau d'observation : lignes ``S`` (préfixes), colonnes ``E`` (suffixes distinguants),
    cellule ``(s, e) = [s·e ∈ L]``. On le rend *clos* (chaque ``s·a`` a la ligne d'un ``s'``
    de ``S``) et *cohérent* (deux lignes égales restent égales après un même symbole) ; on en
    tire un DFA hypothèse, puis on pose une question d'équivalence. Un contre-exemple ajoute
    tous ses préfixes à ``S``.

    Parameters
    ----------
    alphabet : iterable of str
        Symboles du langage.
    membership : callable
        ``membership(w)`` : le mot ``w`` est-il dans le langage ?
    equivalence : callable
        ``equivalence(dfa)`` renvoie un mot sur lequel ``dfa`` se trompe, ou ``None``.

    Returns
    -------
    LearningResult
        Le DFA (complet, minimal, états ``q0, q1, ...``) et les nombres de questions.

    Complexity
    ----------
    O(|Sigma| * n^2 * m) questions d'appartenance pour n états et un contre-exemple de
    longueur m.

    References
    ----------
    Angluin, « Learning Regular Sets from Queries and Counterexamples » (1987).
    """
    symbols = sorted(alphabet)
    cache: Dict[str, bool] = {}

    def member(word: str) -> bool:
        if word not in cache:
            cache[word] = bool(membership(word))
        return cache[word]

    prefixes, suffixes = [""], [""]
    equivalence_queries = 0

    def row(word: str) -> Tuple[bool, ...]:
        return tuple(member(word + e) for e in suffixes)

    while True:
        changed = True
        while changed:                                           # rendre le tableau clos et cohérent
            changed = False
            known = {row(s) for s in prefixes}
            for s in list(prefixes):
                for a in symbols:
                    if s + a not in prefixes and row(s + a) not in known:
                        prefixes.append(s + a)
                        known.add(row(s + a))
                        changed = True
            if changed:
                continue
            for i, s1 in enumerate(prefixes):
                for s2 in prefixes[i + 1:]:
                    if row(s1) != row(s2):
                        continue
                    for a in symbols:
                        if row(s1 + a) != row(s2 + a):
                            column = next(e for e in suffixes if member(s1 + a + e) != member(s2 + a + e))
                            suffixes.append(a + column)
                            changed = True
                            break
                    if changed:
                        break
                if changed:
                    break

        names: Dict[Tuple[bool, ...], str] = {}
        for s in prefixes:
            names.setdefault(row(s), f"q{len(names)}")
        transitions = {}
        for s in prefixes:
            name = names[row(s)]
            if name not in transitions:
                transitions[name] = {a: names[row(s + a)] for a in symbols}
        hypothesis = ExtendedDFA(
            states=frozenset(names.values()), input_symbols=frozenset(symbols), transitions=transitions,
            initial_state=names[row("")],
            final_states=frozenset(names[row(s)] for s in prefixes if member(s)))

        equivalence_queries += 1
        counterexample = equivalence(hypothesis)
        if counterexample is None:
            return LearningResult(hypothesis, len(cache), equivalence_queries,
                                  (len(prefixes), len(suffixes)))
        for end in range(len(counterexample) + 1):               # contre-exemple et ses préfixes
            if counterexample[:end] not in prefixes:
                prefixes.append(counterexample[:end])


def learn_from_automaton(target) -> LearningResult:
    """
    Fait apprendre à L* le langage d'un automate (DFA ou NFA) connu : l'enseignant répond aux
    questions d'appartenance par ``accepts_input`` et d'équivalence par ``distinguishing_word``
    (le plus court mot distinguant l'hypothèse de la cible).

    Complexity
    ----------
    Celle de ``learn_dfa``, plus un ``distinguishing_word`` par question d'équivalence.
    """
    from .fa.fa_mixins.counterexample import _as_dfa

    alphabet = _as_dfa(target).input_symbols
    return learn_dfa(alphabet, target.accepts_input, lambda hypothesis: hypothesis.distinguishing_word(target))
