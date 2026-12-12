Write a function block for an up/down counter with limits.

- Each press on `Up` (rising edge) adds 1 to `Count`; each press on `Down` (rising edge) subtracts 1. Holding a button counts only once.
- `Count` stays between 0 and `Max` (`Max` > 0): presses that would leave this range are ignored.
- If `Up` and `Down` rise in the same scan, `Count` does not change.
- `Reset` (TRUE) sets `Count` to 0 and has priority.
- `AtMax` is TRUE when `Count` equals `Max`; `AtZero` is TRUE when `Count` equals 0.