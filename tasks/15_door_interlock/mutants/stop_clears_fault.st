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
(* MUTANT: Stop also clears the door fault, without Reset and even with the door open *)
IF Stop OR (Reset AND DoorClosed) THEN
    DoorFault := FALSE;
END_IF;
IF Machine AND NOT DoorClosed THEN
    DoorFault := TRUE;
END_IF;
IF Stop OR NOT DoorClosed OR DoorFault THEN
    Machine := FALSE;
ELSIF Start THEN
    Machine := TRUE;
END_IF;
END_FUNCTION_BLOCK
