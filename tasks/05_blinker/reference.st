FUNCTION_BLOCK FB_Blinker
VAR_INPUT
    Enable : BOOL;       (* TRUE = the lamp must blink *)
END_VAR
VAR_OUTPUT
    Lamp : BOOL;
END_VAR
VAR
    PhaseTimer : TON;    (* measures each 500 ms phase *)
    Started : BOOL;      (* remembers that blinking has started, to begin with an ON phase *)
END_VAR

(* self-resetting timer: when Q goes TRUE, IN goes FALSE on the next scan, so the timer restarts *)
PhaseTimer(IN := Enable AND NOT PhaseTimer.Q, PT := T#500MS);

IF NOT Enable THEN               (* disabled: lamp off, and the next start begins with ON *)
    Lamp := FALSE;
    Started := FALSE;
ELSIF NOT Started THEN           (* first scan after Enable: start with an ON phase *)
    Lamp := TRUE;
    Started := TRUE;
ELSIF PhaseTimer.Q THEN          (* end of a phase: toggle the lamp *)
    Lamp := NOT Lamp;
END_IF;
END_FUNCTION_BLOCK
