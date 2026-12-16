FUNCTION_BLOCK FB_AlarmAck
VAR_INPUT
    Fault : BOOL;
    Ack : BOOL;
END_VAR
VAR_OUTPUT
    Horn : BOOL;
    Light : BOOL;
END_VAR
VAR
    FaultEdge : R_TRIG;
    AckEdge : R_TRIG;
    Unacked : BOOL;
    AckUsed : BOOL;
END_VAR
(* MUTANT: only the first alarm can be acknowledged, because AckUsed is never cleared *)
FaultEdge(CLK := Fault);
AckEdge(CLK := Ack);
IF FaultEdge.Q THEN
    Unacked := TRUE;
ELSIF AckEdge.Q AND NOT AckUsed THEN
    Unacked := FALSE;
    AckUsed := TRUE;
END_IF;
Horn := Unacked;
Light := Fault OR Unacked;
END_FUNCTION_BLOCK
