Write a function block that drives a traffic light.

- While `Enable` is TRUE, the light cycles: `Green` for 5 s, then `Yellow` for 2 s, then `Red` for 5 s, then `Green` again, and so on.
- When `Enable` becomes TRUE, the cycle starts with `Green`.
- When `Enable` is FALSE, only `Yellow` is on. The next time `Enable` becomes TRUE, the cycle restarts with `Green`.
- Exactly one of the three lights is on at any time.
- A deviation of a few scan cycles on the timing is acceptable.
- Do not block the scan cycle: use timer function blocks.