"""Démonstration HTML autonome : d'une expression régulière, d'une grammaire ou d'un automate au DFA minimal.

La page produite est **un seul fichier** : aucune dépendance externe, aucun serveur, aucun script dans la page
elle-même. Chaque automate est animé par ``animate`` (une page autonome, encapsulée dans une ``<iframe srcdoc>``).

Ligne de commande ::

    python -m automata_extensions.demo "(a|b)*abb" --word abb --other "(a|b)*ab" --out demo.html
"""

from __future__ import annotations

import argparse
import html
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, List, Optional, Sequence

from .utils.ordering import natural_key, sort_states, state_label

__all__ = ["build_demo", "main"]

_CSS = """
:root { --bg:#ffffff; --fg:#1b1f24; --muted:#59636e; --line:#d0d7de; --card:#f6f8fa; --accent:#0969da; }
@media (prefers-color-scheme: dark) {
  :root { --bg:#0d1117; --fg:#e6edf3; --muted:#9198a1; --line:#30363d; --card:#161b22; --accent:#4493f8; }
}
* { box-sizing: border-box; }
body { margin:0; background:var(--bg); color:var(--fg); font:16px/1.55 system-ui, sans-serif; }
header, main, footer { max-width: 62rem; margin: 0 auto; padding: 0 1.2rem; }
header { padding-top: 1.6rem; }
h1 { margin: 0 0 .3rem; font-size: 1.7rem; }
h2 { margin-top: 2.2rem; padding-top: .6rem; border-top: 1px solid var(--line); font-size: 1.25rem; }
nav { margin:.8rem 0 0; font-size:.92rem; }
nav a { display:inline-block; margin:0 1rem .3rem 0; color: var(--accent); text-decoration: none; }
.lead, .note { color: var(--muted); }
pre { margin:.6rem 0; padding:.8rem 1rem; overflow:auto; background:var(--card); border:1px solid var(--line);
      border-radius:6px; font-size:.88rem; }
table { border-collapse: collapse; margin:.6rem 0; font-size:.9rem; }
th, td { border:1px solid var(--line); padding:.25rem .6rem; text-align:left; }
th { background: var(--card); }
iframe { width:100%; border:1px solid var(--line); border-radius:6px; background:#fff; }
.ok { color:#1a7f37; font-weight:600; } .ko { color:#cf222e; font-weight:600; }
footer { padding: 2rem 1.2rem 3rem; color: var(--muted); font-size:.85rem; }
"""


def _esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def _set(states) -> str:
    return "{" + ",".join(sorted((state_label(s) for s in states), key=natural_key)) + "}"


def _automaton_text(fa) -> str:
    """Description textuelle **reproductible** d'un automate (états triés, libellés stables)."""
    lines = [f"États : {', '.join(state_label(s) for s in sort_states(fa.states))}",
             f"Alphabet : {', '.join(sorted(fa.input_symbols))}",
             f"État initial : {state_label(fa.initial_state)}",
             f"États finaux : {', '.join(state_label(s) for s in sort_states(fa.final_states))}",
             "Transitions :"]
    rows = []
    for source, row in fa.transitions.items():
        for symbol, target in row.items():
            for destination in (target if fa._nondeterministic else {target}):
                rows.append((source, symbol, destination))
    rows.sort(key=lambda r: (natural_key(state_label(r[0])), r[1], natural_key(state_label(r[2]))))
    lines += [f"  {state_label(s)} --{'ε' if a == '' else a}--> {state_label(t)}" for s, a, t in rows]
    return "\n".join(lines)


def _table(headers: Sequence[str], rows: Sequence[Sequence[Any]]) -> str:
    head = "".join(f"<th>{_esc(h)}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{_esc(c)}</td>" for c in row) + "</tr>" for row in rows)
    return f"<table><tr>{head}</tr>{body}</table>"


def _renamed(fa, names):
    """Copie de ``fa`` dont chaque état ``s`` est renommé ``names[s]`` (le reste est inchangé)."""
    transitions = {names[s]: {a: (frozenset(names[x] for x in t) if fa._nondeterministic else names[t])
                              for a, t in row.items()} for s, row in fa.transitions.items()}
    params = dict(fa.input_parameters)
    params.update(states=frozenset(names.values()), transitions=transitions, initial_state=names[fa.initial_state])
    if "final_states" in params:
        params["final_states"] = frozenset(names[s] for s in fa.final_states)
    return fa.__class__(**params)


def _readable(fa):
    """Automate équivalent dont les états sont des chaînes courtes et stables (ni ``frozenset`` ni entiers)."""
    if all(isinstance(s, str) for s in fa.states):
        return fa
    names = {s: state_label(s) for s in fa.states}
    if len(set(names.values())) != len(names):
        names = {s: f"s{i}" for i, s in enumerate(sort_states(fa.states))}
    return _renamed(fa, names)


def _frame(title: str, automaton, word: str) -> str:
    page = automaton.animate(word)
    height = 440 if len(automaton.states) <= 6 else 580
    return f'<iframe title="{_esc(title)}" style="height:{height}px" srcdoc="{_esc(page)}"></iframe>'


@dataclass(frozen=True)
class _Source:
    kind: str                # "regex", "grammar" ou "automaton"
    text: str                # description lisible de la source
    start: Any               # automate de départ (Thompson, NFA de la grammaire, ou l'automate donné)
    original: Any            # objet à passer à check_equivalence
    regex: Any = None
    grammar: Any = None


def _prepare(source) -> _Source:
    from automata.fa.gnfa import GNFA

    from .fa.fa_mixins.counterexample import _coerce
    from .fa.nfa import ExtendedNFA
    from .grammar import Grammar
    from .regex.ast import Regex
    from .regex.parser import parse

    if isinstance(source, str):
        tree = parse(source)
        return _Source("regex", f"Expression régulière : {source}", ExtendedNFA.from_regex(tree), tree, regex=tree)
    if isinstance(source, Regex):
        return _Source("regex", f"Expression régulière : {source}", ExtendedNFA.from_regex(source), source,
                       regex=source)
    if isinstance(source, Grammar):
        return _Source("grammar", "Grammaire :\n" + str(source), source.to_nfa(), source, grammar=source)
    start = _coerce(source)
    if isinstance(start, GNFA):
        raise TypeError("la démonstration n'est pas définie pour un GNFA")
    return _Source("automaton", "Automate :\n" + _automaton_text(start), start, start)


def build_demo(source, *, word: Optional[str] = None, other=None, title: Optional[str] = None, path=None) -> str:
    """
    Page HTML **autonome** qui déroule : source, NFA, déterminisation (trace), DFA minimal, dérivations,
    trace de lecture d'un mot et comparaison avec un autre langage (contre-exemple).

    Parameters
    ----------
    source : str, Regex, Grammar, DFA or NFA
        Le langage de départ. Une chaîne est lue comme une expression régulière ; une grammaire doit être
        régulière.
    word : str, optional
        Mot dont on montre la lecture (par défaut : le plus court mot accepté, sinon le mot vide).
    other : str, Regex, Grammar, DFA or NFA, optional
        Second langage à comparer : la page montre le verdict et un mot contre-exemple. Sans ``other``, on
        vérifie que le DFA minimal reconnaît bien le langage de départ.
    title : str, optional
        Titre de la page.
    path : str or Path, optional
        Si donné, la page est aussi écrite dans ce fichier (UTF-8).

    Returns
    -------
    str
        Le document HTML complet. Tout texte provenant de la source est échappé.

    Raises
    ------
    ValueError
        Expression invalide, grammaire non régulière, ou mot contenant un symbole hors de l'alphabet.
    TypeError
        Type de source non supporté (dont GNFA).

    Complexity
    ----------
    Dominée par la déterminisation : O(2^|Q| * |Sigma|) dans le pire cas.

    Examples
    --------
    >>> page = build_demo("(a|b)*abb", word="abb")
    >>> page.startswith("<!DOCTYPE html>")
    True
    """
    from .properties import check_equivalence

    src = _prepare(source)
    start = _readable(src.start)
    alphabet = set(start.input_symbols)
    if word is None:
        word = start.shortest_word() or ""
    bad = sorted(set(word) - alphabet)
    if bad:
        raise ValueError(f"le mot contient des symboles hors de l'alphabet {sorted(alphabet)} : {bad}")

    deterministic = not start._nondeterministic
    trace = None if deterministic else start.determinize_trace()
    dfa = start if deterministic else _renamed(trace.dfa, {s: trace.name(s) for s in trace.subsets})
    minimal = dfa.residual_automaton()
    explanation = dfa.explain_minimization()
    shown = "ε" if word == "" else word
    accepted = minimal.accepts_input(word)

    sections: List[str] = []

    sections.append(f'<section id="source"><h2>1. Langage de départ</h2><pre>{_esc(src.text)}</pre>'
                    f'<p class="note">Mot étudié : <code>{_esc(shown)}</code> — '
                    f'{"accepté" if accepted else "rejeté"}.</p></section>')

    label = "Automate de départ" if deterministic else "NFA"
    how = ("Automate donné tel quel." if src.kind == "automaton" else
           "Construction de Thompson (ε-transitions)." if src.kind == "regex" else
           "NFA de la grammaire régulière.")
    sections.append(f'<section id="nfa"><h2>2. {label}</h2><p class="note">{_esc(how)}</p>'
                    f'{_frame(label + " animé", start, word)}</section>')

    if deterministic:
        sections.append('<section id="determinisation"><h2>3. Trace de déterminisation</h2>'
                        "<p>L'automate est déjà déterministe : il n'y a rien à déterminiser.</p></section>")
    else:
        rows = []
        for (name, symbol, moved, closed), step in zip(trace.table(), trace.steps):
            rows.append((name, symbol, moved, f"{closed} = {trace.name(step.target)}", "oui" if step.is_new else ""))
        finals = ", ".join(f"S{i}" for i, s in enumerate(trace.subsets) if s in trace.final_subsets) or "aucun"
        sections.append('<section id="determinisation"><h2>3. Trace de déterminisation</h2>'
                        f"<p>{len(trace.subsets)} sous-ensembles ; départ = ε-fermeture({_esc(state_label(start.initial_state))}) = "
                        f"<code>{_esc(_set(trace.start))}</code> ; sous-ensembles finals : {_esc(finals)}.</p>"
                        + _table(["sous-ensemble", "symbole", "move", "ε-fermeture", "nouveau"], rows)
                        + _frame("DFA déterminisé animé", dfa, word) + "</section>")

    verdict = "déjà minimal" if explanation.result else "non minimal"
    sections.append('<section id="minimal"><h2>4. DFA minimal</h2>'
                    f'<p>Le DFA précédent est <strong>{verdict}</strong>.</p><pre>{_esc(explanation.proof)}</pre>'
                    f'{_frame("DFA minimal animé", minimal, word)}'
                    f"<details><summary>Description du DFA minimal</summary><pre>{_esc(_automaton_text(minimal))}</pre></details>"
                    "</section>")

    parts = []
    if src.regex is not None:
        derivative_dfa = src.regex.to_dfa()
        symbols = sorted(derivative_dfa.input_symbols)
        order = derivative_dfa.bfs()
        rows = [(("→ " if q == derivative_dfa.initial_state else "") + q + (" (final)" if q in derivative_dfa.final_states else ""),
                 *[derivative_dfa.transitions[q][a] for a in symbols]) for q in order]
        parts.append("<h3>Dérivées de Brzozowski de l'expression</h3>"
                     + _table(["dérivée"] + [f"{a}⁻¹" for a in symbols], rows))
    if src.grammar is not None:
        from .grammar import NotDerivableError
        try:
            parts.append("<h3>Dérivation du mot dans la grammaire</h3><pre>"
                         f"{_esc(src.grammar.derive(word).sequence())}</pre>")
        except NotDerivableError:
            parts.append(f"<h3>Dérivation du mot dans la grammaire</h3><p>Le mot {_esc(shown)} n'est pas engendré.</p>")
    if hasattr(minimal, "derivation_tree"):
        try:
            parts.append("<h3>Dérivation dans la grammaire du DFA minimal</h3><pre>"
                         f"{_esc(minimal.derivation_tree(word).sequence())}</pre>")
        except ValueError:
            parts.append("<h3>Dérivation dans la grammaire du DFA minimal</h3>"
                         f"<p>Le mot {_esc(shown)} n'est pas accepté : aucune dérivation.</p>")
    sections.append('<section id="derivations"><h2>5. Dérivations</h2>' + "".join(parts) + "</section>")

    reading = [f'<p>Lecture de <code>{_esc(shown)}</code> par le DFA minimal : '
               f'<span class="{"ok" if accepted else "ko"}">{"accepté" if accepted else "rejeté"}</span>.</p>',
               _table(["pas", "état", "symbole", "état suivant"],
                      [(i, *step) for i, step in enumerate(minimal.execution_trace(word), start=1)])
               if word else "<p>Mot vide : aucune transition à lire.</p>"]
    if not deterministic and word:
        reading.append("<h3>Ensembles d'états actifs du NFA</h3>" + _table(
            ["pas", "avant", "symbole", "après"],
            [(i, _set(a), s, _set(b)) for i, (a, s, b) in enumerate(start.execution_trace(word), start=1)]))
    sections.append('<section id="reading"><h2>6. Trace de lecture</h2>' + "".join(reading) + "</section>")

    if other is None:
        verdict_obj = check_equivalence(src.original, minimal)
        intro = ("Aucun second langage fourni (paramètre <code>other</code>). Vérification : le DFA minimal "
                 "reconnaît-il le même langage que la source ?")
    else:
        from .regex.parser import parse

        verdict_obj = check_equivalence(src.original, parse(other) if isinstance(other, str) else other)
        intro = "Comparaison de la source avec le second langage fourni."
    css = "ok" if verdict_obj.result else "ko"
    witness = "" if verdict_obj.witness is None else (
        f'<p>Contre-exemple : <code>{_esc("ε" if verdict_obj.witness == "" else verdict_obj.witness)}</code> '
        f"(accepté par {'la source' if verdict_obj.accepted_by == 'left' else 'le second langage'}).</p>")
    sections.append('<section id="counterexample"><h2>7. Comparaison et contre-exemple</h2>'
                    f'<p>{intro}</p><p class="{css}">{"Langages égaux" if verdict_obj.result else "Langages différents"}</p>'
                    f"{witness}<pre>{_esc(verdict_obj)}</pre></section>")

    heading = _esc(title or f"Démonstration — {src.text.splitlines()[0]}")
    nav = "".join(f'<a href="#{i}">{n}</a>' for i, n in [
        ("source", "Source"), ("nfa", "NFA"), ("determinisation", "Déterminisation"), ("minimal", "DFA minimal"),
        ("derivations", "Dérivations"), ("reading", "Lecture"), ("counterexample", "Contre-exemple")])
    page = ("<!DOCTYPE html>\n"
            '<html lang="fr"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f"<title>{heading}</title><style>{_CSS}</style></head><body>"
            f'<header><h1>{heading}</h1><p class="lead">Du langage au DFA minimal, étape par étape. '
            f"Page autonome générée par automata-extensions.</p><nav>{nav}</nav></header>"
            f"<main>{''.join(sections)}</main>"
            "<footer>Aucune ressource externe : tout est contenu dans ce fichier.</footer></body></html>\n")
    if path is not None:
        Path(path).write_text(page, encoding="utf-8")
    return page


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Point d'entrée en ligne de commande ; renvoie le code de sortie (0 si tout va bien, 2 en cas d'erreur)."""
    parser = argparse.ArgumentParser(prog="python -m automata_extensions.demo",
                                     description="Produit une page HTML autonome de démonstration.")
    parser.add_argument("regex", help="expression régulière de départ, par exemple \"(a|b)*abb\"")
    parser.add_argument("--word", help="mot dont on montre la lecture")
    parser.add_argument("--other", help="expression régulière à comparer (contre-exemple)")
    parser.add_argument("--title", help="titre de la page")
    parser.add_argument("--out", default="demo.html", help="fichier de sortie (défaut : demo.html)")
    args = parser.parse_args(argv)
    try:
        build_demo(args.regex, word=args.word, other=args.other, title=args.title, path=args.out)
    except (ValueError, TypeError) as error:
        print(f"Erreur : {error}", file=sys.stderr)
        return 2
    print(f"Page écrite : {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
