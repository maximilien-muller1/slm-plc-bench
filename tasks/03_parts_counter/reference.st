FUNCTION_BLOCK FB_PartsCounter
VAR_INPUT
    Sensor : BOOL;     (* TRUE while a part is in front of the sensor *)
    Reset : BOOL;      (* TRUE = set the counter back to 0 *)
    Target : INT;      (* number of parts in a batch *)
END_VAR
VAR_OUTPUT
    Count : INT;       (* parts counted so far *)
    BatchDone : BOOL;  (* TRUE when the batch is complete *)
END_VAR
VAR
    PartEdge : R_TRIG; (* rising-edge detector: Q is TRUE for ONE scan when Sensor goes FALSE -> TRUE *)
END_VAR

PartEdge(CLK := Sensor);            (* call the edge detector on EVERY scan, outside any IF *)
IF Reset THEN                       (* reset has priority over counting *)
    Count := 0;
ELSIF PartEdge.Q THEN               (* a new part has just arrived: count it once *)
    Count := Count + 1;
END_IF;
BatchDone := (Target > 0) AND (Count >= Target);   (* recomputed every scan from the current values *)
END_FUNCTION_BLOCK