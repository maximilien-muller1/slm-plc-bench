FUNCTION_BLOCK FB_MotorStartStop
VAR_INPUT
    Start : BOOL;
    Stop : BOOL;
    EStop : BOOL;
END_VAR
VAR_OUTPUT
    Motor : BOOL;
END_VAR
(* MUTANT: Stop read as a normally open contact (TRUE = pressed) *)
IF EStop OR Stop THEN
    Motor := FALSE;
ELSIF Start THEN
    Motor := TRUE;
END_IF;
END_FUNCTION_BLOCK