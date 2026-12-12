"""Load the benchmark tasks from the tasks/ folder.

Each task folder holds `spec.md` (sent to the model), `task.json` (interface and test
scenarios), `reference.st` (a correct solution) and `mutants/` (plausible wrong solutions).
"""

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Task:
    """One benchmark task."""

    id: str                                            # e.g. "01_motor_start_stop"
    difficulty: str                                    # "easy", "medium" or "hard"
    fb_name: str                                       # name of the expected FUNCTION_BLOCK
    spec: str                                          # natural-language specification
    inputs: dict                                       # required inputs, e.g. {"Start": "BOOL"}
    outputs: dict                                      # required outputs, e.g. {"Motor": "BOOL"}
    scenarios: list
    cycle_ms: int                                      # simulated scan cycle time
    reference: str                                     # reference solution in Structured Text


def load_task(folder: Path) -> Task:
    """Read one task folder."""
    meta = json.loads((folder / "task.json").read_text(encoding="utf-8"))
    return Task(
        id=meta["id"],
        difficulty=meta.get("difficulty", "unknown"),
        fb_name=meta["fb_name"],
        spec=(folder / "spec.md").read_text(encoding="utf-8").strip(),
        inputs=meta["inputs"],
        outputs=meta["outputs"],
        scenarios=meta["scenarios"],
        cycle_ms=meta.get("cycle_ms", 10),
        reference=(folder / "reference.st").read_text(encoding="utf-8"),
    )


def load_tasks(root: str | Path = "tasks") -> list[Task]:
    """Load every task folder under `root`, sorted by name."""
    root = Path(root)
    folders = sorted(root.iterdir())
    return [load_task(f) for f in folders if (f / "task.json").exists()]
