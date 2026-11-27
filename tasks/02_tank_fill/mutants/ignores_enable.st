FUNCTION_BLOCK FB_TankFill
VAR_INPUT
    Enable : BOOL;
    LevelLow : BOOL;
    LevelHigh : BOOL;
END_VAR
VAR_OUTPUT
    Pump : BOOL;
END_VAR
(* MUTANT: Enable is ignored, the pump runs even when filling is not allowed *)
IF LevelHigh THEN
    Pump := FALSE;
ELSIF NOT LevelLow THEN
    Pump := TRUE;
END_IF;
END_FUNCTION_BLOCK