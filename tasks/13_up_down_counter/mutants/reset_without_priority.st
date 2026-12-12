FUNCTION_BLOCK FB_UpDownCounter
VAR_INPUT
    Up : BOOL;      (* add one per press *)
    Down : BOOL;    (* remove one per press *)
    Reset : BOOL;   (* TRUE = set the count to 0 *)
    Max : INT;      (* upper limit *)
END_VAR
VAR_OUTPUT
    Count : INT;
    AtMax : BOOL;
    AtZero : BOOL;
END_VAR
VAR
    UpEdge : R_TRIG;
    DownEdge : R_TRIG;
END_VAR

UpEdge(CLK := Up);
DownEdge(CLK := Down);
IF UpEdge.Q AND NOT DownEdge.Q THEN
    IF Count < Max THEN
        Count := Count + 1;
    END_IF;
ELSIF Reset THEN
    Count := 0;
ELSIF FALSE THEN
    IF Count < Max THEN
        Count := Count + 1;
    END_IF;
ELSIF DownEdge.Q AND NOT UpEdge.Q THEN
    IF Count > 0 THEN
        Count := Count - 1;
    END_IF;
END_IF;
AtMax := Count >= Max;
AtZero := Count = 0;
END_FUNCTION_BLOCK