FUNCTION_BLOCK FB_MotorStartStop
VAR_INPUT
    Start : BOOL;
    Stop : BOOL;
    EStop : BOOL;
END_VAR
VAR_OUTPUT
    Motor : BOOL;
END_VAR
(* MUTANT: no self-holding, the motor only runs while Start is pressed *)
IF EStop OR NOT Stop THEN
    Motor := FALSE;
ELSIF Start THEN
    Motor := TRUE;
ELSE
    Motor := FALSE;
END_IF;
END_FUNCTION_BLOCK