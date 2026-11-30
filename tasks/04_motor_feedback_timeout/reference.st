FUNCTION_BLOCK FB_MotorWithFeedback
VAR_INPUT
    Start : BOOL;     (* push button, TRUE while pressed *)
    Stop : BOOL;      (* normally closed: FALSE while pressed *)
    EStop : BOOL;     (* TRUE when the emergency stop is active *)
    Feedback : BOOL;  (* TRUE when the motor is really running *)
    Reset : BOOL;     (* TRUE = acknowledge and clear the fault *)
END_VAR
VAR_OUTPUT
    Motor : BOOL;     (* motor command *)
    Fault : BOOL;     (* TRUE = start failure detected, latched until Reset *)
END_VAR
VAR
    StartTimer : TON; (* on-delay timer: Q becomes TRUE once IN has been TRUE for PT *)
END_VAR

IF Reset THEN                          (* acknowledging clears the latched fault *)
    Fault := FALSE;
END_IF;

IF EStop OR NOT Stop OR Fault THEN     (* stop conditions first; a fault also blocks any restart *)
    Motor := FALSE;
ELSIF Start THEN
    Motor := TRUE;                     (* no ELSE: self-holding *)
END_IF;

StartTimer(IN := Motor AND NOT Feedback, PT := T#5S);   (* counts while commanded but not running; never a blocking loop *)
IF StartTimer.Q THEN                   (* 5 s without feedback: start failure *)
    Fault := TRUE;                     (* latched: nothing sets it back to FALSE except Reset *)
    Motor := FALSE;
END_IF;
END_FUNCTION_BLOCK
