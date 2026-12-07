"""Générateurs d'objets de langage (DFA, NFA, Regex, Grammar) et oracles d'appartenance, pour les tests."""

import itertools
import random

from automata_extensions import parse_regex
from automata_extensions.fa import ExtendedDFA, ExtendedNFA
from automata_extensions.grammar import Grammar
from automata_extensions.regex import Regex


def random_dfa(rng, size=None, partial=False):
    size = size or rng.randint(1, 4)
    states = [str(i) for i in range(size)]
    return ExtendedDFA(states=set(states), input_symbols={"a", "b"},
                       transitions={s: {a: rng.choice(states) for a in "ab" if not (partial and rng.random() < 0.25)}
                                    for s in states},
                       initial_state="0", final_states={s for s in states if rng.random() < 0.4}, allow_partial=partial)


def random_nfa(rng):
    states = [str(i) for i in range(rng.randint(1, 4))]
    transitions = {}
    for s in states:
        row = {}
        for a in ("a", "b", ""):
            targets = frozenset(t for t in states if rng.random() < 0.25)
            if targets:
                row[a] = targets
        transitions[s] = row
    return ExtendedNFA(states=set(states), input_symbols={"a", "b"}, transitions=transitions, initial_state="0",
                       final_states={s for s in states if rng.random() < 0.4})


def random_regex_text(rng, depth=3):
    if depth == 0 or rng.random() < 0.25:
        return rng.choice("ab")
    op = rng.choice(["cat", "cat", "alt", "star", "opt"])
    if op in ("star", "opt"):
        return "(" + random_regex_text(rng, depth - 1) + (")*" if op == "star" else ")?")
    left, right = random_regex_text(rng, depth - 1), random_regex_text(rng, depth - 1)
    return f"({left}{right})" if op == "cat" else f"({left}|{right})"


def random_grammar(rng):
    names = ["S", "A", "B"][:rng.randint(1, 3)]
    lines = []
    for name in names:
        options = {rng.choice(["a", "b", f"a{rng.choice(names)}", f"b{rng.choice(names)}", "ε"])
                   for _ in range(rng.randint(1, 3))}
        lines.append(f"{name} -> " + " | ".join(sorted(options)))
    grammar = Grammar.from_string("\n".join(lines))
    return grammar.reverse() if rng.random() < 0.4 else grammar


def random_object(rng):
    kind = rng.choice(["dfa", "nfa", "regex", "grammar"])
    return {"dfa": lambda: random_dfa(rng), "nfa": lambda: random_nfa(rng),
            "regex": lambda: parse_regex(random_regex_text(rng)), "grammar": lambda: random_grammar(rng)}[kind]()


def member(obj, word):
    """Oracle d'appartenance **propre à chaque type** (indépendant des conversions testées)."""
    if isinstance(obj, Regex):
        node = obj
        for letter in word:
            node = node.derivative(letter)
        return node.nullable()
    if isinstance(obj, Grammar):
        return obj.generates(word)
    return all(c in obj.input_symbols for c in word) and obj.accepts_input(word)


def alphabet_of(obj):
    if isinstance(obj, Regex):
        return sorted(obj.symbols())
    if isinstance(obj, Grammar):
        return sorted(obj.terminals)
    return sorted(obj.input_symbols)


def shortlex(alphabet, max_len, min_len=0):
    for length in range(min_len, max_len + 1):
        for letters in itertools.product(alphabet, repeat=length):
            yield "".join(letters)
