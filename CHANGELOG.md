# Historique des versions

## Non publié

- `check_empty`, `check_finite`, `check_universal`, `check_prefix_closed`, `check_suffix_closed`, `check_star_free` : propriétés d'un langage (DFA, NFA, Regex ou Grammar) avec témoin minimal et preuve.

- Résultats explicatifs (`Verdict`, `EqualityResult`, `InclusionResult`, `PropertyResult`, `MinimizationResult` : `result`, `witness`, `proof`) ; `check_equivalence` et `check_inclusion` sur DFA, NFA, Regex et Grammar ; `Regex.is_equivalent` / `is_included_in` / `distinguishing_word` ; `Grammar.to_regex` / `is_equivalent` / `is_included_in` / `distinguishing_word` ; `ExtendedDFA.explain_minimization()`.

- `ExtendedNFA.determinize_trace()` : déterminisation observable (`DeterminizationTrace`, sérialisable) ; `determinize()` la réutilise.

- `ExtendedDFA.distinguishing_suffix(p, q)` : plus court suffixe qui distingue deux états (`None` si équivalents).

## 0.2.0 — extensions originales

### Ajouté
- **Fermetures de langage** (`prefixes`, `suffixes`, `factors`, `subsequences`, `supersequences`, `cyclic_shift`).
- **Lemme de pompage constructif** (`pumping_length`, `pumping_decomposition`, `verify_pumping`).
- **Théorie des codes** : `is_prefix_free`, `is_suffix_free`, `is_bifix_free` ; module `codes` (Sardinas-Patterson, Kraft).
- **Apprentissage actif** : algorithme L* d'Angluin (`learning.learn_dfa`, `learn_from_automaton`).
- **Minimisation** : `moore_partitions` (partitions de Moore) et `hopcroft_minimize`.
- **Expressions régulières** : `is_deterministic` (1-non ambiguë), `star_height`, `alphabetic_width`.
- **Ambiguïté des NFA** : `count_accepting_paths`, `ambiguity_witness`, `is_unambiguous`, `bisimulation_quotient`.
- **Énumération shortlex** : `rank`, `nth_word`, `count_words_up_to`.

### Qualité
- Chaque extension est testée contre un oracle indépendant (définition mathématique, force brute ou autre
  algorithme) ; 29 mutations volontaires du code, toutes détectées sauf une équivalente.


## 0.1.0 — novembre 2026

Première version complète, construite par phases (chacune sur sa branche, fusionnée dans `main`).

### Ajouté
- **Base** : `ExtendedFA`, `ExtendedDFA`, `ExtendedNFA`, `ExtendedGNFA` (héritage + mixins, automata-lib 9.2.0
  intact) ; correctif du bug `cached_method` ; `input_parameters` et `copy` fonctionnels.
- **Graphe** : BFS/DFS, accessibles, coaccessibles, utiles, `trim`, sous-automate induit, cycles,
  vide/fini, composantes fortement connexes (Tarjan).
- **DFA** : complétion, complément, produit paresseux, union/intersection/différence, inclusion,
  équivalence, isomorphisme, langages préfixe-clos.
- **Minimisation** : table de paires avec rounds, classes de Myhill-Nerode, minimisation, Brzozowski,
  automate des résiduels, monoïde syntaxique et test « sans étoile » (Schützenberger).
- **NFA** : ε-fermeture, suppression des ε, déterminisation, miroir, opérations rationnelles,
  quotients par un mot.
- **Expressions régulières** : AST normalisé, parseur, dérivées de Brzozowski, Glushkov, Thompson,
  `from_regex` (DFA), `to_regex`, `to_regex_arden`, variantes « optimum ».
- **Équations** : lemme d'Arden, `EquationSystem`, élimination d'états d'un GNFA.
- **Grammaires** : `Grammar`, conversions automate ↔ grammaire régulière (droite et gauche),
  dérivations, arbres de dérivation.
- **Simulation et visualisation** : `run`, `execution_trace`, DOT, TikZ, LaTeX, SVG/PNG/PDF,
  animation HTML autonome, `render_diagram`.
- **Pédagogie** : `shortest_word`, `distinguishing_word` (mot contre-exemple), générateur
  d'exercices corrigés automatiquement.
- **Qualité** : plus de 1000 tests (propriétés comparées à des définitions indépendantes, couverture du
  cahier des charges, exemples du README exécutés), documentation des algorithmes et de l'API.

### Corrigé en cours de route
- `trim()` / `minimize()` / `prefix_closed_sublanguage()` sur un langage vide.
- Détection du non-déterminisme par `isinstance(..., frozenset)` (faux quand les états sont des `frozenset`).
- `determinize` : fermeture ε de l'état initial calculée avant la suppression des ε ; ensemble vide traité.
- `reverse` : pas d'ε-préambule quand il n'y a qu'un état final (sinon Brzozowski non minimal).
- TikZ : `>=stealth'` invalide ; arêtes traversant un état ; SVG : pointes de flèche et cadrage.
- `ParseTree` : parcours, `==`, `hash` et affichage itératifs (une dérivation d'un millier de lettres levait `RecursionError`).