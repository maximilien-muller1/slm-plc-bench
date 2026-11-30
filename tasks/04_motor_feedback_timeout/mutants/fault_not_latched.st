FUNCTION_BLOCK FB_MotorWithFeedback
VAR_INPUT
    Start : BOOL;
    Stop : BOOL;
    EStop : BOOL;
    Feedback : BOOL;
    Reset : BOOL;
END_VAR
VAR_OUTPUT
    Motor : BOOL;
    Fault : BOOL;
END_VAR
VAR
    StartTimer : TON;
END_VAR
(* MUTANT: the fault is not latched, it disappears by itself once the motor has stopped *)
IF EStop OR NOT Stop OR Fault THEN
    Motor := FALSE;
ELSIF Start THEN
    Motor := TRUE;
END_IF;

StartTimer(IN := Motor AND NOT Feedback, PT := T#5S);
Fault := StartTimer.Q;
IF Fault THEN
    Motor := FALSE;
END_IF;
END_FUNCTION_BLOCK
