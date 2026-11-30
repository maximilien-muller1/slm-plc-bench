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
(* MUTANT: wrong delay, the fault is raised after 3 s instead of 5 s *)
IF Reset THEN
    Fault := FALSE;
END_IF;

IF EStop OR NOT Stop OR Fault THEN
    Motor := FALSE;
ELSIF Start THEN
    Motor := TRUE;
END_IF;

StartTimer(IN := Motor AND NOT Feedback, PT := T#3S);
IF StartTimer.Q THEN
    Fault := TRUE;
    Motor := FALSE;
END_IF;
END_FUNCTION_BLOCK
