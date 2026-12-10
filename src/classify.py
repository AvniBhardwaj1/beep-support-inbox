import argparse, csv, json, os, re, sys
from pathlib import Path
from dotenv import load_dotenv

if __package__:
    from .genai_usage import record_usage, reset_run_log
    from .language import is_hinglish
else:
    from genai_usage import record_usage, reset_run_log
    from language import is_hinglish

LABELS={"payment_failed","refund_request","certificate_not_received","login_issue","course_access","price_question","job_guarantee_question","stop_messages"}
MODEL="gemini-3.8-flash"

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
    if re.search(r"course.*(not open|nahi khula|not show|access|missing|wrong)|lesson|module|purchased course",t):
        return "course_access",0.82
    if re.search(r"price|cost|fee|discount|emi|kya hai.*spoken|mehenga|course itna",t):
        return "price_question",0.90
    if re.search(r"job|placement|internship|career guarantee|dilwaoge|companies call",t):
        return "job_guarantee_question",0.90
    return "course_access",0.50

def validate(rows, results):
    expected={str(r["message_id"]) for r in rows}
    if not isinstance(results,list):
        raise ValueError("response is not a JSON list")
    seen=set()
    valid=[]
    for r in results:
        if not isinstance(r,dict):
            raise ValueError("response item is not an object")
        mid=str(r.get("id",""))
        if mid not in expected:
            raise ValueError(f"unexpected id: {mid}")
        if mid in seen:
            raise ValueError(f"duplicate id: {mid}")
        seen.add(mid)
        if r.get("intent") not in LABELS:
            raise ValueError(f"invalid label for {mid}")
        try:
            confidence=float(r["confidence"])
        except (KeyError,TypeError,ValueError) as e:
            raise ValueError(f"invalid confidence for {mid}") from e
        if not 0 <= confidence <= 1:
            raise ValueError(f"confidence out of range for {mid}")
        valid.append({"id":mid,"intent":r["intent"],"confidence":confidence})
    missing=expected-seen
    if missing:
        raise ValueError(f"missing ids: {sorted(missing)}")
    return valid

def _client():
    from google import genai
    load_dotenv()
    return genai.Client()

def _call_model(client, rows, prompt, raw_name, operation):
    from google.genai import types
    contents=json.dumps([{"id":r["message_id"],"text":r["message"]} for r in rows],ensure_ascii=False)
    response=client.models.generate_content(
        model=MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=prompt,
            temperature=0,
            response_mime_type="application/json",
        ),
    )
    record_usage(response,operation)
    raw=response.text or ""
    Path("outputs/raw").mkdir(parents=True,exist_ok=True)
    Path(f"outputs/raw/{raw_name}").write_text(raw,encoding="utf-8")
    return json.loads(raw)

def _partial_results(rows, results):
    if not isinstance(results,list) or any(not isinstance(r,dict) for r in results):
        return [],rows
    expected={str(r["message_id"]) for r in rows}
    if any(str(r.get("id","")) not in expected for r in results):
        return [],rows
    grouped={}
    for result in results:
        grouped.setdefault(str(result["id"]),[]).append(result)
    valid=[]
    failed=[]
    for row in rows:
        mid=str(row["message_id"])
        matches=grouped.get(mid,[])
        if len(matches)!=1 or matches[0].get("intent") not in LABELS:
            failed.append(row)
            continue
        try:
            confidence=float(matches[0]["confidence"])
        except (KeyError,TypeError,ValueError):
            failed.append(row)
            continue
        if not 0<=confidence<=1:
            failed.append(row)
            continue
        valid.append({"id":mid,"intent":matches[0]["intent"],"confidence":confidence})
    return valid,failed

def _try_batch(client, rows, prompt, raw_name, operation):
    try:
        parsed=_call_model(client,rows,prompt,raw_name,operation)
    except json.JSONDecodeError:
        return [],rows
    return _partial_results(rows,parsed)

def classify_rows(rows, offline=False):
    load_dotenv()
    if offline or not os.getenv("GEMINI_API_KEY"):
        if not offline:
            print("GEMINI_API_KEY is not set; using local fallback rules.",file=sys.stderr)
        out=[]
        for r in rows:
            intent,confidence=fallback_intent(r["message"])
            out.append({"id":r["message_id"],"intent":intent,"confidence":confidence})
        return out

    results=[
        {"id":r["message_id"],"intent":"stop_messages","confidence":1.0}
        for r in rows if stop_rule(r["message"])
    ]
    model_rows=[r for r in rows if not stop_rule(r["message"])]
    if not model_rows:
        return results

    client=_client()
    prompt=Path("prompts/classify.txt").read_text(encoding="utf-8")
    try:
        for start in range(0,len(model_rows),23):
            batch=model_rows[start:start+23]
            batch_no=start//23+1
            valid,failed=_try_batch(client,batch,prompt,f"classify_batch_{batch_no}.json","classify_batch")
            results.extend(valid)
            if not failed:
                continue
            print(f"Retrying {len(failed)} invalid item(s) in batch {batch_no}.",file=sys.stderr)
            retry_valid,retry_failed=_try_batch(client,failed,prompt,f"classify_retry_{batch_no}.json","classify_retry")
            results.extend(retry_valid)
            for row in retry_failed:
                mid=row["message_id"]
                try:
                    single=_call_model(client,[row],prompt,f"classify_single_{mid}.json","classify_single")
                    results.extend(validate([row],single))
                except (json.JSONDecodeError,ValueError) as error:
                    intent,_=fallback_intent(row["message"])
                    print(f"{mid} needs review after invalid model output: {error}",file=sys.stderr)
                    results.append({"id":mid,"intent":intent,"confidence":0.0})
    finally:
        client.close()
    return results

def classify_text(text, offline=False):
    load_dotenv()
    if offline or not os.getenv("GEMINI_API_KEY"):
        return fallback_intent(text)
    row={"message_id":"CLI","message":text}
    client=_client()
    try:
        prompt=Path("prompts/classify.txt").read_text(encoding="utf-8")
        try:
            result=_call_model(client,[row],prompt,"classify_cli.json","classify_cli")
            classified=validate([row],result)[0]
            return classified["intent"],classified["confidence"]
        except (json.JSONDecodeError,ValueError):
            intent,_=fallback_intent(text)
            return intent,0.0
    finally:
        client.close()

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--text")
    ap.add_argument("--input",default="data/support_messages_200.csv")
    ap.add_argument("--output",default="outputs/extras.csv")
    ap.add_argument("--offline",action="store_true",help="Use local fallback rules without contacting Gemini")
    args=ap.parse_args()
    if args.text:
        intent,confidence=classify_text(args.text,offline=args.offline)
        print(json.dumps({"intent":intent,"confidence":confidence}))
        return
    with open(args.input,newline="",encoding="utf-8") as f: rows=list(csv.DictReader(f))
    reset_run_log()
    results=classify_rows(rows,offline=args.offline)
    outmap={r["id"]:r for r in results}
    Path("outputs").mkdir(parents=True,exist_ok=True)
    with open(args.output,"w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=["message_id","intent","confidence","secondary_intent","needs_review","language"],lineterminator="\n")
        w.writeheader()
        for r in rows:
            x=outmap[r["message_id"]]
            w.writerow({"message_id":r["message_id"],"intent":x["intent"],"confidence":x["confidence"],"secondary_intent":"",
                        "needs_review":"yes" if x["confidence"]<0.7 else "no","language":"Hinglish" if is_hinglish(r["message"]) else "English"})
    with open("outputs/answer_sheet.csv","w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=["message_id","intent","draft_reply"],lineterminator="\n"); w.writeheader()
        for r in rows: w.writerow({"message_id":r["message_id"],"intent":outmap[r["message_id"]]["intent"],"draft_reply":""})
    print(f"wrote {len(rows)} rows")

if __name__=="__main__": main()
