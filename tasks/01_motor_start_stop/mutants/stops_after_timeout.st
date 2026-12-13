FUNCTION_BLOCK FB_MotorStartStop
VAR_INPUT
    Start : BOOL;
    Stop : BOOL;
    EStop : BOOL;
END_VAR
VAR_OUTPUT
    Motor : BOOL;
END_VAR
VAR
    RunTimer : TON;
END_VAR
(* MUTANT: the motor switches itself off after 5 s, as in a copy of the feedback-timeout task *)
RunTimer(IN := Motor, PT := T#5S);
IF EStop OR NOT Stop OR RunTimer.Q THEN
    Motor := FALSE;
ELSIF Start THEN
    Motor := TRUE;
END_IF;
END_FUNCTION_BLOCK
