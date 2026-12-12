Write a function block that debounces a contact.

- `Clean` takes the value of `Raw` only after `Raw` has kept that value for 100 ms without interruption.
- This applies in both directions: switching on and switching off. Shorter pulses or bounces do not change `Clean`, and each bounce starts the 100 ms again from zero.
- At start-up, `Clean` is FALSE.
- A deviation of a few scan cycles on the timing is acceptable.
- Do not block the scan cycle: use timer function blocks.