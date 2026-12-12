Write a function block that raises a high-level alarm on a tank.

- `Level` is the tank level in percent.
- `HighAlarm` switches on when `Level` has stayed above 90.0 for at least 2 seconds without interruption. Shorter peaks above 90.0 are ignored, and each peak starts the 2 seconds again from zero.
- `HighAlarm` switches off as soon as `Level` drops below 85.0.
- Between 85.0 and 90.0, `HighAlarm` keeps its current state.
- A deviation of a few scan cycles on the timing is acceptable.
- Do not block the scan cycle: use timer function blocks.