(* MUTANT: Enable is ignored, the pump runs even when filling is not allowed *)
IF LevelHigh THEN
    Pump := FALSE;
ELSIF NOT LevelLow THEN
    Pump := TRUE;
END_IF;
END_FUNCTION_BLOCK