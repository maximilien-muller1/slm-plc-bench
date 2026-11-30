FUNCTION_BLOCK FB_PartsCounter
VAR_INPUT
    Sensor : BOOL;
    Reset : BOOL;
    Target : INT;
END_VAR
VAR_OUTPUT
    Count : INT;
    BatchDone : BOOL;
END_VAR
VAR
    PartEdge : R_TRIG;
END_VAR
(* MUTANT: Reset is ignored, the counter can never be cleared *)
PartEdge(CLK := Sensor);
IF PartEdge.Q THEN
    Count := Count + 1;
END_IF;
BatchDone := (Target > 0) AND (Count >= Target);
END_FUNCTION_BLOCK