"""Juge la réponse d'un modèle : du texte brut jusqu'au verdict « réussi » ou « échoué »."""

import re                                              # expressions régulières, pour trouver les blocs de code
from dataclasses import dataclass                      # pour le résultat structuré

from slm_plc_bench.scenarios import run_scenario       # joue un scénario (étape 2.3)
from slm_plc_bench.st import STError, compile_st       # compilateur + type d'erreur du simulateur
from slm_plc_bench.tasks import Task                   # la description d'une tâche

FENCE = re.compile(r"```[a-zA-Z0-9_-]*\s*\n(.*?)```", re.DOTALL)   # un bloc ```langage ... ``` ; (.*?) capture le contenu


@dataclass
class Verdict:                                         # le résultat du jugement
    valid: bool                                        # le code compile et a la bonne interface
    passed: bool                                       # il passe TOUS les scénarios
    stage: str                                         # où ça s'est arrêté : extract, parse, semantic, interface, simulation, ok
    message: str                                       # explication détaillée (servira de retour au modèle)
    scenarios_passed: int = 0                          # nombre de scénarios réussis
    scenarios_total: int = 0                           # nombre de scénarios de la tâche


def extract_code(answer: str) -> str | None:
    """Trouve le FUNCTION_BLOCK dans la réponse du modèle, ou None s'il n'y en a pas."""
    for block in FENCE.findall(answer):                # chaque bloc de code délimité par ```
        if "FUNCTION_BLOCK" in block.upper():          # on garde le premier qui contient un FUNCTION_BLOCK
            return block.strip()
    upper = answer.upper()                             # pas de bloc ``` : on cherche le code directement dans le texte
    start = upper.find("FUNCTION_BLOCK")               # position du début (-1 si absent)
    end = upper.rfind("END_FUNCTION_BLOCK")            # position de la DERNIÈRE fin (-1 si absente)
    if start != -1 and end != -1:
        return answer[start:end + len("END_FUNCTION_BLOCK")]   # on découpe du début à la fin incluse
    return None                                        # aucun code trouvé


def check_interface(fb, task: Task) -> None:
    """Lève une STError si une entrée ou une sortie demandée manque ou a le mauvais type."""
    for section, wanted in (("VAR_INPUT", task.inputs), ("VAR_OUTPUT", task.outputs)):   # entrées puis sorties
        for name, typ in wanted.items():               # ex. name = "Start", typ = "BOOL"
            decl = fb.decls.get(name.upper())          # le simulateur range les noms en majuscules
            if decl is None or decl.section != section:
                raise STError("interface", f"missing {section} {name} : {typ};")
            if decl.type != typ.upper():
                raise STError("interface", f"{name} must be declared as {typ}, not {decl.type}")


def verify(answer: str, task: Task) -> Verdict:
    """La chaîne complète, du moins cher au plus cher, arrêtée à la première erreur."""
    code = extract_code(answer)                        # 1. extraire
    if code is None:
        return Verdict(False, False, "extract", "no FUNCTION_BLOCK ... END_FUNCTION_BLOCK found in the answer")
    try:
        fb = compile_st(code)                          # 2. compiler (lexer + parser + types)
        check_interface(fb, task)                      # 3. vérifier l'interface
    except STError as error:                           # échec : code invalide, on dit où et pourquoi
        return Verdict(False, False, error.stage, str(error))

    total = len(task.scenarios)                        # 4. jouer les scénarios
    failures = []                                      # messages des scénarios ratés
    for scenario in task.scenarios:
        try:
            failure = run_scenario(fb, scenario, task.cycle_ms)   # None si le scénario passe
        except STError as error:                       # erreur pendant l'exécution (ex. division par zéro)
            failure = f"scenario '{scenario['name']}': {error}"
        if failure is not None:
            failures.append(failure)
    passed = total - len(failures)                     # scénarios réussis
    if failures:                                       # valide mais faux : on donne le premier échec
        return Verdict(True, False, "simulation",
                       f"{passed}/{total} scenarios passed. First failure: {failures[0]}", passed, total)
    return Verdict(True, True, "ok", "all scenarios passed", passed, total)   # 5. tout est bon