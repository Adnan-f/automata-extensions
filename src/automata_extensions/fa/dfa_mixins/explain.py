"""ExplainMixin : explication détaillée d'une minimisation (voir ``results.MinimizationResult``)."""

from __future__ import annotations

from ...results import MinimizationResult
from ...utils.ordering import natural_key, sort_states, state_label


class ExplainMixin:
    """Méthodes de preuve qui complètent (sans les remplacer) les méthodes booléennes."""

    def explain_minimization(self) -> MinimizationResult:
        """
        Explique la minimisation : états inaccessibles supprimés, classes d'états équivalents fusionnées,
        et un exemple de suffixe qui sépare deux classes restantes.

        ``result`` vaut vrai si l'automate est **déjà minimal** (comme ``is_minimal``) ; ``dfa`` est le
        DFA minimal (``minimize()``).

        Returns
        -------
        MinimizationResult

        Complexity
        ----------
        O(|Q|^2 * |Sigma|)

        Examples
        --------
        >>> d.explain_minimization().result   # d : nombre de a multiple de 3
        True
        """
        label = lambda s: "puits implicite" if s == "__trap__" else state_label(s)
        group = lambda states: "{" + ",".join(sorted((label(s) for s in states), key=natural_key)) + "}"

        complete = self.complete()
        unreachable = frozenset(set(self.states) - self.accessible_states())
        work = complete.induced_subautomaton(complete.accessible_states())
        classes = work.equivalence_classes()
        merged = tuple(sorted((frozenset(c) for c in classes if len(c) > 1),
                              key=lambda c: natural_key(group(c))))
        minimal = self.minimize()
        already_minimal = self.is_minimal()

        lines = [f"Automate de {len(self.states)} états ; minimal : {'oui' if already_minimal else 'non'}."]
        if unreachable:
            lines.append("États inaccessibles (supprimés) : " + group(unreachable) + ".")
        if merged:
            lines.append("Classes d'états équivalents (fusionnées) : " + ", ".join(group(c) for c in merged)
                         + " ; aucun suffixe ne distingue deux états d'une même classe.")
        lines.append(f"Automate minimal : {len(minimal.states)} états.")
        representatives = sort_states(min(c, key=lambda s: natural_key(label(s))) for c in classes)
        if len(representatives) >= 2:
            p, q = representatives[0], representatives[1]
            suffix = work.distinguishing_suffix(p, q)
            shown = "le mot vide" if suffix == "" else f"le suffixe « {suffix} »"
            lines.append(f"Exemple : {label(p)} et {label(q)} sont distingués par {shown}.")
        return MinimizationResult("L'automate est-il déjà minimal ?", already_minimal, None, "\n".join(lines),
                                  minimal, merged, unreachable)
