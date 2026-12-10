import re

FORBIDDEN_JOB = re.compile(r"\b(guarantee|guaranteed|promise|placement|internship|job)\b", re.I)
PROHIBITED_PRICES = re.compile(r"(?:Rs\.?\s*)?\b(?:1?2[0-9]{2,3}|250|1500|1,500)\b", re.I)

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
    hindi=re.compile(r"\b(kya|nahi|aap|milega|milega|mat|bhi|dilwaoge|liya|course|paisa|kat|gaya|bhej|refund|certificate|kab|sir|bhai)\b",re.I)
    if hinglish and not hindi.search(reply):
        errors.append("reply is not Hinglish")
    if intent=="price_question":
        for x in re.findall(r"(?:Rs\.?\s*)[\d,]+", reply,re.I):
            if re.sub(r"[^\d]","",x) not in ("249","1499"):
                errors.append("quotes unsupported price")
    return not errors, errors
