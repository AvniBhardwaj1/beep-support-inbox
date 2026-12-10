import json
from pathlib import Path

MODEL="claude-haiku-5-5"
INPUT_PRICE=0.10
OUTPUT_PRICE=0.50
CACHED_READ_PRICE=0.010

def main():
    log=Path("outputs/run_log.json")
    if not log.exists():
        print("No real run_log.json. Cost is not calculated.")
        return
    calls=json.loads(log.read_text())
    if not calls:
        print("No API calls were made. Real token cost is unavailable.")
        print("Formula: (uncached_input / 1,000,000) * 0.10 + (cached_input / 1,000,000) * 0.01 + (output / 1,000,000) * 0.50")
        return
    uncached=sum(c["input_tokens"] for c in calls)
    cached=sum(c.get("cached_input_tokens",0) for c in calls)
    output=sum(c["output_tokens"] for c in calls)
    cost=uncached/1e6*INPUT_PRICE+cached/1e6*CACHED_READ_PRICE+output/1e6*OUTPUT_PRICE
    print(json.dumps({"model":MODEL,"uncached_input":uncached,"cached_input":cached,"output":output,"cost_for_run":cost},indent=2))

if __name__=="__main__": main()
