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
(* MUTANT: the fault does not block a restart: Start can switch the motor on again *)
IF Reset THEN
    Fault := FALSE;
END_IF;

IF EStop OR NOT Stop THEN
    Motor := FALSE;
ELSIF Start THEN
    Motor := TRUE;
END_IF;

StartTimer(IN := Motor AND NOT Feedback, PT := T#5S);
IF StartTimer.Q THEN
    Fault := TRUE;
    Motor := FALSE;
END_IF;
END_FUNCTION_BLOCK
