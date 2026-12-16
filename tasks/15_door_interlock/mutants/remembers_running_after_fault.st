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
    WasRunning : BOOL;
END_VAR
(* MUTANT: WasRunning is not cleared by a door fault, so opening the door after a reset raises a fault while stopped *)
IF Reset AND DoorClosed THEN
    DoorFault := FALSE;
END_IF;
IF WasRunning AND NOT DoorClosed THEN
    DoorFault := TRUE;
END_IF;
IF Stop OR NOT DoorClosed OR DoorFault THEN
    Machine := FALSE;
ELSIF Start THEN
    Machine := TRUE;
    WasRunning := TRUE;
END_IF;
IF Stop THEN
    WasRunning := FALSE;
END_IF;
END_FUNCTION_BLOCK
