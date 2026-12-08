"""Statistiques : à quel point peut-on croire un pourcentage mesuré sur peu d'essais ?"""

import math                                            # racine carrée, combinaisons


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Intervalle de confiance à 95 % (z = 1,96) d'une proportion, méthode de Wilson.

    Pourquoi Wilson et pas « p ± 1,96 × écart-type » (Wald) ? Avec peu d'essais ou une proportion
    proche de 0 ou 1, Wald donne des bornes absurdes : 0 succès sur 15 → [0 %, 0 %], comme si c'était certain.
    Wilson reste honnête : 0/15 → [0 %, 20 %]."""
    if n == 0:
        return 0.0, 1.0                                # aucune donnée : on ne sait rien
    p = successes / n                                  # proportion observée
    denom = 1 + z**2 / n                               # facteur de correction de Wilson
    center = (p + z**2 / (2 * n)) / denom              # centre décalé vers 50 % (prudence quand n est petit)
    half = z * math.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom   # demi-largeur
    return max(0.0, center - half), min(1.0, center + half)   # bornes ramenées dans [0, 1]


def mcnemar_exact(a_only: int, b_only: int) -> float:
    """p-valeur bilatérale du test exact de McNemar, pour comparer A et B sur les MÊMES essais.

    a_only = essais réussis par A et ratés par B ; b_only = l'inverse.
    Les essais réussis (ou ratés) par les deux n'apportent aucune information sur la différence : on les ignore.
    Si A et B se valent, chaque désaccord penche d'un côté ou de l'autre avec probabilité 1/2 (pile ou face)."""
    n = a_only + b_only                                # nombre de désaccords
    if n == 0:
        return 1.0                                     # aucun désaccord : aucune preuve de différence
    k = min(a_only, b_only)                            # le côté le plus rare
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2**n   # P(au plus k « piles » sur n lancers)
    return min(1.0, 2 * tail)                          # bilatéral : on double, sans dépasser 1
