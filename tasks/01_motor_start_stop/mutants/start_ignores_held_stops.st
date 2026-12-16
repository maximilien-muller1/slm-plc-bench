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
    StartEdge : R_TRIG;
    StopEdge : R_TRIG;
    EStopEdge : R_TRIG;
END_VAR
(* MUTANT: Stop and EStop act only on their rising edge, so a Start pulse wins while one of them is held *)
StartEdge(CLK := Start);
StopEdge(CLK := NOT Stop);
EStopEdge(CLK := EStop);
IF EStopEdge.Q OR StopEdge.Q THEN
    Motor := FALSE;
ELSIF StartEdge.Q THEN
    Motor := TRUE;
END_IF;
END_FUNCTION_BLOCK
