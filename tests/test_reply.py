import sys
sys.path.insert(0,"src")
from check_reply import validate

def test_passing_reply():
    ok,_=validate("Please share your registered phone or email and course name.","login_issue",False)
    assert ok

def test_each_failure_rule():
    cases=[
        ("x "*60,"course_access",False,"60 words"),
        ("No thanks 🙂","stop_messages",False,"emoji"),
        ("We guarantee a job.","job_guarantee_question",False,"job"),
        ("The course costs Rs 500.","price_question",False,"unsupported"),
        ("Use discount code SAVE50.","price_question",False,"discount"),
        ("EMI is available.","price_question",False,"EMI"),
        ("Instant refund today.","payment_failed",False,"instant"),
        ("Unsubscribed.\nDo not send again.","stop_messages",False,"one line"),
    ]
    for reply,intent,hing,word in cases:
        ok,errors=validate(reply,intent,hing)
        assert not ok
        assert any(word.lower() in e.lower() for e in errors)
