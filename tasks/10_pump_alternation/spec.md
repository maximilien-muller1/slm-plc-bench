Write a function block that alternates two pumps to share wear.

- Each time `Demand` becomes TRUE, one pump runs until `Demand` becomes FALSE.
- The pumps alternate from one demand to the next: `Pump1` for the first demand after start-up, `Pump2` for the second, `Pump1` for the third, and so on.
- The running pump does not change during a demand, however long it lasts.
- The two pumps never run at the same time. When `Demand` is FALSE, both are off.