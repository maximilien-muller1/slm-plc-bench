FUNCTION_BLOCK FB_PumpAlternation
VAR_INPUT
    Demand : BOOL;  (* TRUE while water is needed *)
END_VAR
VAR_OUTPUT
    Pump1 : BOOL;
    Pump2 : BOOL;
END_VAR
VAR
    DemandEdge : R_TRIG;
    NextIsPump2 : BOOL;   (* which pump takes the next demand *)
    UsePump2 : BOOL;      (* pump chosen for the current demand *)
END_VAR

DemandEdge(CLK := Demand);
IF DemandEdge.Q THEN          (* a new demand: take the next pump, then swap for the following one *)
    NextIsPump2 := NOT NextIsPump2;
    UsePump2 := NextIsPump2;
END_IF;
Pump1 := Demand AND NOT UsePump2;
Pump2 := Demand AND UsePump2;
END_FUNCTION_BLOCK