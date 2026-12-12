Write a function block that handles an alarm with operator acknowledgement.

- When `Fault` becomes TRUE (rising edge), the alarm is raised: `Horn` and `Light` switch on.
- A press on `Ack` (rising edge of `Ack`) acknowledges the alarm: `Horn` switches off. Holding `Ack` down does not acknowledge alarms raised later.
- `Light` stays on while `Fault` is TRUE. When `Fault` returns to FALSE before the alarm was acknowledged, `Horn` and `Light` stay on until `Ack` is pressed, so the operator still sees that a fault happened.
- When the alarm is acknowledged and `Fault` is FALSE, both outputs are off.
- A new rising edge of `Fault` raises the alarm again.