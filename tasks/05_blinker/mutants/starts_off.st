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
(* MUTANT: starts with an OFF phase instead of an ON phase *)
PhaseTimer(IN := Enable AND NOT PhaseTimer.Q, PT := T#500MS);

IF NOT Enable THEN
    Lamp := FALSE;
    Started := FALSE;
ELSIF NOT Started THEN
    Lamp := FALSE;
    Started := TRUE;
ELSIF PhaseTimer.Q THEN
    Lamp := NOT Lamp;
END_IF;
END_FUNCTION_BLOCK
