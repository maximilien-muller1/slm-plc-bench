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
(* MUTANT: the counter stops at Target, so parts after it are not counted *)
PartEdge(CLK := Sensor);
IF Reset THEN
    Count := 0;
ELSIF PartEdge.Q AND Count < Target THEN
    Count := Count + 1;
END_IF;
BatchDone := (Target > 0) AND (Count >= Target);
END_FUNCTION_BLOCK
