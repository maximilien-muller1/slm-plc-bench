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
(* MUTANT: forgets the Target > 0 condition, so a batch of 0 is immediately done *)
PartEdge(CLK := Sensor);
IF Reset THEN
    Count := 0;
ELSIF PartEdge.Q THEN
    Count := Count + 1;
END_IF;
BatchDone := Count >= Target;
END_FUNCTION_BLOCK