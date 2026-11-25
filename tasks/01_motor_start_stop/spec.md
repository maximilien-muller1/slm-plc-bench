Write a function block that controls a motor with three push buttons.

- At start-up, the motor is off.
- A pulse on `Start` switches the motor on, and the motor must stay on after `Start` is released (self-holding).
- `Stop` is wired as a normally closed contact: it reads TRUE when the button is released and FALSE when it is pressed. Pressing it switches the motor off.
- `EStop` reads TRUE when the emergency stop is active. It switches the motor off.
- Stop and emergency stop always have priority over Start, including when they are active at the same time as Start.