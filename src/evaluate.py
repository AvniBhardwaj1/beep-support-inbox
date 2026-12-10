import csv, sys
from pathlib import Path

sys.path.insert(0,"src")
from classify import fallback_intent

LABELS=["payment_failed","refund_request","certificate_not_received","login_issue","course_access","price_question","job_guarantee_question","stop_messages"]

def main():
    gold={}
    with open("data/gold.csv",newline="",encoding="utf-8") as f:
        for r in csv.DictReader(f): gold[r["message_id"]]=r["intent"]
    with open("data/support_messages_200.csv",newline="",encoding="utf-8") as f:
        rows={r["message_id"]:r["message"] for r in csv.DictReader(f)}
    cm={a:{b:0 for b in LABELS} for a in LABELS}; errors=[]; correct=0
    for mid,actual in gold.items():
        pred,_=fallback_intent(rows[mid])
        cm[actual][pred]+=1
        if pred==actual: correct+=1
        else: errors.append((mid,rows[mid],actual,pred))
    accuracy=correct/len(gold)
    lines=["# Gold-set evaluation","", "This gold set was labelled by us, not Beep. It is only an estimate.", "", f"Accuracy: {accuracy:.3f} ({correct}/{len(gold)})","", "## Per-intent",""]
    for label in LABELS:
        tp=cm[label][label]
        fp=sum(cm[a][label] for a in LABELS if a!=label)
        fn=sum(cm[label][a] for a in LABELS if a!=label)
        precision=tp/(tp+fp) if tp+fp else 0
        recall=tp/(tp+fn) if tp+fn else 0
        lines.append(f"{label}: precision={precision:.3f}, recall={recall:.3f}")
    lines += ["","## Confusion matrix","","| actual \\ predicted | "+" | ".join(LABELS)+" |"]
    lines.append("|---|"+"---|"*len(LABELS))
    for a in LABELS: lines.append("| "+a+" | "+" | ".join(str(cm[a][b]) for b in LABELS)+" |")
    lines += ["","## Errors",""]
    for mid,text,actual,pred in errors:
        lines.append(f"- {mid}: `{text}` predicted {pred}, gold {actual}.")
    if len(errors)<5: lines += ["- No additional errors.",""]
    Path("outputs").mkdir(exist_ok=True)
    Path("outputs/eval.md").write_text("\n".join(lines)+"\n")
    print(f"{accuracy:.3f}")

if __name__=="__main__": main()
