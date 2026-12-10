import csv, json
from collections import defaultdict
from pathlib import Path

MODEL="gemini-3.8-flash"
UNCACHED_INPUT_PRICE=0.75
CACHED_INPUT_PRICE=0.075
OUTPUT_PRICE=3.75
PRICE_PER_MILLION=1_000_000

def main():
    log_path=Path("outputs/run_log.json")
    if not log_path.exists():
        print("No run_log.json; no real token usage is available.")
        return
    calls=json.loads(log_path.read_text(encoding="utf-8"))
    if not calls:
        print("No Gemini API calls have been made; real token counts and cost are unavailable.")
        return
    totals=defaultdict(lambda:{"uncached_input":0,"cached_input":0,"output":0})
    for call in calls:
        operation=call.get("operation","unknown")
        prompt=int(call["prompt_token_count"])
        cached=int(call.get("cached_content_token_count") or 0)
        output=int(call["candidates_token_count"])
        if cached>prompt:
            raise ValueError(f"Cached input count exceeds prompt count in {operation} call")
        totals[operation]["uncached_input"]+=prompt-cached
        totals[operation]["cached_input"]+=cached
        totals[operation]["output"]+=output
    with open("data/support_messages_200.csv",newline="",encoding="utf-8") as f:
        message_count=sum(1 for _ in csv.DictReader(f))
    all_tokens={k:sum(v[k] for v in totals.values()) for k in ("uncached_input","cached_input","output")}
    paid_cost=(all_tokens["uncached_input"]*UNCACHED_INPUT_PRICE+
               all_tokens["cached_input"]*CACHED_INPUT_PRICE+
               all_tokens["output"]*OUTPUT_PRICE)/PRICE_PER_MILLION
    per_1000=paid_cost*1000/message_count
    print(json.dumps({
        "model":MODEL,
        "pricing_tier":"Google AI Studio Standard Paid Tier equivalent",
        "run_tier":"Google AI Studio Free Tier",
        "pricing_usd_per_million":{"uncached_input":UNCACHED_INPUT_PRICE,"cached_input":CACHED_INPUT_PRICE,"output":OUTPUT_PRICE},
        "calls":dict(totals),
        "totals":all_tokens,
        "message_count":message_count,
        "tokens_per_message":{k:v/message_count for k,v in all_tokens.items()},
        "paid_tier_equivalent_cost_usd_per_1000_messages":per_1000,
        "formula":"((uncached_input*0.75)+(cached_input*0.075)+(output*3.75))/1,000,000 * 1,000/message_count"
    },indent=2))

if __name__=="__main__": main()
