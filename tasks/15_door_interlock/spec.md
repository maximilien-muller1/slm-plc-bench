Write a function block for a machine protected by a guard door.

- A pulse on `Start` switches `Machine` on and it stays on (latch), but only if `DoorClosed` is TRUE.
- `Stop` (TRUE = stop) switches `Machine` off and has priority over `Start`.
- If the door is opened (`DoorClosed` becomes FALSE) while `Machine` is on, `Machine` switches off and `DoorFault` becomes TRUE.
- `DoorFault` stays TRUE until `Reset` is TRUE while the door is closed. While `DoorFault` is TRUE, `Machine` cannot be started.
- Opening the door while `Machine` is off does not set `DoorFault`.