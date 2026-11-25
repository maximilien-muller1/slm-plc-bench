"""Chargement des tâches du benchmark depuis le dossier tasks/."""

import json                                            # lire task.json
from dataclasses import dataclass                      # pour une classe "fiche" simple
from pathlib import Path                               # manipuler des chemins de fichiers proprement


@dataclass
class Task:                                            # tout ce qui décrit une tâche
    id: str                                            # nom unique, ex. "01_motor_start_stop"
    difficulty: str                                    # "easy", "medium"...
    fb_name: str                                       # nom du FUNCTION_BLOCK attendu
    spec: str                                          # contenu de spec.md (envoyé au modèle)
    inputs: dict                                       # entrées attendues : {"Start": "BOOL", ...}
    outputs: dict                                      # sorties attendues : {"Motor": "BOOL"}
    scenarios: list                                    # scénarios de test
    cycle_ms: int                                      # durée d'un cycle simulé
    reference: str                                     # contenu de reference.st (ma solution)


def load_task(folder: Path) -> Task:
    meta = json.loads((folder / "task.json").read_text(encoding="utf-8"))   # lit et décode le JSON en dictionnaire
    return Task(                                       # on remplit la fiche champ par champ
        id=meta["id"],
        difficulty=meta.get("difficulty", "unknown"),  # .get(clé, défaut) : valeur par défaut si la clé manque
        fb_name=meta["fb_name"],
        spec=(folder / "spec.md").read_text(encoding="utf-8").strip(),   # .strip() retire les espaces au début et à la fin
        inputs=meta["inputs"],
        outputs=meta["outputs"],
        scenarios=meta["scenarios"],
        cycle_ms=meta.get("cycle_ms", 10),
        reference=(folder / "reference.st").read_text(encoding="utf-8"),
    )


def load_tasks(root: str | Path = "tasks") -> list[Task]:
    root = Path(root)                                  # accepte un texte ou un Path
    folders = sorted(root.iterdir())                   # tous les éléments du dossier, triés par nom
    return [load_task(f) for f in folders if (f / "task.json").exists()]   # ne garde que les vrais dossiers de tâche