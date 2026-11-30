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
(* MUTANT: wrong period, the lamp toggles every 250 ms instead of 500 ms *)
PhaseTimer(IN := Enable AND NOT PhaseTimer.Q, PT := T#250MS);

IF NOT Enable THEN
    Lamp := FALSE;
    Started := FALSE;
ELSIF NOT Started THEN
    Lamp := TRUE;
    Started := TRUE;
ELSIF PhaseTimer.Q THEN
    Lamp := NOT Lamp;
END_IF;
END_FUNCTION_BLOCK
