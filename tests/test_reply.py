import csv
from pathlib import Path
from src.check_reply import validate
from src.draft_replies import draft
from src.language import is_hinglish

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

def test_selected_replies_cover_all_intents_and_languages():
    labels={"payment_failed","refund_request","certificate_not_received","login_issue","course_access","price_question","job_guarantee_question","stop_messages"}
    with open("outputs/chosen_replies.csv",newline="",encoding="utf-8") as f:
        replies=list(csv.DictReader(f))
    with open("data/support_messages_200.csv",newline="",encoding="utf-8") as f:
        messages={r["message_id"]:r["message"] for r in csv.DictReader(f)}
    assert len(replies)==10
    assert {r["intent"] for r in replies}==labels
    access=next(r for r in replies if r["intent"]=="course_access")
    assert "purchased course" in messages[access["message_id"]].lower()
    for row in replies:
        assert is_hinglish(messages[row["message_id"]])==is_hinglish(row["draft_reply"])
        assert validate(row["draft_reply"],row["intent"],is_hinglish(messages[row["message_id"]]))[0]

def test_fallback_draft_language():
    assert is_hinglish(draft("OTP nahi aa raha login ke liye","login_issue"))
    assert not is_hinglish(draft("I cannot log in","login_issue"))
