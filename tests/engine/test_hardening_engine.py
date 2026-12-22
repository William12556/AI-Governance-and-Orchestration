"""
Tests of change-a0ffeb1d in the engine.
"""

import scope


# --- FR-08: the protected set of _validate_write_scope ---

def test_validate_write_scope_takes_the_protected_set(orch, project):
    state = project / "ai" / "state"
    protected = scope.signal_files(str(state))
    call = ("write_file", {"path": "ai/state/STOP"}, str(project))
    assert orch._validate_write_scope(*call) is None
    assert orch._validate_write_scope(*call, protected=protected)
    assert orch._validate_write_scope(*call, protected=list(protected)) == \
        scope.check(*call, None, protected).message
    assert orch._validate_write_scope("write_file", {"path": "src/a.py"}, str(project), protected=protected) is None
