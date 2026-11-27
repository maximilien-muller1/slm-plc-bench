(* MUTANT: no hysteresis, the pump simply follows the low sensor *)
IF NOT Enable OR LevelHigh THEN
    Pump := FALSE;
ELSE
    Pump := NOT LevelLow;
END_IF;
END_FUNCTION_BLOCK