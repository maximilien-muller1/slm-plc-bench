(* MUTANT: the low sensor is tested first, so it wins over the high-level safety *)
IF NOT LevelLow THEN
    Pump := Enable;
ELSIF NOT Enable OR LevelHigh THEN
    Pump := FALSE;
END_IF;
END_FUNCTION_BLOCK