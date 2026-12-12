Write a function block for a two-hand safety control of a press.

- `Press` may be TRUE only while both `Left` and `Right` are pressed (TRUE).
- The two buttons must be pressed within 500 ms of each other, counted from the first button pressed. If the second button comes later, `Press` stays FALSE.
- Releasing either button switches `Press` off immediately.
- After `Press` was switched off, or after a press attempt that was too slow, both buttons must be released at the same time before a new stroke can start. This also applies after start-up.
- A deviation of a few scan cycles on the timing is acceptable.
- Do not block the scan cycle: use timer function blocks.