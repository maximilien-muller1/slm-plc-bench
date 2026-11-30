Write a function block that controls a motor and detects a start failure.

- Start / stop behaviour: a pulse on `Start` switches the motor on and it stays on (latch). `Stop` is a normally closed contact (FALSE while pressed) and switches the motor off. `EStop` (TRUE = active) switches the motor off. Stop and emergency stop have priority over Start.
- `Feedback` is a sensor that reads TRUE when the motor is actually running.
- If the motor is commanded on but `Feedback` stays FALSE for 5 seconds, set `Fault` to TRUE and switch the motor off.
- `Fault` stays TRUE (latched) until `Reset` is TRUE. While `Fault` is TRUE, the motor cannot be started.
- Do not block the scan cycle: use a timer function block for the 5 second delay.
