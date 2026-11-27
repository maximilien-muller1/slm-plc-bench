FUNCTION_BLOCK FB_TankFill
VAR_INPUT
    Enable : BOOL;     (* TRUE = filling allowed *)
    LevelLow : BOOL;   (* TRUE when the liquid is above the low sensor *)
    LevelHigh : BOOL;  (* TRUE when the liquid is above the high sensor *)
END_VAR
VAR_OUTPUT
    Pump : BOOL;
END_VAR

IF NOT Enable OR LevelHigh THEN   (* stop conditions first: disabled, or tank full (safety) *)
    Pump := FALSE;
ELSIF NOT LevelLow THEN           (* level below the low sensor: start filling *)
    Pump := TRUE;
END_IF;                           (* between the two sensors: no branch, Pump keeps its state = hysteresis *)
END_FUNCTION_BLOCK