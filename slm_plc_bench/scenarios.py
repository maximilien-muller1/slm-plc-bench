"""Joue les scénarios de test d'une tâche sur le simulateur."""

import math                                            # comparaison approchée des nombres réels
from slm_plc_bench.st import Simulator                 # le simulateur fourni


def same(expected, actual) -> bool:
    """Compare deux valeurs ; les réels sont comparés avec une tolérance."""
    if isinstance(expected, float) or isinstance(actual, float):          # si l'une des deux est un réel...
        return math.isclose(float(expected), float(actual), rel_tol=1e-6, abs_tol=1e-9)   # ...tolérance (0.1 + 0.2 != 0.3 en informatique)
    return expected == actual                          # sinon (BOOL, INT, TIME) : égalité stricte


def run_scenario(fb, scenario: dict, cycle_ms: int = 10) -> str | None:
    """Renvoie None si le scénario passe, sinon un message qui décrit le premier échec."""
    sim = Simulator(fb, cycle_ms=cycle_ms)             # instance NEUVE : chaque scénario part de zéro
    inputs = {}                                        # entrées courantes, qui s'accumulent d'une étape à l'autre
    for index, step in enumerate(scenario["steps"], start=1):   # enumerate donne le numéro (à partir de 1) et l'étape
        inputs.update(step.get("set", {}))             # .update fusionne : les nouvelles valeurs remplacent les anciennes
        sim.set_inputs(inputs)                         # on pose toutes les entrées courantes
        if "for_ms" in step:                           # durée donnée en millisecondes...
            cycles = max(1, step["for_ms"] // cycle_ms)   # ...convertie en nombre de cycles (// = division entière)
        else:
            cycles = step.get("cycles", 1)             # sinon nombre de cycles donné, 1 par défaut
        for _ in range(cycles):                        # on fait tourner l'automate
            sim.scan()
        for name, expected in step.get("expect", {}).items():   # pour chaque sortie à vérifier
            actual = sim.read(name)                    # valeur réellement obtenue
            if not same(expected, actual):             # écart : on décrit précisément l'échec
                return (f"scenario '{scenario['name']}', step {index}: "
                        f"expected {name} = {expected}, got {actual} (inputs: {inputs})")
    return None                                        # toutes les étapes sont passées