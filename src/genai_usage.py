import json
from pathlib import Path

RUN_LOG = Path("outputs/run_log.json")

def reset_run_log():
    RUN_LOG.parent.mkdir(parents=True, exist_ok=True)
    RUN_LOG.write_text("[]\n", encoding="utf-8")

def record_usage(response, operation):
    usage = response.usage_metadata
    if usage is None:
        raise ValueError("Google Gen AI response has no usage_metadata")
    prompt_tokens = getattr(usage, "prompt_token_count", None)
    output_tokens = getattr(usage, "candidates_token_count", None)
    if prompt_tokens is None or output_tokens is None:
        raise ValueError("Google Gen AI response is missing prompt/output token counts")
    entry = {
        "operation": operation,
        "prompt_token_count": int(prompt_tokens),
        "candidates_token_count": int(output_tokens),
        "cached_content_token_count": int(getattr(usage, "cached_content_token_count", 0) or 0),
    }
    RUN_LOG.parent.mkdir(parents=True, exist_ok=True)
    calls = json.loads(RUN_LOG.read_text(encoding="utf-8")) if RUN_LOG.exists() else []
    calls.append(entry)
    RUN_LOG.write_text(json.dumps(calls, indent=2) + "\n", encoding="utf-8")
    return entry
