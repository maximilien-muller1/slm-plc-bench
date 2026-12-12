FUNCTION_BLOCK FB_StarDelta
VAR_INPUT
    Start : BOOL;   (* start push button *)
    Stop : BOOL;    (* stop push button, TRUE = stop *)
END_VAR
VAR_OUTPUT
    Main : BOOL;    (* main contactor *)
    Star : BOOL;    (* star contactor *)
    Delta : BOOL;   (* delta contactor *)
END_VAR
VAR
    Running : BOOL;
    StarTimer : TON;   (* time spent in star *)
    PauseTimer : TON;  (* changeover pause *)
END_VAR

IF Stop THEN                 (* stop has priority *)
    Running := FALSE;
ELSIF Start THEN
    Running := TRUE;         (* a Start while running changes nothing *)
END_IF;
StarTimer(IN := Running AND NOT Start, PT := T#5s);
PauseTimer(IN := StarTimer.Q, PT := T#200ms);
Main := Running;
Star := Running AND NOT StarTimer.Q;
Delta := Running AND PauseTimer.Q;   (* never together with Star: PauseTimer.Q implies StarTimer.Q *)
END_FUNCTION_BLOCK