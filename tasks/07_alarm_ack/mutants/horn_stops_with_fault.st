FUNCTION_BLOCK FB_AlarmAck
VAR_INPUT
    Fault : BOOL;   (* TRUE while the fault condition is present *)
    Ack : BOOL;     (* acknowledge push button *)
END_VAR
VAR_OUTPUT
    Horn : BOOL;    (* audible alarm *)
    Light : BOOL;   (* alarm lamp *)
END_VAR
VAR
    FaultEdge : R_TRIG;
    AckEdge : R_TRIG;
    Unacked : BOOL;    (* an alarm was raised and not acknowledged yet *)
END_VAR

FaultEdge(CLK := Fault);
AckEdge(CLK := Ack);
IF FaultEdge.Q THEN          (* a new fault raises the alarm *)
    Unacked := TRUE;
ELSIF AckEdge.Q THEN         (* a press on Ack acknowledges it *)
    Unacked := FALSE;
END_IF;
Horn := Unacked AND Fault;
Light := Fault OR Unacked;   (* the lamp also shows a fault that is gone but not acknowledged *)
END_FUNCTION_BLOCK