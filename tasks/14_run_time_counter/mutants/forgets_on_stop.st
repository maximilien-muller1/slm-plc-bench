FUNCTION_BLOCK FB_RunTimeCounter
VAR_INPUT
    Running : BOOL;        (* TRUE while the machine runs *)
    ResetService : BOOL;   (* TRUE = service done: restart counting *)
    LimitSeconds : DINT;   (* running time between two services *)
END_VAR
VAR_OUTPUT
    RunSeconds : DINT;     (* complete seconds of running since the last service *)
    ServiceDue : BOOL;
END_VAR
VAR
    SecondTimer : TON;   (* restarts every second while running *)
END_VAR

SecondTimer(IN := Running AND NOT SecondTimer.Q, PT := T#1s);   (* Q is TRUE for one scan, then the timer restarts *)
IF ResetService OR NOT Running THEN
    RunSeconds := 0;
ELSIF SecondTimer.Q THEN
    RunSeconds := RunSeconds + 1;
END_IF;
ServiceDue := (LimitSeconds > 0) AND (RunSeconds >= LimitSeconds);
END_FUNCTION_BLOCK