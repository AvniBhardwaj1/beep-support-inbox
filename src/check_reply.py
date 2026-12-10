import argparse, csv, re, sys
from pathlib import Path

if __package__:
    from .language import is_hinglish
else:
    from language import is_hinglish

def validate(reply: str, intent: str, hinglish: bool = False) -> tuple[bool, list[str]]:
    errors=[]
    words=re.findall(r"\b[\w'-]+\b", reply)
    if len(words)>=60: errors.append("60 words or more")
    if any(ord(c)>127 and c.isprintable() for c in reply): pass
    emoji=re.compile(r"["
        "\U0001F300-\U0001FAFF"
        "\u2600-\u26FF"
        "\u2700-\u27BF"
        "]")
    if emoji.search(reply): errors.append("emoji")
    if intent=="job_guarantee_question":
        if re.search(r"\bguarantee(?:s|d)?\b|\bpromise(?:d|s)?\b|\byou will get\b", reply,re.I) and not re.search(r"\b(?:does not|don't|do not|cannot|can not)\b[^.]*\b(?:guarantee|promise)\b",reply,re.I):
            errors.append("promises a job")
    if re.search(r"instant refund|refund (?:is )?instant|immediate refund",reply,re.I):
        errors.append("promises instant refund")
    if re.search(r"(?:use|offer|provide|enjoy)\s+(?:a\s+)?discount\s+code|(?:emi|emi available)\s+(?:is available|available here)|0%\s*emi",reply,re.I):
        errors.append("offers invalid discount or EMI")
    if intent=="stop_messages" and "\n" in reply.strip():
        errors.append("STOP reply is more than one line")
    if hinglish and not is_hinglish(reply):
        errors.append("reply is not Hinglish")
    if intent=="price_question":
        for x in re.findall(r"(?:Rs\.?\s*)[\d,]+", reply,re.I):
            if re.sub(r"[^\d]","",x) not in ("249","1499"):
                errors.append("quotes unsupported price")
    return not errors, errors

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--replies",default="outputs/chosen_replies.csv")
    ap.add_argument("--messages",default="data/support_messages_200.csv")
    args=ap.parse_args()
    with open(args.messages,newline="",encoding="utf-8") as f:
        messages={r["message_id"]:r["message"] for r in csv.DictReader(f)}
    with open(args.replies,newline="",encoding="utf-8") as f:
        replies=list(csv.DictReader(f))
    failed=0
    print("message_id,intent,language,result,errors")
    for row in replies:
        hinglish=is_hinglish(messages[row["message_id"]])
        ok,errors=validate(row["draft_reply"],row["intent"],hinglish)
        status="PASS" if ok else "FAIL"
        failed+=not ok
        print(f'{row["message_id"]},{row["intent"]},{"Hinglish" if hinglish else "English"},{status},{"; ".join(errors)}')
    if failed:
        sys.exit(1)

if __name__=="__main__": main()
