Write a function block for a star-delta motor starter.

- A pulse on `Start` starts the motor in star: `Main` and `Star` switch on.
- After 5 seconds in star, `Star` switches off. After a changeover pause of 200 ms, `Delta` switches on. `Main` stays on.
- `Star` and `Delta` must never be on at the same time.
- `Stop` (TRUE = stop) switches all outputs off immediately and has priority over `Start`.
- A `Start` pulse while the motor is already running has no effect. After a stop, a new `Start` begins again in star.
- A deviation of a few scan cycles on the timing is acceptable.
- Do not block the scan cycle: use timer function blocks.