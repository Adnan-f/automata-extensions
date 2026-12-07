"""Vérification de propriétés de langages, avec témoin et preuve (voir ``results``)."""

from __future__ import annotations

from collections import deque
from typing import Optional, Tuple

from .fa.fa_mixins.counterexample import _as_dfa, _extend_alphabet
from .results import EqualityResult, InclusionResult, PropertyResult


def _accepts(dfa, word: str) -> bool:
    """Acceptation tolérante : un symbole inconnu de l'alphabet fait rejeter le mot."""
    return all(symbol in dfa.input_symbols for symbol in word) and dfa.accepts_input(word)


def check_equivalence(left, right) -> EqualityResult:
    """
    Les langages de ``left`` et ``right`` sont-ils égaux ? Chacun peut être un DFA, un NFA, un ``Regex``
    ou une ``Grammar`` régulière (de types différents si l'on veut). Les alphabets peuvent différer.

    Si la réponse est non, ``witness`` est le plus court mot (puis le plus petit alphabétiquement) que
    l'un des deux langages contient et pas l'autre, et ``accepted_by`` dit lequel.

    Raises
    ------
    ValueError
        Si une grammaire n'est pas régulière.
    TypeError
        Si un argument n'est pas un DFA, NFA, Regex ou Grammar.

    Complexity
    ----------
    O(n1 * n2 * |Sigma|) pour deux DFA de n1 et n2 états (plus la déterminisation éventuelle).

    Examples
    --------
    >>> check_equivalence(parse_regex("(a|b)*a"), parse_regex("(a|b)*")).witness
    ''
    """
    a, b = _as_dfa(left), _as_dfa(right)
    word = a.distinguishing_word(b)
    if word is None:
        proof = (f"Les deux langages sont égaux : le produit synchronisé des automates déterministes "
                 f"({len(a.states)} et {len(b.states)} états) n'atteint aucun couple d'états de finalités "
                 "différentes.")
        return EqualityResult("Les deux langages sont-ils égaux ?", True, None, proof, None)
    side = "left" if _accepts(a, word) else "right"
    owner, other = ("le premier", "le second") if side == "left" else ("le second", "le premier")
    shown = "le mot vide" if word == "" else f"le mot « {word} »"
    proof = f"{shown[0].upper() + shown[1:]} est accepté par {owner} langage mais pas par {other}."
    return EqualityResult("Les deux langages sont-ils égaux ?", False, word, proof, side)


def check_inclusion(left, right) -> InclusionResult:
    """
    ``L(left) ⊆ L(right)`` ? Mêmes types d'arguments que ``check_equivalence``.

    Si la réponse est non, ``witness`` est un plus court mot de ``L(left) \\ L(right)``.

    Complexity
    ----------
    O(n1 * n2 * |Sigma|)

    Examples
    --------
    >>> check_inclusion(parse_regex("a+"), parse_regex("aa+")).witness
    'a'
    """
    a, b = _as_dfa(left), _as_dfa(right)
    alphabet = frozenset(a.input_symbols) | frozenset(b.input_symbols)
    ea, eb = _extend_alphabet(a, alphabet), _extend_alphabet(b, alphabet)
    difference = ea.product(eb, is_final=lambda s1, s2: s1 in ea.final_states and s2 not in eb.final_states)
    word = difference.shortest_word()
    if word is None:
        proof = ("Tout mot du premier langage est dans le second : la différence L1 \\ L2 est vide "
                 f"(produit de {len(ea.states)} et {len(eb.states)} états complétés).")
        return InclusionResult("Le premier langage est-il inclus dans le second ?", True, None, proof)
    shown = "Le mot vide" if word == "" else f"Le mot « {word} »"
    proof = f"{shown} est dans le premier langage mais pas dans le second."
    return InclusionResult("Le premier langage est-il inclus dans le second ?", False, word, proof)


# ======================================================================================================
# Propriétés d'un langage : chaque fonction renvoie un PropertyResult (result, witness, proof).
# Le langage peut être donné par un DFA, un NFA, un Regex ou une Grammar régulière.
# ======================================================================================================


def _word(word: str) -> str:
    return "le mot vide" if word == "" else f"le mot « {word} »"


def _run_from(dfa, state, word: str):
    for symbol in word:
        state = dfa.transitions[state][symbol]
    return state


def _shortest_completion(dfa, state) -> Optional[str]:
    """Plus court suffixe qui mène de ``state`` à un état final (``None`` s'il n'y en a pas)."""
    parent = {state: None}
    queue = deque([state])
    while queue:
        node = queue.popleft()
        if node in dfa.final_states:
            word = []
            while parent[node] is not None:
                node, symbol = parent[node]
                word.append(symbol)
            return "".join(reversed(word))
        for symbol in sorted(dfa.transitions.get(node, {})):
            child = dfa.transitions[node][symbol]
            if child not in parent:
                parent[child] = (node, symbol)
                queue.append(child)
    return None


def check_empty(language) -> PropertyResult:
    """
    Le langage est-il vide ? Si non, ``witness`` est un plus court mot accepté (puis le plus petit
    alphabétiquement).

    Complexity
    ----------
    O(|Q| * |Sigma|) après déterminisation éventuelle.

    Examples
    --------
    >>> check_empty(parse_regex("ab")).witness
    'ab'
    """
    question = "Le langage est-il vide ?"
    word = _as_dfa(language).shortest_word()
    if word is None:
        return PropertyResult(question, True, None,
                              "Aucun état final n'est accessible depuis l'état initial : aucun mot n'est accepté.")
    return PropertyResult(question, False, word,
                          f"{_word(word).capitalize()} est accepté : il mène de l'état initial à un état final.")


def check_finite(language) -> PropertyResult:
    """
    Le langage est-il fini ?

    Si oui, la preuve donne le nombre de mots et la longueur maximale. Si non, ``witness`` est le plus
    court mot accepté d'au moins ``n`` lettres (``n`` = nombre d'états du DFA élagué) : il passe deux
    fois par un même état, et la boucle ainsi trouvée se répète à l'infini.

    Complexity
    ----------
    O(|Q| * |Sigma|) pour le test ; O(|Q|^2 * |Sigma|) pour le témoin.

    Examples
    --------
    >>> check_finite(parse_regex("a*")).witness
    'a'
    """
    question = "Le langage est-il fini ?"
    dfa = _as_dfa(language).trim()
    if dfa.is_empty():
        return PropertyResult(question, True, None, "Le langage est vide : il est fini (0 mot).")
    n, symbols = len(dfa.states), sorted(dfa.input_symbols)
    if not dfa.has_cycle():
        counts = [{s: 1 if s in dfa.final_states else 0 for s in dfa.states}]
        for _ in range(n):
            previous = counts[-1]
            counts.append({s: sum(previous[dfa.transitions[s][a]] for a in symbols if a in dfa.transitions[s])
                           for s in dfa.states})
        per_length = [level[dfa.initial_state] for level in counts]
        longest = max(length for length, count in enumerate(per_length) if count)
        proof = (f"Le DFA élagué ({n} états) n'a aucun cycle : tout mot accepté a moins de {n} lettres. "
                 f"Le langage contient {sum(per_length)} mots, de longueur au plus {longest}.")
        return PropertyResult(question, True, None, proof)
    start = (dfa.initial_state, 0)
    parent = {start: None}
    queue = deque([start])
    while True:                                           # plus court mot accepté d'au moins n lettres
        node = queue.popleft()
        state, length = node
        if state in dfa.final_states and length == n:
            letters = []
            while parent[node] is not None:
                node, symbol = parent[node]
                letters.append(symbol)
            word = "".join(reversed(letters))
            break
        for symbol in symbols:
            if symbol in dfa.transitions[state]:
                child = (dfa.transitions[state][symbol], min(length + 1, n))
                if child not in parent:
                    parent[child] = (node, symbol)
                    queue.append(child)
    seen, state = {dfa.initial_state: 0}, dfa.initial_state
    for position, symbol in enumerate(word, start=1):
        state = dfa.transitions[state][symbol]
        if state in seen:
            start_loop = seen[state]
            x, y, z = word[:start_loop], word[start_loop:position], word[position:]
            break
        seen[state] = position
    proof = (f"{_word(word).capitalize()} est accepté et a {len(word)} lettres, au moins autant que d'états "
             f"({n}) : il repasse par un même état. Avec x = « {x} », y = « {y} », z = « {z} », tous les mots "
             "x yᵏ z sont acceptés : le langage est infini.")
    return PropertyResult(question, False, word, proof)


def check_universal(language) -> PropertyResult:
    """
    Le langage est-il Σ* tout entier (Σ = alphabet de l'objet) ? Si non, ``witness`` est un plus court mot
    rejeté (puis le plus petit alphabétiquement).

    Complexity
    ----------
    O(|Q| * |Sigma|) après déterminisation éventuelle.

    Examples
    --------
    >>> check_universal(parse_regex("(a|b)*a")).witness
    ''
    """
    question = "Le langage est-il universel ?"
    dfa = _as_dfa(language)
    word = dfa.complement().shortest_word()
    if word is None:
        alphabet = "{" + ", ".join(sorted(dfa.input_symbols)) + "}"
        return PropertyResult(question, True, None,
                              f"Tous les états accessibles du DFA complété sont finaux : tout mot sur {alphabet} "
                              "est accepté.")
    return PropertyResult(question, False, word, f"{_word(word).capitalize()} n'est pas accepté.")


def check_prefix_closed(language) -> PropertyResult:
    """
    Le langage est-il clos par préfixe (tout préfixe d'un mot du langage est dans le langage) ? Si non,
    ``witness`` est un plus court mot **hors du langage** qui est préfixe d'un mot du langage (le langage
    vide est clos, par vacuité).

    Complexity
    ----------
    O(|Q|^2 * |Sigma|)

    Examples
    --------
    >>> check_prefix_closed(parse_regex("()|ab")).witness
    'a'
    """
    question = "Le langage est-il clos par préfixe ?"
    dfa = _as_dfa(language).trim()
    if dfa.is_empty():
        return PropertyResult(question, True, None, "Le langage est vide : la propriété est vraie par vacuité.")
    params = dict(dfa.input_parameters)
    params["final_states"] = frozenset(dfa.states)
    prefixes = dfa.__class__(**params)                    # tous les états sont utiles : ses mots sont les préfixes
    word = prefixes.difference(dfa).shortest_word()
    if word is None:
        return PropertyResult(question, True, None,
                              "Tout état de l'automate élagué est final : tout préfixe d'un mot du langage "
                              "appartient au langage.")
    completion = _shortest_completion(dfa, _run_from(dfa, dfa.initial_state, word))
    proof = (f"{_word(word).capitalize()} n'est pas dans le langage, mais c'est un préfixe de « {word + completion} »"
             " qui, lui, y est.")
    return PropertyResult(question, False, word, proof)


def check_suffix_closed(language) -> PropertyResult:
    """
    Le langage est-il clos par suffixe ? Si non, ``witness`` est un plus court mot **hors du langage** qui est
    suffixe d'un mot du langage (obtenu par le miroir : c'est le contre-exemple de ``check_prefix_closed`` du
    langage miroir, retourné).

    Complexity
    ----------
    O(2^|Q|) dans le pire cas (déterminisation du miroir).

    Examples
    --------
    >>> check_suffix_closed(parse_regex("()|ab")).witness
    'b'
    """
    question = "Le langage est-il clos par suffixe ?"
    dfa = _as_dfa(language)
    inner = check_prefix_closed(dfa.reverse())
    if inner.result:
        reason = ("Le langage est vide : la propriété est vraie par vacuité." if dfa.is_empty() else
                  "Le miroir du langage est clos par préfixe : tout suffixe d'un mot du langage appartient "
                  "au langage.")
        return PropertyResult(question, True, None, reason)
    word = inner.witness[::-1]
    complete = dfa.complete()
    parent = {complete.initial_state: None}               # plus court mot x tel que x·word soit accepté
    queue = deque([complete.initial_state])
    while queue:
        node = queue.popleft()
        if _run_from(complete, node, word) in complete.final_states:
            letters = []
            while parent[node] is not None:
                node, symbol = parent[node]
                letters.append(symbol)
            prefix = "".join(reversed(letters))
            break
        for symbol in sorted(complete.input_symbols):
            child = complete.transitions[node][symbol]
            if child not in parent:
                parent[child] = (node, symbol)
                queue.append(child)
    proof = (f"{_word(word).capitalize()} n'est pas dans le langage, mais c'est un suffixe de « {prefix + word} » "
             "qui, lui, y est.")
    return PropertyResult(question, False, word, proof)


def _has_nontrivial_cycle(transformation: Tuple[int, ...]) -> Optional[Tuple[int, int]]:
    """``(état, longueur)`` d'un cycle de longueur au moins 2 de la fonction ``transformation``, sinon ``None``."""
    n = len(transformation)
    for start in range(n):
        node = start
        for _ in range(n):                                # n pas suffisent pour entrer dans un cycle
            node = transformation[node]
        length, walker = 1, transformation[node]
        while walker != node:
            walker = transformation[walker]
            length += 1
        if length >= 2:
            return node, length
    return None


def check_star_free(language) -> PropertyResult:
    """
    Le langage est-il *sans étoile* (exprimable avec union, concaténation et complément, sans étoile de
    Kleene) ? Théorème de Schützenberger : ssi le monoïde syntaxique est apériodique.

    On parcourt (en largeur, lettres dans l'ordre) les transformations d'états engendrées par les mots dans le
    DFA minimal complet. Si l'une a un **cycle de longueur au moins 2**, ``witness`` est le plus court mot qui
    la produit : ses puissances ne stationnent jamais (``wⁿ ≠ wⁿ⁺¹``), donc le monoïde n'est pas apériodique.

    Complexity
    ----------
    O(|M| * |Q| * |Sigma|) où |M| est la taille du monoïde de transitions (au plus |Q|^|Q|).

    Examples
    --------
    >>> check_star_free(parse_regex("(aa)*")).witness
    'a'
    """
    question = "Le langage est-il sans étoile ?"
    dfa = _as_dfa(language).residual_automaton()
    order = sorted(dfa.states, key=lambda s: int(s[1:]))   # q0, q1, ... (noms canoniques)
    index = {state: i for i, state in enumerate(order)}
    symbols = sorted(dfa.input_symbols)
    step = {a: tuple(index[dfa.transitions[state][a]] for state in order) for a in symbols}
    identity = tuple(range(len(order)))
    seen = {identity: ""}
    queue = deque([identity])
    while queue:
        element = queue.popleft()
        cycle = _has_nontrivial_cycle(element)
        if cycle is not None:
            word = seen[element]
            state, length = cycle
            proof = (f"Le mot « {word} » agit sur les états du DFA minimal avec un cycle de longueur {length} "
                     f"(autour de l'état q{state}) : wⁿ ≠ wⁿ⁺¹ pour tout n. Le monoïde syntaxique n'est donc pas "
                     "apériodique : d'après Schützenberger, le langage n'est pas sans étoile.")
            return PropertyResult(question, False, word, proof)
        for symbol in symbols:
            image = tuple(step[symbol][i] for i in element)
            if image not in seen:
                seen[image] = seen[element] + symbol
                queue.append(image)
    proof = (f"Le monoïde syntaxique ({len(seen)} éléments, DFA minimal de {len(order)} états) est apériodique : "
             "aucune transformation n'a de cycle de longueur au moins 2. D'après Schützenberger, le langage est "
             "sans étoile.")
    return PropertyResult(question, True, None, proof)
