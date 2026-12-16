FUNCTION_BLOCK FB_DoorInterlock
VAR_INPUT
    Start : BOOL;
    Stop : BOOL;
    DoorClosed : BOOL;
    Reset : BOOL;
END_VAR
VAR_OUTPUT
    Machine : BOOL;
    DoorFault : BOOL;
END_VAR
VAR
    StopEdge : R_TRIG;
END_VAR
(* MUTANT: Stop acts only on its rising edge, so a Start pulse wins while Stop is held *)
StopEdge(CLK := Stop);
IF Reset AND DoorClosed THEN
    DoorFault := FALSE;
END_IF;
IF Machine AND NOT DoorClosed THEN
    DoorFault := TRUE;
END_IF;
IF StopEdge.Q OR NOT DoorClosed OR DoorFault THEN
    Machine := FALSE;
ELSIF Start THEN
    Machine := TRUE;
END_IF;
END_FUNCTION_BLOCK
