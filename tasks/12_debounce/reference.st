FUNCTION_BLOCK FB_Debounce
VAR_INPUT
    Raw : BOOL;     (* bouncing contact *)
END_VAR
VAR_OUTPUT
    Clean : BOOL;   (* debounced signal *)
END_VAR
VAR
    OnTimer : TON;    (* how long Raw has been TRUE *)
    OffTimer : TON;   (* how long Raw has been FALSE *)
END_VAR

OnTimer(IN := Raw, PT := T#100ms);
OffTimer(IN := NOT Raw, PT := T#100ms);
IF OnTimer.Q THEN
    Clean := TRUE;
ELSIF OffTimer.Q THEN
    Clean := FALSE;
END_IF;                     (* otherwise Raw is not stable yet: keep the previous value *)
END_FUNCTION_BLOCK