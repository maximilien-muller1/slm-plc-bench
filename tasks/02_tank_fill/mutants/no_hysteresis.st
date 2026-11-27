FUNCTION_BLOCK FB_TankFill
VAR_INPUT
    Enable : BOOL;
    LevelLow : BOOL;
    LevelHigh : BOOL;
END_VAR
VAR_OUTPUT
    Pump : BOOL;
END_VAR
(* MUTANT: no hysteresis, the pump simply follows the low sensor *)
IF NOT Enable OR LevelHigh THEN
    Pump := FALSE;
ELSE
    Pump := NOT LevelLow;
END_IF;
END_FUNCTION_BLOCK