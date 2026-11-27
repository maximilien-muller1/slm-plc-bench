Write a function block that fills a tank with a pump, using two level sensors (hysteresis control).

- `LevelLow` reads TRUE when the liquid is above the low sensor. `LevelHigh` reads TRUE when the liquid is above the high sensor.
- When the level drops below the low sensor, start the pump. Keep pumping until the liquid reaches the high sensor, then stop.
- Between the two sensors, keep the previous pump state (do not start the pump when the tank is draining from full).
- `Enable` must be TRUE for the pump to run. When `Enable` is FALSE the pump is off.
- Safety: whenever `LevelHigh` is TRUE, the pump must be off.