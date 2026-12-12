FUNCTION_BLOCK FB_TwoHandControl
VAR_INPUT
    Left : BOOL;    (* left push button, TRUE while pressed *)
    Right : BOOL;   (* right push button, TRUE while pressed *)
END_VAR
VAR_OUTPUT
    Press : BOOL;   (* TRUE = press stroke allowed *)
END_VAR
VAR
    Window : TON;      (* time since the first button was pressed *)
    Armed : BOOL;      (* TRUE once both buttons have been released *)
END_VAR

Press := Left AND Right;
END_FUNCTION_BLOCK