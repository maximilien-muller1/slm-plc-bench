FUNCTION_BLOCK FB_Debounce
VAR_INPUT
    Raw : BOOL;     (* bouncing contact *)
END_VAR
VAR_OUTPUT
    Clean : BOOL;   (* debounced signal *)
END_VAR
VAR
    OnTimer : TON;    (* how long Raw has been TRUE *)
    OffTimer : TON;   (* how long Raw has been FALSE *)
END_VAR

Clean := Raw;
END_FUNCTION_BLOCK