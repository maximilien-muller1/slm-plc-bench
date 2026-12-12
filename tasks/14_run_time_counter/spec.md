Write a function block that counts machine running time for maintenance.

- `RunSeconds` counts the complete seconds during which `Running` is TRUE. The count is kept when the machine stops and continues when it runs again. A partial second before a stop may be lost.
- `ServiceDue` is TRUE when `LimitSeconds` > 0 and `RunSeconds` >= `LimitSeconds`.
- `ResetService` (TRUE) sets `RunSeconds` to 0, which also clears `ServiceDue`.
- A small drift of a few scan cycles per second is acceptable.
- Do not block the scan cycle: use timer function blocks.