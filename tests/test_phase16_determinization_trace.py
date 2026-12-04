"""determinize_trace : trace fidèle, ordre reproductible, et determinize() inchangé (oracle = ancien algorithme)."""

import dataclasses
import itertools
import json
import random

import pytest

import automata_extensions
from automata_extensions import DeterminizationStep, DeterminizationTrace
from automata_extensions.fa import ExtendedNFA


def random_nfa(rng, size, epsilon=True, partial=True, alphabet="ab"):
    states = [str(i) for i in range(size)]
    transitions = {}
    for s in states:
        row = {}
        for a in list(alphabet) + ([""] if epsilon else []):
            targets = frozenset(t for t in states if rng.random() < (0.3 if partial else 0.5))
            if targets:
                row[a] = targets
        transitions[s] = row
    return ExtendedNFA(states=set(states), input_symbols=set(alphabet), transitions=transitions,
                       initial_state="0", final_states={s for s in states if rng.random() < 0.4})


def reference_determinize(nfa):
    """ORACLE : l'algorithme livré à la phase 4 (suppression des ε puis sous-ensembles), copié tel quel."""
    from automata_extensions.fa.dfa import ExtendedDFA
    has_epsilon = any("" in row for row in nfa.transitions.values())
    start = frozenset(nfa.epsilon_closure(nfa.initial_state)) if has_epsilon else frozenset({nfa.initial_state})
    source = nfa.remove_epsilon_transitions() if has_epsilon else nfa
    finals = source._final_states_set()
    transitions, states, queue, head = {}, {start}, [start], 0
    while head < len(queue):
        current = queue[head]
        head += 1
        row = {}
        for symbol in source.input_symbols:
            target = set()
            for q in current:
                target |= set(source.transitions.get(q, {}).get(symbol, ()))
            target = frozenset(target)
            row[symbol] = target
            if target not in states:
                states.add(target)
                queue.append(target)
        transitions[current] = row
    return ExtendedDFA(states=frozenset(states), input_symbols=frozenset(source.input_symbols),
                       transitions=transitions, initial_state=start,
                       final_states=frozenset(s for s in states if s & finals), allow_partial=True)


def closure(nfa, states):
    """Oracle indépendant de la fermeture ε (point fixe naïf)."""
    result = set(states)
    changed = True
    while changed:
        changed = False
        for q in list(result):
            for t in nfa.transitions.get(q, {}).get("", ()):
                if t not in result:
                    result.add(t)
                    changed = True
    return frozenset(result)


def shortlex(alphabet, max_len):
    for length in range(max_len + 1):
        for letters in itertools.product(sorted(alphabet), repeat=length):
            yield "".join(letters)


@pytest.mark.parametrize("seed", range(80))
def test_dfa_is_identical_to_the_original_algorithm(seed):
    rng = random.Random(seed)
    nfa = random_nfa(rng, rng.randint(1, 5), epsilon=bool(seed % 2), partial=bool(seed % 3))
    trace, old = nfa.determinize_trace(), reference_determinize(nfa)
    assert trace.dfa.states == old.states and trace.dfa.initial_state == old.initial_state
    assert trace.dfa.final_states == old.final_states
    assert dict(trace.dfa.transitions) == dict(old.transitions)
    assert nfa.determinize().transitions == old.transitions          # determinize() = projection de la trace
    assert nfa.to_dfa().states == old.states
    for word in shortlex("ab", 6):                                   # et le langage est celui du NFA
        assert trace.dfa.accepts_input(word) == nfa.accepts_input(word), word


@pytest.mark.parametrize("seed", range(60))
def test_every_step_is_recomputed_independently(seed):
    rng = random.Random(500 + seed)
    nfa = random_nfa(rng, rng.randint(1, 5), epsilon=bool(seed % 2))
    trace = nfa.determinize_trace()
    assert trace.start == closure(nfa, {nfa.initial_state}) and trace.subsets[0] == trace.start
    assert len(trace.steps) == len(trace.subsets) * len(trace.alphabet) and trace.alphabet == tuple(sorted(nfa.input_symbols))
    discovered = [trace.start]
    for step in trace.steps:
        moved = frozenset(t for q in step.subset for t in nfa.transitions.get(q, {}).get(step.symbol, ()))
        assert step.moved == moved and step.target == closure(nfa, moved)
        assert step.subset == trace.subsets[step.index]
        assert step.is_new == (step.target not in discovered)
        if step.is_new:
            discovered.append(step.target)
    assert tuple(discovered) == trace.subsets                         # ordre de découverte = ordre des étapes
    assert trace.final_subsets == frozenset(s for s in trace.subsets if s & nfa.final_states)
    for step in trace.steps:                                          # la trace décrit exactement les transitions du DFA
        assert trace.dfa.transitions[step.subset][step.symbol] == step.target
    assert [s.index for s in trace.steps] == sorted(s.index for s in trace.steps)


def test_known_example_and_text(n):
    trace = n.determinize_trace()
    assert trace.start == frozenset({"p", "r"}) and len(trace.subsets) == 4
    assert frozenset() in trace.subsets and trace.name(frozenset()) == "S2"
    text = str(trace)
    assert text.splitlines()[1] == "départ : ε-fermeture({p}) = {p,r}"
    assert "S0 = {p,r}  [final]" in text and "(nouveau)" in text and "S2 = {}" in text
    assert trace.table()[0] == ("S0 = {p,r}", "a", "{p,q,r}", "{p,q,r}")


@pytest.mark.parametrize("seed", range(30))
def test_to_dict_is_json_serialisable_and_faithful(seed):
    rng = random.Random(900 + seed)
    nfa = random_nfa(rng, rng.randint(1, 5))
    trace = nfa.determinize_trace()
    data = trace.to_dict()
    assert json.loads(json.dumps(data)) == data                      # aller-retour JSON sans perte
    assert data["alphabet"] == list(trace.alphabet) and len(data["steps"]) == len(trace.steps)
    assert [s["name"] for s in data["subsets"]] == [f"S{i}" for i in range(len(trace.subsets))]
    by_name = {s["name"]: s["states"] for s in data["subsets"]}
    for step in data["steps"]:
        assert step["target"] == by_name[data["transitions"][f"S{step['index']}"][step["symbol"]]]


@pytest.mark.parametrize("seed", range(20))
def test_order_does_not_depend_on_the_hash_seed(seed):
    nfa = random_nfa(random.Random(seed), 4)
    assert str(nfa.determinize_trace()) == str(nfa.determinize_trace())
    assert nfa.determinize_trace().to_dict() == nfa.determinize_trace().to_dict()


def test_trace_objects_are_immutable_and_the_nfa_is_not_modified(n):
    before = n.input_parameters
    trace = n.determinize_trace()
    assert n.input_parameters == before
    with pytest.raises(dataclasses.FrozenInstanceError):
        trace.start = frozenset()
    with pytest.raises(dataclasses.FrozenInstanceError):
        trace.steps[0].symbol = "z"
    assert isinstance(trace, DeterminizationTrace) and isinstance(trace.steps[0], DeterminizationStep)


def test_public_exports_and_empty_alphabet_corner_cases():
    assert {"DeterminizationTrace", "DeterminizationStep"} <= set(automata_extensions.__all__)
    only_start = ExtendedNFA(states={"q"}, input_symbols=set(), transitions={"q": {}}, initial_state="q",
                             final_states={"q"})
    trace = only_start.determinize_trace()
    assert trace.steps == () and trace.subsets == (frozenset({"q"}),) and trace.dfa.accepts_input("")
    no_final = ExtendedNFA(states={"p", "q"}, input_symbols={"a"}, transitions={"p": {"a": frozenset({"q"})}, "q": {}},
                           initial_state="p", final_states=set())
    assert no_final.determinize_trace().final_subsets == frozenset()


@pytest.mark.parametrize("seed", range(30))
def test_to_dict_final_subsets_match_the_nfa_finals(seed):
    rng = random.Random(1300 + seed)
    nfa = random_nfa(rng, rng.randint(1, 5))
    trace = nfa.determinize_trace()
    expected = [f"S{i}" for i, subset in enumerate(trace.subsets) if subset & nfa.final_states]
    assert trace.to_dict()["final_subsets"] == expected
    for i, subset in enumerate(trace.subsets):                         # et __str__ marque exactement ces sous-ensembles
        marked = f"S{i} = " in str(trace) and f"S{i} = {{{','.join(sorted(subset))}}}  [final]" in str(trace)
        assert marked == bool(subset & nfa.final_states)


def test_alphabet_order_is_sorted_even_with_many_symbols():
    symbols = "fdbeca"
    nfa = ExtendedNFA(states={"s", "t"}, input_symbols=set(symbols),
                      transitions={"s": {c: frozenset({"t"}) for c in symbols}, "t": {}},
                      initial_state="s", final_states={"t"})
    trace = nfa.determinize_trace()
    assert trace.alphabet == tuple("abcdef")
    assert [s.symbol for s in trace.steps[:6]] == list("abcdef")       # les étapes suivent l'ordre alphabétique


def test_trace_text_is_identical_across_processes_with_different_hash_seeds():
    import os
    import subprocess
    import sys
    program = (
        "from automata_extensions.fa import ExtendedNFA\n"
        "s = 'fdbeca'\n"
        "n = ExtendedNFA(states={'s','t','u'}, input_symbols=set(s),\n"
        "    transitions={'s': {c: frozenset({'t','u'}) for c in s}, 't': {'a': frozenset({'u'}), '': frozenset({'s'})}, 'u': {}},\n"
        "    initial_state='s', final_states={'u'})\n"
        "print(n.determinize_trace())\n")
    outputs = set()
    for seed in ("0", "1", "2", "3"):
        result = subprocess.run([sys.executable, "-c", program], capture_output=True, text=True,
                                env={**os.environ, "PYTHONHASHSEED": seed}, check=True)
        outputs.add(result.stdout)
    assert len(outputs) == 1
