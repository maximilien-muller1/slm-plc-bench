FUNCTION_BLOCK FB_MotorStartStop
VAR_INPUT
    Start : BOOL;
    Stop : BOOL;
    EStop : BOOL;
END_VAR
VAR_OUTPUT
    Motor : BOOL;
END_VAR
(* MUTANT: the motor follows the stop button and restarts when it is released *)
Motor := Stop AND NOT EStop;
END_FUNCTION_BLOCK