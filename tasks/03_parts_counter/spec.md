Write a function block that counts parts passing in front of a sensor on a conveyor.

- `Sensor` is TRUE while a part is in front of it. Each part must be counted once, on the rising edge of `Sensor`, even if the part stays in front of the sensor for several scan cycles.
- `Count` holds the number of parts counted.
- `BatchDone` is TRUE when `Count` has reached `Target` (Count >= Target), and only if `Target` is greater than 0.
- `Reset` sets `Count` back to 0.