import csv, re
from pathlib import Path

POLICY=Path("data/reply_policy.txt").read_text().strip()
HING=re.compile(r"\b(kya|nahi|kab|paisa|bhai|sir|milega|milegi|bhejo|liye|mat|dilwaoge|kat|gaya)\b",re.I)

def draft(text, intent):
    t=text.lower()
    hing=bool(HING.search(text))
    if intent=="stop_messages": return "Unsubscribed ho gaye; ab aapko messages nahi bheje jayenge." if hing else "You have been unsubscribed."
    if intent=="payment_failed":
        return ("Payment ke baad course access na aaye toh UPI transaction ID bhejiye. Debit auto-reversal 5-7 working days mein ho sakta hai." if hing else
                "Please share your UPI transaction ID. If the debit is confirmed, the auto-reversal should occur within 5-7 working days.")
    if intent=="refund_request":
        return ("Refund ke liye purchase date aur kitna course watched tha, batayiye. 7 din ke andar purchase par full refund tabhi hai jab 30% se kam course watched ho." if hing else
                "Please share your purchase date and percentage watched. A full refund within 7 days is available only if under 30% was watched; otherwise we can offer a course switch.")
    if intent=="certificate_not_received":
        return ("Final test pass hone ke baad certificate 24 hours mein issue hota hai. Agar name correction chahiye to 48 hours lag sakte hain." if hing else
                "After passing the final test, the certificate is issued within 24 hours. Name corrections take 48 hours.")
    if intent=="login_issue":
        return "Registered phone ya email aur course name batayiye. Team login issue check karegi." if hing else "Please share the registered phone or email and course name. The team will check the login issue."
    if intent=="course_access":
        return "Registered phone ya email aur course name batayiye. Team course access check karegi." if hing else "Please share the registered phone or email and course name. The team will check your course access."
    if intent=="price_question":
        return ("Course ki price Rs 249 hai; Data Analytics Pro Rs 1,499 hai. Abhi discount code aur EMI available nahi hai." if hing else
                "Each course is Rs 249; Data Analytics Pro is Rs 1,499. No discount codes are available right now, and EMI is not offered.")
    if intent=="job_guarantee_question":
        return ("Course job ya placement guarantee nahi karta. Ye skills, practice aur certificate deta hai." if hing else
                "The course does not guarantee a job or placement. It provides skills, practice, and a certificate.")
    return "Registered phone ya email aur course name batayiye. Team aapki request check karegi." if hing else "Please share the registered phone or email and course name. The team will review your request."

def main():
    with open("outputs/extras.csv",newline="",encoding="utf-8") as f: extras={r["message_id"]:r for r in csv.DictReader(f)}
    with open("data/support_messages_200.csv",newline="",encoding="utf-8") as f: rows={r["message_id"]:r for r in csv.DictReader(f)}
    ids=["M010","M012","M013","M006","M080","M124","M002","M004","M140","M038"]
    chosen=[]
    for mid in ids:
        text=rows[mid]["message"]; intent=extras[mid]["intent"]
        chosen.append({"message_id":mid,"intent":intent,"draft_reply":draft(text,intent)})
    sheet=[]
    with open("outputs/answer_sheet.csv",newline="",encoding="utf-8") as f: sheet=list(csv.DictReader(f))
    d={r["message_id"]:r["draft_reply"] for r in chosen}
    with open("outputs/answer_sheet.csv","w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=["message_id","intent","draft_reply"]); w.writeheader()
        for r in sheet: r["draft_reply"]=d.get(r["message_id"],""); w.writerow(r)
    with open("outputs/chosen_replies.csv","w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=["message_id","intent","draft_reply"]); w.writeheader(); w.writerows(chosen)
    print("wrote 10 chosen replies")

if __name__=="__main__": main()
