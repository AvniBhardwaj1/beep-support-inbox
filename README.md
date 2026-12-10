# Pehla Kadam support inbox

This project tags 200 support messages with one of eight support intents and prepares ten policy-checked replies.

## Rerun

1. `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
2. `ANTHROPIC_API_KEY=... .venv/bin/python src/classify.py`
3. `.venv/bin/python src/draft_replies.py && .venv/bin/pytest -q`

For a live one-message test:

`python src/classify.py --text "payment kat gaya par course nahi mila"`

## Results

The API key was absent. This run used the agent in-session fallback, not the API script. It was labelled by agent fallback rules and has no real API token usage.

The gold set has 40 rows, labelled by us, not Beep. It is only an estimate.

- Before the one prompt/fallback fix: 90.0 percent, 36/40.
- After the one prompt/fallback fix: 97.5 percent, 39/40.
- One prompt fix was applied; the gold set was not changed to tune it.
- One remaining error: M022 was classified as certificate_not_received instead of job_guarantee_question.

Stop-rule share of the fallback run: 33/200 = 16.5 percent.
Low-confidence rows below 0.7: M031, M042, M085, M095, M117, M150, M153, M185, M190, M192, M195.

## Cost

Official Anthropic model and API pricing were checked on 10 Dec 2026.

- Model: `claude-haiku-5-5`
- Uncached input: $0.10 per million tokens
- Output: $0.50 per million tokens
- Cache read: $0.01 per million tokens
- Batch API: 50 percent off
- Source: https://platform.claude.com/docs/en/models/overview and https://platform.claude.com/docs/en/about-claude/pricing

The real run used no API. `outputs/run_log.json` is empty, so real token counts and real cost are unavailable. No cost was fabricated.

Formula: `(uncached input / 1,000,000) * $0.10 + (cached input / 1,000,000) * $0.01 + (output / 1,000,000) * $0.50`.

Batch model cost would be 50 percent of the applicable model cost. Reply drafting for all 200 messages is not measured and would be an estimate only.
