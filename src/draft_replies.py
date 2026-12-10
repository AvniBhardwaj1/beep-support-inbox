import argparse, csv, json, os, re
from pathlib import Path
from dotenv import load_dotenv

if __package__:
    from .check_reply import validate
    from .genai_usage import record_usage
    from .language import is_hinglish
else:
    from check_reply import validate
    from genai_usage import record_usage
    from language import is_hinglish

MODEL="gemini-3.8-flash"

def draft(text, intent, hinglish=None):
    if hinglish is None:
        hinglish=is_hinglish(text)
    if intent=="stop_messages": return "Unsubscribed ho gaye; ab aapko messages nahi bheje jayenge." if hinglish else "You have been unsubscribed."
    if intent=="payment_failed":
        return ("Payment ke baad course access na aaye toh UPI transaction ID bhejiye. Debit auto-reversal 5-7 working days mein ho sakta hai." if hinglish else
                "Please share your UPI transaction ID. If the debit is confirmed, the auto-reversal should occur within 5-7 working days.")
    if intent=="refund_request":
        return ("Refund ke liye purchase date aur kitna course watched tha, batayiye. 7 din ke andar purchase par full refund tabhi hai jab 30% se kam course watched ho." if hinglish else
                "Please share your purchase date and percentage watched. A full refund within 7 days is available only if under 30% was watched; otherwise we can offer a course switch.")
    if intent=="certificate_not_received":
        return ("Final test pass hone ke baad certificate 24 hours mein issue hota hai. Agar name correction chahiye to 48 hours lag sakte hain." if hinglish else
                "After passing the final test, the certificate is issued within 24 hours. Name corrections take 48 hours.")
    if intent=="login_issue":
        return "Registered phone ya email aur course name batayiye. Team login issue check karegi." if hinglish else "Please share the registered phone or email and course name. The team will check the login issue."
    if intent=="course_access":
        return "Registered phone ya email aur course name batayiye. Team course access check karegi." if hinglish else "Please share the registered phone or email and course name. The team will check your course access."
    if intent=="price_question":
        return ("Course ki price Rs 249 hai; Data Analytics Pro Rs 1,499 hai. Abhi discount code aur EMI available nahi hai." if hinglish else
                "Each course is Rs 249; Data Analytics Pro is Rs 1,499. No discount codes are available right now, and EMI is not offered.")
    if intent=="job_guarantee_question":
        return ("Course job ya placement guarantee nahi karta. Ye skills, practice aur certificate deta hai." if hinglish else
                "The course does not guarantee a job or placement. It provides skills, practice, and a certificate.")
    raise ValueError(f"Unknown intent: {intent}")

def _client():
    from google import genai
    load_dotenv()
    return genai.Client()

def _generate(client, prompt, message_id):
    from google.genai import types
    response=client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0,
            response_mime_type="application/json",
        ),
    )
    record_usage(response,"draft_reply")
    raw=response.text or ""
    Path("outputs/raw").mkdir(parents=True,exist_ok=True)
    Path(f"outputs/raw/draft_{message_id}.json").write_text(raw,encoding="utf-8")
    value=json.loads(raw)
    if not isinstance(value,dict) or not isinstance(value.get("reply"),str):
        raise ValueError(f"Invalid reply JSON for {message_id}")
    return value["reply"]

def main():
    load_dotenv()
    ap=argparse.ArgumentParser()
    ap.add_argument("--offline",action="store_true",help="Use local policy replies without contacting Gemini")
    args=ap.parse_args()
    with open("outputs/extras.csv",newline="",encoding="utf-8") as f:
        extras={r["message_id"]:r for r in csv.DictReader(f)}
    with open("data/support_messages_200.csv",newline="",encoding="utf-8") as f:
        rows={r["message_id"]:r for r in csv.DictReader(f)}
    ids=["M010","M012","M013","M006","M080","M124","M002","M004","M140","M031"]
    template=Path("prompts/reply.txt").read_text(encoding="utf-8")
    policy=Path("data/reply_policy.txt").read_text(encoding="utf-8").strip()
    client=_client() if not args.offline and os.getenv("GEMINI_API_KEY") else None
    if not args.offline and client is None:
        print("GEMINI_API_KEY is not set; using local policy replies.")
    chosen=[]
    for mid in ids:
        text=rows[mid]["message"]
        intent=extras[mid]["intent"]
        hinglish=is_hinglish(text)
        if client:
            prompt=template.replace("{policy}",policy)
            prompt+=f'\n\nCustomer message: {json.dumps(text,ensure_ascii=False)}\nIntent: {intent}\nCustomer language: {"Roman-script Hinglish" if hinglish else "English"}\nReturn JSON only as {{"reply":"..."}}.'
            try:
                reply=_generate(client,prompt,mid)
            except json.JSONDecodeError:
                reply=""
            ok,errors=validate(reply,intent,hinglish)
            if not ok:
                try:
                    reply=_generate(client,prompt,mid+"_retry")
                except json.JSONDecodeError:
                    reply=""
                ok,errors=validate(reply,intent,hinglish)
            if not ok:
                print(f"{mid} model reply failed validation {errors}; using local policy reply.")
                reply=draft(text,intent,hinglish)
        else:
            reply=draft(text,intent,hinglish)
        ok,errors=validate(reply,intent,hinglish)
        if not ok:
            raise ValueError(f"Local reply for {mid} failed validation: {errors}")
        chosen.append({"message_id":mid,"intent":intent,"draft_reply":reply})
    if client:
        client.close()
    drafts={r["message_id"]:r["draft_reply"] for r in chosen}
    with open("outputs/answer_sheet.csv",newline="",encoding="utf-8") as f:
        sheet=list(csv.DictReader(f))
    with open("outputs/answer_sheet.csv","w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=["message_id","intent","draft_reply"],lineterminator="\n")
        w.writeheader()
        for r in sheet:
            r["draft_reply"]=drafts.get(r["message_id"],"")
            w.writerow(r)
    with open("outputs/chosen_replies.csv","w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=["message_id","intent","draft_reply"],lineterminator="\n")
        w.writeheader()
        w.writerows(chosen)
    print(f"wrote {len(chosen)} policy-checked replies")

if __name__=="__main__": main()
