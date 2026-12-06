(defun beats-for (kind)
  (cond
    ((string= kind "concept")
     '("question" "prior_knowledge" "model" "equation"
       "misconception_check" "takeaway" "citations"))
    ((string= kind "derivation")
     '("question" "assumptions" "derivation_steps" "unit_check"
       "boundary_check" "takeaway" "citations"))
    ((string= kind "worked_example")
     '("question" "known_values" "plan" "calculation"
       "independent_check" "takeaway" "citations"))
    ((string= kind "animation")
     '("launch" "horizontal_motion" "rising_arc" "apex"
       "falling_arc" "landing"))
    ((string= kind "harmonic_oscillator")
     '("equilibrium" "displacement" "restoring_force" "turning_point"
       "return" "cycle_complete"))
    (t (error "unsupported lesson kind"))))

(defun json-string (value)
  (format nil "\"~A\"" value))

(let* ((kind (car (last sb-ext:*posix-argv*)))
       (beats (beats-for kind)))
  (format t "{\"schema_version\":1,\"planner\":\"symbolic-lisp\",~
\"kind\":~A,\"beats\":[~{~A~^,~}]}~%"
          (json-string kind)
          (mapcar #'json-string beats)))
