FUNCTION_BLOCK FB_TrafficLight
VAR_INPUT
    Enable : BOOL;  (* TRUE = normal operation *)
END_VAR
VAR_OUTPUT
    Red : BOOL;
    Yellow : BOOL;
    Green : BOOL;
END_VAR
VAR
    Phase : INT;        (* 0 = green, 1 = yellow, 2 = red *)
    Duration : TIME;
    PhaseTimer : TON;
END_VAR

IF NOT Enable THEN
    Phase := 0;                      (* the next enable starts with green *)
END_IF;
IF Phase = 0 THEN
    Duration := T#5s;
ELSIF Phase = 1 THEN
    Duration := T#2s;
ELSE
    Duration := T#5s;
END_IF;
PhaseTimer(IN := Enable, PT := Duration);
IF PhaseTimer.Q THEN                 (* phase over: next phase, and restart the timer *)
    Phase := Phase + 1;
    IF Phase > 2 THEN
        Phase := 0;
    END_IF;
    PhaseTimer(IN := FALSE, PT := Duration);
END_IF;
Green := Enable AND (Phase = 0);
Yellow := NOT Enable OR (Phase = 1);
Red := Enable AND (Phase = 2);
END_FUNCTION_BLOCK