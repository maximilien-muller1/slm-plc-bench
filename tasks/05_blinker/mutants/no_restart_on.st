FUNCTION_BLOCK FB_Blinker
VAR_INPUT
    Enable : BOOL;
END_VAR
VAR_OUTPUT
    Lamp : BOOL;
END_VAR
VAR
    PhaseTimer : TON;
    Started : BOOL;
END_VAR
(* MUTANT: Started is never cleared, so after a stop the blinking does not restart with ON *)
PhaseTimer(IN := Enable AND NOT PhaseTimer.Q, PT := T#500MS);

IF NOT Enable THEN
    Lamp := FALSE;
ELSIF NOT Started THEN
    Lamp := TRUE;
    Started := TRUE;
ELSIF PhaseTimer.Q THEN
    Lamp := NOT Lamp;
END_IF;
END_FUNCTION_BLOCK
