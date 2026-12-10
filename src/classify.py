import argparse, csv, json, os, re, sys
from pathlib import Path

LABELS={"payment_failed","refund_request","certificate_not_received","login_issue","course_access","price_question","job_guarantee_question","stop_messages"}
MODEL=os.getenv("ANTHROPIC_MODEL","claude-haiku-5-5")

def stop_rule(text):
    t=text.lower()
    return any(re.search(p,t) for p in [r"\bstop\b",r"unsubscrib",r"mat bhejo",r"remove (?:my|the) number",r"don't send",r"do not send"])

def fallback_intent(text):
    t=text.lower()
    if stop_rule(text): return "stop_messages",1.0
    if re.search(r"debit|deduct|kat gaya|cut gaya|upi se pay|paisa (?:nikal|gaya)|payment (?:fail|failed)|transaction failed|amount gone",t):
        if re.search(r"refund|cancel|money back",t): return "payment_failed",0.72
        return "payment_failed",0.88
    if re.search(r"refund|money back|cancel (?:my|the)? ?(?:order|purchase)|return my",t):
        return "refund_request",0.90
    if re.search(r"certificate|cert\b|name correction|final test",t):
        return "certificate_not_received",0.92
    if re.search(r"otp|login|password|sign in|signed out|login loop|account",t):
        return "login_issue",0.88
    if re.search(r"course.*(not open|nahi khula|not show|access|missing|wrong)|lesson|module",t):
        return "course_access",0.82
    if re.search(r"price|cost|fee|discount|emi|kya hai.*spoken|mehenga|course itna",t):
        return "price_question",0.90
    if re.search(r"job|placement|internship|career guarantee|dilwaoge|companies call",t):
        return "job_guarantee_question",0.90
    return "course_access",0.50

def validate(rows, results):
    byid={str(r["message_id"]):r for r in rows}
    valid=[]
    seen=set()
    if not isinstance(results,list): raise ValueError("response is not a JSON list")
    for r in results:
        if not isinstance(r,dict) or str(r.get("id")) not in byid: continue
        mid=str(r["id"])
        if mid in seen or r.get("intent") not in LABELS: continue
        seen.add(mid); valid.append({"id":mid,"intent":r["intent"],"confidence":float(r.get("confidence",0.5))})
    missing=[mid for mid in byid if mid not in seen]
    returned={str(r.get("id")) for r in results if isinstance(r,dict)}
    extras=[mid for mid in returned if mid not in byid]
    if missing or extras: raise ValueError(f"missing={missing[:5]} extras={extras[:5]}")
    return valid

def classify_rows(rows):
    key=os.getenv("ANTHROPIC_API_KEY")
    if key:
        try:
            import anthropic
            client=anthropic.Anthropic(api_key=key)
            prompt=Path("prompts/classify.txt").read_text()
            out=[]
            for i in range(0,len(rows),23):
                batch=[{"id":r["message_id"],"text":r["message"]} for r in rows[i:i+23]]
                response=client.messages.create(model=MODEL,max_tokens=1200,temperature=0,
                    system=[{"type":"text","text":prompt,"cache_control":{"type":"ephemeral"}}],
                    messages=[{"role":"user","content":"Return strict JSON only.\n"+json.dumps(batch)}])
                raw=response.content[0].text
                Path("outputs/raw").mkdir(parents=True,exist_ok=True)
                Path(f"outputs/raw/batch_{i//23+1}.txt").write_text(raw)
                parsed=json.loads(raw)
                out.extend(validate(rows[i:i+23],[{"id":x["id"],"intent":x["intent"],"confidence":x.get("confidence",0.5)} for x in parsed]))
            return out
        except Exception as e:
            print(f"Model call failed; using in-session fallback: {e}",file=sys.stderr)
    out=[]
    for r in rows:
        intent,confidence=fallback_intent(r["message"])
        out.append({"id":r["message_id"],"intent":intent,"confidence":confidence})
    return out

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--text")
    ap.add_argument("--input",default="data/support_messages_200.csv")
    ap.add_argument("--output",default="outputs/extras.csv")
    args=ap.parse_args()
    if args.text:
        intent,confidence=fallback_intent(args.text)
        print(json.dumps({"intent":intent,"confidence":confidence}))
        return
    with open(args.input,newline="",encoding="utf-8") as f: rows=list(csv.DictReader(f))
    results=classify_rows(rows)
    outmap={r["id"]:r for r in results}
    Path("outputs").mkdir(parents=True,exist_ok=True)
    with open(args.output,"w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=["message_id","intent","confidence","secondary_intent","needs_review","language"])
        w.writeheader()
        for r in rows:
            x=outmap[r["message_id"]]
            hing=re.compile(r"\b(kya|nahi|ka|kab|paisa|bhai|sir|milega|bhejo|liye)\b",re.I).search(r["message"])
            w.writerow({"message_id":r["message_id"],"intent":x["intent"],"confidence":x["confidence"],"secondary_intent":"","needs_review":"yes" if x["confidence"]<0.7 else "no","language":"Hinglish" if hing else "English"})
    with open("outputs/answer_sheet.csv","w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=["message_id","intent","draft_reply"]); w.writeheader()
        for r in rows: w.writerow({"message_id":r["message_id"],"intent":outmap[r["message_id"]]["intent"],"draft_reply":""})
    print(f"wrote {len(rows)} rows")

if __name__=="__main__": main()
