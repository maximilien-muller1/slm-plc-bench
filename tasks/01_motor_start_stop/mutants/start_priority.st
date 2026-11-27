FUNCTION_BLOCK FB_MotorStartStop
VAR_INPUT
    Start : BOOL;
    Stop : BOOL;
    EStop : BOOL;
END_VAR
VAR_OUTPUT
    Motor : BOOL;
END_VAR
(* MUTANT: Start is tested first, so it wins over Stop and EStop *)
IF Start THEN
    Motor := TRUE;
ELSIF EStop OR NOT Stop THEN
    Motor := FALSE;
END_IF;
END_FUNCTION_BLOCK
