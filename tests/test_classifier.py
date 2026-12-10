import sys
sys.path.insert(0,".")
from src.classify import stop_rule, fallback_intent, validate, _partial_results, classify_text, classify_rows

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

def test_partial_results_only_return_missing_row_for_retry():
    rows=[{"message_id":"M1"},{"message_id":"M2"}]
    valid,failed=_partial_results(rows,[{"id":"M1","intent":"stop_messages","confidence":1}])
    assert valid==[{"id":"M1","intent":"stop_messages","confidence":1.0}]
    assert failed==[rows[1]]

def test_offline_text_cli_classification():
    assert classify_text("payment kat gaya par course nahi mila",offline=True)==("payment_failed",0.88)

def test_model_path_skips_only_clear_stop_messages(monkeypatch):
    rows=[
        {"message_id":"M1","message":"Please unsubscribe me"},
        {"message_id":"M2","message":"I need a refund"},
    ]
    monkeypatch.setenv("GEMINI_API_KEY","test-key")
    class Client:
        def close(self): pass
    monkeypatch.setattr("src.classify._client",lambda:Client())
    batches=[]
    def fake_try_batch(client,batch,prompt,raw_name,operation):
        batches.extend(r["message_id"] for r in batch)
        return ([{"id":"M2","intent":"refund_request","confidence":0.9}],[])
    monkeypatch.setattr("src.classify._try_batch",fake_try_batch)
    result=classify_rows(rows)
    assert batches==["M2"]
    assert {r["id"]:r["intent"] for r in result}=={"M1":"stop_messages","M2":"refund_request"}
