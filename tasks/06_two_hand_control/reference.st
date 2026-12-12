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

Window(IN := Left OR Right, PT := T#500ms);   (* runs as long as at least one button is held *)
IF NOT Left AND NOT Right THEN      (* both released: ready for a new cycle *)
    Armed := TRUE;
    Press := FALSE;
ELSIF Left AND Right THEN           (* both held *)
    IF Armed AND NOT Window.Q THEN  (* second button within 500 ms of the first *)
        Press := TRUE;
    END_IF;
    Armed := FALSE;                 (* a new cycle needs both buttons released again *)
ELSE                                (* only one button held *)
    IF Press OR Window.Q THEN       (* a hand was removed during the stroke, or the second hand came too late *)
        Armed := FALSE;
    END_IF;
    Press := FALSE;
END_IF;
END_FUNCTION_BLOCK