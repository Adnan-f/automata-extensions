# automata-extensions

Extension pédagogique de [automata-lib](https://github.com/caleb531/automata) **9.2.0** pour un
cours de théorie des langages : algorithmes classiques sur les automates finis, expressions
régulières, grammaires régulières, monoïdes syntaxiques, visualisation et exercices corrigés.

Projet développé par **SEFOUDINE Adnan**.

Le projet ajoute notamment l'accessibilité et les parcours de graphes, les opérations et la
minimisation des automates, les conversions automates/expressions/grammaires, les dérivées et
positions d'expressions régulières, ainsi que des exercices corrigés par équivalence de langages.
La référence complète et les exemples sont disponibles dans le [manuel PDF](automata_extensions_documentation.pdf)
et dans la [référence de l'API](docs/API.md).

La bibliothèque d'origine n'est **jamais modifiée** : tout est ajouté par héritage et *mixins*
(`ExtendedDFA`, `ExtendedNFA`, `ExtendedGNFA`), si bien que les objets restent de vrais
`DFA`/`NFA`/`GNFA` d'automata-lib.

![Automate des mots dont le nombre de a est multiple de 3](docs/img/dfa_mod3.svg)

## Installation

**Prérequis**

- Python **3.11 ou supérieur**
- [automata-lib](https://github.com/caleb531/automata) **9.2.0** exactement (installée automatiquement)
- Dépendances : voir [`requirements.txt`](requirements.txt) et `pyproject.toml`

```bash
git clone https://github.com/Adnan-f/automata-extensions.git
cd automata-extensions
python -m venv .venv && source .venv/bin/activate   # Windows : .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -e ".[dev]"      # avec pytest et pytest-cov
```

Installation minimale (sans les outils de test) : `pip install -e .`
ou `pip install -r requirements.txt`.

Vérification :

```bash
python -c "import automata_extensions as ae; print(ae.__version__)"
python -m pytest -q
```

**Optionnel : Graphviz et LaTeX** (rendu SVG/PNG/PDF, compilation du TikZ)

| Système | Commande |
|---|---|
| Ubuntu / Debian | `sudo apt install graphviz texlive-pictures texlive-latex-extra` |
| macOS (Homebrew) | `brew install graphviz` puis `brew install --cask mactex-no-gui` |
| Arch Linux | `sudo pacman -S --needed graphviz texlive-pictures texlive-latexextra` |
| Windows | installer [Graphviz](https://graphviz.org/download/) (cocher « add to PATH ») et MiKTeX |

Sans Graphviz, tout fonctionne sauf `svg()`, `png()`, `pdf()` et `save()` ; `dot()`, `tikz()`,
`latex()` et `animate()` sont produits en Python pur.
## Démarrage rapide

Les exemples ci-dessous sont **exécutés par les tests** : la valeur après `# ->` est celle
réellement obtenue.

```python
from automata_extensions import ExtendedDFA, ExtendedNFA

# mots sur {a,b} dont le nombre de a est multiple de 3
d = ExtendedDFA(
    states={"0", "1", "2"}, input_symbols={"a", "b"},
    transitions={"0": {"a": "1", "b": "0"},
                 "1": {"a": "2", "b": "1"},
                 "2": {"a": "0", "b": "2"}},
    initial_state="0", final_states={"0"},
)
d.accepts("aaa")  # -> True
d.accepts("aab")  # -> False
d.run("aab")  # -> '0 → 1 → 2 → 2 → reject'
d.execution_trace("ab")  # -> [('0', 'a', '1'), ('1', 'b', '1')]
```

### Du langage à l'expression, et à l'algèbre

```python
d.to_regex()  # -> '(ab*ab*a|b)*'
d.is_minimal()  # -> True
d.residuals()  # -> {'q0': '', 'q1': 'a', 'q2': 'aa'}
len(d.syntactic_monoid())  # -> 3
d.is_star_free()  # -> False
[sorted(c) for c in d.strongly_connected_components()]  # -> [['0', '1', '2']]
d.pair_table_str(show_round=True)  # -> ' 0 1\n1 0\n2 0 1'
d.distinguishing_suffix("1", "2")  # -> 'a'
d.distinguishing_suffix("0", "0")  # -> None
```

`is_star_free()` applique le théorème de Schützenberger : ce langage a pour monoïde syntaxique le
groupe ℤ/3ℤ, qui n'est pas apériodique, donc il n'est pas exprimable sans étoile de Kleene.

### Composition : rien n'est jamais modifié sur place

Chaque transformation renvoie un **nouvel** automate, ce qui permet d'écrire les algorithmes
comme des formules :

```python
dfa = ExtendedDFA.from_regex("(a|b)*abb")
len(dfa.states)  # -> 4
dfa.shortest_word()  # -> 'abb'
dfa.reverse().determinize().minimize().is_equivalent(ExtendedDFA.from_regex("bba(a|b)*"))  # -> True
dfa.distinguishing_word(ExtendedDFA.from_regex("(a|b)*ab"))  # -> 'ab'
```

`distinguishing_word` renvoie un **mot contre-exemple** : le plus court mot que l'un des deux
automates accepte et pas l'autre (`None` s'ils sont équivalents).

### Expressions régulières : AST, dérivées, Glushkov, Thompson

```python
from automata_extensions import parse_regex

r = parse_regex("(a|b)*abb")
r.firstpos()  # -> frozenset({1, 2, 3})
r.followpos()[3]  # -> frozenset({4})
str(parse_regex("(a|())*b**").simplify())  # -> 'a*b*'
str(r.simplify().derivative("a"))  # -> '(a|b)*abb|bb'
ExtendedNFA.from_regex("(a|b)*abb").determinize().is_equivalent(dfa)  # -> True
```

### Grammaires et équations de langages

```python
d.derivation_tree("aaa").sequence()  # -> '0 => a1 => aa2 => aaa0 => aaa'
str(d.to_grammar())  # -> '0 -> a1 | b0 | ε\n1 -> a2 | b1\n2 -> a0 | b2'
ExtendedNFA.from_grammar_string("S -> aS | b").accepts("aab")  # -> True
str(d.to_equations())  # -> 'X0 = bX0 | aX1 | ε\nX1 = bX1 | aX2\nX2 = aX0 | bX2'
str(d.to_equations().solve()["0"])  # -> 'b*|b*ab*a(ab*ab*a|b)*ab*'
```

### Exercices corrigés automatiquement

La correction compare des **langages**, pas des textes : toute réponse correcte est acceptée, et
une réponse fausse reçoit un contre-exemple vérifiable.

```python
from automata_extensions.exercises import generate

ex = generate("minimize", seed=3)       # même graine = même exercice
ex.check(ex.solution)  # -> True
ex.feedback(ex.given)  # -> "Le langage est correct, mais l'automate n'est pas minimal (6 états au lieu de 3)."
generate("dfa_to_regex", seed=0).feedback("a*")  # -> "Votre réponse et la solution diffèrent sur le mot « ε » : votre réponse l'accepte mais pas la solution."
```

Types disponibles : `dfa_to_regex`, `regex_to_dfa`, `minimize`, `determinize`.

## Extensions : pompage, codes, ambiguïté, apprentissage

Au-delà du cahier des charges, des outils de cours **vérifiés par des oracles indépendants** (force brute,
définitions mathématiques, autres algorithmes) :

```python
ab = ExtendedDFA.from_regex("ab", input_symbols={"a", "b"})
ab.cyclic_shift().accepts_input("ba")  # -> True
ab.subsequences().accepts_input("b")  # -> True
ab.supersequences().accepts_input("bab")  # -> True
ab.supersequences().accepts_input("ba")  # -> False
d.pumping_length()  # -> 3
d.pumping_decomposition("baaba")  # -> ('', 'b', 'aaba')
d.verify_pumping("", "b", "aaba")  # -> True
```

Le lemme de pompage devient **constructif** : `y` est la boucle de l'exécution dans le DFA minimal.
`prefixes`, `suffixes`, `factors`, `subsequences`, `supersequences` et `cyclic_shift` renvoient des NFA
(les langages réguliers sont clos par toutes ces opérations).

```python
d.nth_word(3)  # -> 'aaa'
d.rank("aaab")  # -> 5
d.count_words_up_to(3)  # -> 5
[len(p) for p in d.moore_partitions()]  # -> [2, 3]
d.hopcroft_minimize().is_isomorphic_to(d.residual_automaton())  # -> True
```

`rank` et `nth_word` numérotent les mots du langage dans l'ordre shortlex **sans rien énumérer**
(programmation dynamique sur l'automate). `moore_partitions` montre les rounds de l'algorithme de Moore.

```python
from automata_extensions.codes import is_uniquely_decodable, kraft_sum

parse_regex("(a|b)*a").is_deterministic()  # -> False
parse_regex("b*a(b*a)*").is_deterministic()  # -> True
parse_regex("(a(b*c)*|d)*").star_height()  # -> 3
g = parse_regex("a*a*").to_glushkov_nfa()
g.count_accepting_paths("aaa")  # -> 4
g.ambiguity_witness()  # -> 'a'
parse_regex("(ab)*").to_glushkov_nfa().is_unambiguous()  # -> True
ExtendedDFA.from_regex("a|ba|bba", input_symbols={"a", "b"}).is_prefix_free()  # -> True
is_uniquely_decodable({"a", "ab", "ba"})  # -> False
is_uniquely_decodable({"0", "01", "11"})  # -> True
kraft_sum({"0", "10", "11"}, 2)  # -> Fraction(1, 1)
```

`is_deterministic` teste si une expression est **1-non ambiguë** (modèles de contenu DTD et XML Schema) : c'est une
propriété *syntaxique*, `(a|b)*a` ne l'est pas alors que `b*a(b*a)*`, qui décrit le même langage, l'est.
L'ambiguïté d'un NFA se mesure par le nombre de chemins acceptants ; on utilise l'automate de Glushkov, car
supprimer les ε-transitions peut changer l'ambiguïté.

```python
from automata_extensions.learning import learn_from_automaton

target = ExtendedDFA.from_regex("(a|b)*abb", input_symbols={"a", "b"})
result = learn_from_automaton(target)         # l'apprenant ne voit que des questions oui/non et des contre-exemples
len(result.dfa.states)  # -> 4
result.dfa.is_equivalent(target)  # -> True
```

L'algorithme **L\*** d'Angluin retrouve le DFA minimal d'un langage à partir de questions d'appartenance et
d'équivalence : ici, l'enseignant répond par `accepts_input` et par `distinguishing_word`.


## Trace de déterminisation

`determinize_trace()` rend la construction des sous-ensembles **observable** : sous-ensembles créés,
`move` et ε-fermeture à chaque étape, états finaux, et un dictionnaire sérialisable en JSON.

```python
n = ExtendedNFA(
    states={"p", "q", "r"}, input_symbols={"a", "b"},
    transitions={"p": {"a": {"p", "q"}, "": {"r"}}, "q": {"b": {"q"}}, "r": {"a": {"r"}}},
    initial_state="p", final_states={"q", "r"},
)
trace = n.determinize_trace()
len(trace.subsets)  # -> 4
trace.to_dict()["start"]  # -> ['p', 'r']
trace.to_dict()["final_subsets"]  # -> ['S0', 'S1', 'S3']
str(trace).splitlines()[1]  # -> 'départ : ε-fermeture({p}) = {p,r}'
trace.dfa.is_equivalent(n.determinize())  # -> True
```

`determinize()` réutilise cette trace : le DFA est exactement `determinize_trace().dfa`.

## Comparer des langages, avec preuve

`check_equivalence` et `check_inclusion` acceptent des **DFA, NFA, expressions régulières et grammaires
régulières**, mélangés librement. Chaque réponse est un objet immuable avec `result`, `witness` (un plus court
mot contre-exemple) et `proof` (explication lisible).

```python
from automata_extensions import check_equivalence, check_inclusion
from automata_extensions.grammar import Grammar

grammar = Grammar.from_string("S -> aS | b")
check_equivalence(grammar, parse_regex("a*b")).result  # -> True
verdict = check_equivalence(parse_regex("(a|b)*a"), parse_regex("(a|b)*"))
(verdict.result, verdict.witness, verdict.accepted_by)  # -> (False, '', 'right')
str(verdict).splitlines()[0]  # -> 'Les deux langages sont-ils égaux ? -> non'
check_inclusion(parse_regex("a+"), parse_regex("aa+")).witness  # -> 'a'
grammar.is_equivalent(parse_regex("a*b"))  # -> True
parse_regex("a*b").is_included_in(grammar)  # -> True
parse_regex("a*b").distinguishing_word(parse_regex("a*bb|a*b"))  # -> 'bb'
grammar.to_regex()  # -> 'a*b'
d.explain_minimization().result  # -> True
```

Une grammaire non régulière lève une `ValueError` claire. Les méthodes booléennes existantes sont inchangées :
les résultats explicatifs les complètent.

## Vérifier des propriétés, avec témoin

`check_empty`, `check_finite`, `check_universal`, `check_prefix_closed`, `check_suffix_closed` et
`check_star_free` répondent par un `PropertyResult` : `result`, `witness` (un témoin minimal quand il existe) et
`proof`. Le langage peut être un DFA, un NFA, une expression régulière ou une grammaire régulière.

```python
from automata_extensions import (check_empty, check_finite, check_prefix_closed, check_star_free,
                                 check_suffix_closed, check_universal)

check_empty(parse_regex("ab")).witness  # -> 'ab'
check_finite(parse_regex("a*")).result  # -> False
check_finite(parse_regex("a*")).witness  # -> 'a'
check_universal(parse_regex("(a|b)*a")).witness  # -> ''
check_prefix_closed(parse_regex("()|ab")).witness  # -> 'a'
check_suffix_closed(parse_regex("()|ab")).witness  # -> 'b'
check_star_free(parse_regex("(aa)*")).witness  # -> 'a'
check_star_free(parse_regex("(ab)*")).result  # -> True
str(check_prefix_closed(parse_regex("()|ab"))).splitlines()[0]  # -> 'Le langage est-il clos par préfixe ? -> non'
```

Le langage vide est fini, non universel et clos par préfixe et par suffixe (par vacuité). Pour `check_star_free`,
le témoin est un mot dont les puissances ne stationnent jamais dans le monoïde syntaxique (Schützenberger).

## Visualisation

```python notest
d.save("d.svg")                          # aussi .png, .pdf, .dot, .tex
d.latex()                                # document LaTeX autonome (TikZ)
d.animate("aab", path="animation.html")  # page HTML interactive, sans dépendance
d                                        # dans Jupyter : le diagramme s'affiche
```

| Automate des `a` multiples de 3 | `(a\|b)*abb`, DFA minimal |
|:---:|:---:|
| ![](docs/img/dfa_mod3.svg) | ![](docs/img/dfa_abb.svg) |

NFA de Thompson de `(a|b)*abb` (14 états, ε-transitions) et arbre de dérivation de `aab` dans
`S -> aS | b` :

![](docs/img/thompson_abb.svg)

![](docs/img/parse_tree.svg)

Animations interactives (à ouvrir dans un navigateur) :
[DFA](docs/img/animation_dfa.html), [NFA de Thompson](docs/img/animation_nfa.html).

## Fonctionnalités

| Domaine | Méthodes principales |
|---|---|
| Graphe | `bfs`, `dfs`, `accessible_states`, `coaccessible_states`, `useful_states`, `trim`, `strongly_connected_components`, `has_cycle`, `is_empty`, `is_finite`, `induced_subautomaton` |
| DFA | `complete`, `complement`, `intersection`, `union`, `difference`, `product`, `is_included_in`, `is_equivalent`, `is_isomorphic_to`, `is_prefix_closed` |
| Minimisation | `pair_table`, `equivalence_classes`, `minimize`, `brzozowski_minimize`, `residual_automaton`, `syntactic_monoid`, `is_star_free` |
| NFA | `epsilon_closure`, `remove_epsilon_transitions`, `determinize`, `reverse`, `union`, `concatenation`, `kleene_star`, `left_quotient_word`, `right_quotient_word` |
| Regex | `to_regex`, `to_regex_arden`, `to_regex_optimum`, `parse_regex` (AST, `derivative`, `firstpos`…), `from_regex` (Thompson, dérivées, Glushkov) |
| Équations | `arden`, `EquationSystem`, `to_equations`, `GNFA.eliminate_state` |
| Grammaires | `Grammar`, `to_grammar`, `to_left_grammar`, `from_grammar_string`, `derive`, `derivation_tree`, `parse_tree` |
| Simulation | `accepts`, `run`, `execution_trace`, `animate` |
| Preuves et exercices | `shortest_word`, `distinguishing_word`, `exercises.generate` |

Chaque méthode a une docstring avec sa **complexité** : voir [docs/API.md](docs/API.md)
(généré) et [docs/ALGORITHMES.md](docs/ALGORITHMES.md) (explication des algorithmes).

## Architecture

```mermaid
classDiagram
    FA <|-- DFA
    FA <|-- NFA
    FA <|-- GNFA
    FA <|-- ExtendedFA
    ExtendedFA <|-- ExtendedDFA
    ExtendedFA <|-- ExtendedNFA
    ExtendedFA <|-- ExtendedGNFA
    DFA <|-- ExtendedDFA
    NFA <|-- ExtendedNFA
    GNFA <|-- ExtendedGNFA
    note for ExtendedFA "mixins communs : graphe, accessibilité,\nregex, grammaires, visualisation, quotients…"
    note for ExtendedDFA "mixins propres : complétion, produit,\nminimisation, résiduels, monoïde…"
    note for ExtendedNFA "mixins propres : ε-fermeture,\ndéterminisation, Thompson…"
```

```text
src/automata_extensions/
├── fa/            ExtendedFA/DFA/NFA/GNFA et leurs mixins (fa_mixins, dfa_mixins, nfa_mixins, gnfa_mixins)
├── regex/         AST, parseur, dérivées de Brzozowski, positions de Glushkov
├── grammar/       Grammar, DerivationStep, ParseTree
├── algebra/       TransitionMonoid (monoïde de transitions / syntaxique)
├── equations.py   lemme d'Arden, systèmes d'équations
├── exercises.py   générateur d'exercices corrigés
└── utils/         correctif cached_method, rendu Graphviz, ordres déterministes
```

Règle : un algorithme qui ne dépend que des états, transitions, état initial et états finaux
est écrit **une seule fois** au niveau `ExtendedFA` ; seuls les algorithmes propres au
déterminisme ou aux ε-transitions vivent dans `ExtendedDFA` / `ExtendedNFA`.

## Conventions

- **Immuabilité** : aucune méthode ne modifie `self` ; une transformation renvoie un nouvel automate.
- **Nommage** : calculs `accessible_states()`, prédicats `is_trim()`, conversions `to_regex()`.
  Les suffixes `_graph` (`successors_graph`) et `_word` (`left_quotient_word`) évitent toute
  collision avec les méthodes homonymes d'automata-lib, qui portent sur des mots ou des automates.
- **Pédagogie d'abord** : algorithmes lisibles, proches des démonstrations, sans optimisation
  prématurée ; la complexité est indiquée dans chaque docstring.
- **Correctif** : un bug de `cached_method` (dépendance d'automata-lib) faisait échouer
  `(d - d).isempty()` ; `automata_extensions` le corrige à l'import, y compris pour les `DFA` purs.

## Écarts avec la documentation de référence (PDF)

- `to_regex()` délègue à `GNFA.to_regex()` d'automata-lib, comme le demande le cahier des
  charges (ne pas réimplémenter l'existant) ; son texte diffère de celui du PDF, pas le langage.
- `NFA.from_grammar_string("S -> aS | b").accepts_input("aab")` vaut `True` ici : le `False` du
  PDF est une erreur (`S ⇒ aS ⇒ aaS ⇒ aab`).
- `animate` est défini au niveau `ExtendedFA` (il fonctionne aussi pour les NFA).
- `pair_table_str` reproduit le format du PDF, sans alignement de colonnes pour les noms
  d'états de plusieurs caractères.

## Limites connues

- `derive`, `Grammar.to_nfa` ne gèrent que les grammaires **régulières** (pas d'analyse
  hors-contexte, pas de `to_pda`).
- Pas d'automates à pile ni de machines de Turing étendus, pas d'interface `Language` unifiée.
- Placement des diagrammes en colonnes simples : un automate très dense peut avoir des
  étiquettes qui se frôlent.
- `ExtendedNFA.from_regex` ne gère que `| * + ? ()` (pas `&`, `.`, `{n,m}` d'automata-lib).

## Tests

```bash
python -m pytest -q                      # toute la suite
python -m pytest --cov=automata_extensions --cov-report=term-missing
python docs/gen_api.py --check           # chaque méthode publique a une docstring
```

La suite comprend des tests de **propriétés** comparés à des définitions indépendantes
(force brute sur les mots, accessibilité mutuelle pour les composantes connexes, etc.), un test
de **couverture du cahier des charges** (`tests/test_spec_coverage.py`) et, si les outils sont
installés, de vraies compilations LaTeX, rendus Graphviz et exécutions JavaScript.

## Présentation vidéo et documentation

- Vidéo de présentation (YouTube) : https://youtu.be/zPLvAk-E5Vw
- Copie de sauvegarde de la vidéo (Release GitHub) : https://github.com/Adnan-f/automata-extensions/releases/tag/v1.0
- Documentation technique complète (PDF) : [automata_extensions_documentation.pdf](automata_extensions_documentation.pdf)
- Notebook de démonstration : [notebooks/demo_automata_extensions.ipynb](notebooks/demo_automata_extensions.ipynb)

## Attribution et licence

Cette extension s'appuie sur [automata-lib](https://github.com/caleb531/automata), bibliothèque
créée par **Caleb Evans** et distribuée sous licence MIT. `automata-extensions` est un projet
distinct : il étend automata-lib sans modifier son code source. Le présent dépôt conserve sa
licence MIT dans [`LICENSE`](LICENSE).

## Références

- Hopcroft, Motwani, Ullman, *Introduction to Automata Theory, Languages, and Computation*.
- Brzozowski, « Derivatives of Regular Expressions », *JACM* (1964).
- Tarjan, « Depth-first search and linear graph algorithms », *SIAM J. Comput.* (1972).
- Thompson (1968) ; Glushkov (1961) ; Schützenberger (1965) ; Nerode (1958).

## Licence

MIT — voir [LICENSE](LICENSE). Historique : [CHANGELOG.md](CHANGELOG.md).
