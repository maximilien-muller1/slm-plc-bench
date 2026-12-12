FUNCTION_BLOCK FB_HighLevelAlarm
VAR_INPUT
    Level : REAL;   (* tank level in percent *)
END_VAR
VAR_OUTPUT
    HighAlarm : BOOL;
END_VAR
VAR
    AboveTimer : TON;   (* how long the level has been above 90 % *)
END_VAR

AboveTimer(IN := Level > 90.0, PT := T#2s);   (* restarts from zero whenever the level drops to 90 % or below *)
IF AboveTimer.Q THEN
    HighAlarm := TRUE;
ELSIF Level <= 90.0 THEN
    HighAlarm := FALSE;
END_IF;                                         (* between 85 and 90 %: keep the state (hysteresis) *)
END_FUNCTION_BLOCK