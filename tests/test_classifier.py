import sys
sys.path.insert(0,".")
from src.classify import stop_rule, fallback_intent, validate

def test_stop_rule():
    assert stop_rule("mat bhejo message")
    assert stop_rule("Please unsubscribe me")

def test_missing_id():
    rows=[{"message_id":"M1"},{"message_id":"M2"}]
    try: validate(rows,[{"id":"M1","intent":"stop_messages","confidence":1}])
    except ValueError as e: assert "missing" in str(e)
    else: assert False

def test_extra_id():
    rows=[{"message_id":"M1"}]
    try: validate(rows,[{"id":"M1","intent":"stop_messages","confidence":1},{"id":"M2","intent":"stop_messages","confidence":1}])
    except ValueError: pass
    else: assert False

def test_bad_label():
    rows=[{"message_id":"M1"}]
    try: validate(rows,[{"id":"M1","intent":"other","confidence":1}])
    except ValueError: pass
    else: assert False
