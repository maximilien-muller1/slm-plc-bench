FUNCTION_BLOCK FB_MotorStartStop
VAR_INPUT
    Start : BOOL;   (* push button, TRUE while pressed *)
    Stop : BOOL;    (* normally closed: FALSE while pressed *)
    EStop : BOOL;   (* TRUE when the emergency stop is active *)
END_VAR
VAR_OUTPUT 
    Motor : BOOL;   (* FALSE at start-up: default value of a BOOL *)
END_VAR

IF EStop OR NOT Stop THEN   (* stop conditions first: this order gives them priority (E4, E5, E6) *)
    Motor := FALSE;
ELSIF Start THEN            (* only reached if no stop condition is active *)
    Motor := TRUE;          (* no ELSE branch: Motor keeps its value = self-holding (E3) *)
END_IF;
END_FUNCTION_BLOCK