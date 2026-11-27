FUNCTION_BLOCK FB_TankFill
VAR_INPUT
    Enable : BOOL;
    LevelLow : BOOL;
    LevelHigh : BOOL;
END_VAR
VAR_OUTPUT
    Pump : BOOL;
END_VAR
(* MUTANT: the low sensor is tested first, so it wins over the high-level safety *)
IF NOT LevelLow THEN
    Pump := Enable;
ELSIF NOT Enable OR LevelHigh THEN
    Pump := FALSE;
END_IF;
END_FUNCTION_BLOCK