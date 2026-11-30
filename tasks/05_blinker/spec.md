Write a function block that makes a warning lamp blink.

- While `Enable` is TRUE, `Lamp` alternates: ON for 500 ms, then OFF for 500 ms, and so on. The first phase after `Enable` becomes TRUE is ON.
- When `Enable` is FALSE, `Lamp` is OFF. The next time `Enable` becomes TRUE, the blinking restarts with an ON phase.
- A deviation of a few scan cycles on the timing is acceptable.
- Do not block the scan cycle: use timer function blocks.
