FUNCTION_BLOCK FB_DoorInterlock
VAR_INPUT
    Start : BOOL;        (* start push button *)
    Stop : BOOL;         (* stop push button, TRUE = stop *)
    DoorClosed : BOOL;   (* TRUE when the guard door is closed *)
    Reset : BOOL;        (* fault reset push button *)
END_VAR
VAR_OUTPUT
    Machine : BOOL;
    DoorFault : BOOL;
END_VAR

IF Reset AND DoorClosed THEN          (* a reset is only accepted with the door closed *)
    DoorFault := FALSE;
END_IF;
IF Machine AND NOT DoorClosed THEN    (* door opened while running: latch the fault *)
    DoorFault := TRUE;
END_IF;
IF Stop OR NOT DoorClosed OR DoorFault THEN
    Machine := FALSE;
ELSIF Start THEN
    Machine := TRUE;
END_IF;
END_FUNCTION_BLOCK