# Pehla Kadam support inbox

Tags each support message as one of eight intents and prepares ten checked reply drafts.

## Rerun

1. `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
2. Either export `GEMINI_API_KEY` in your terminal or put it in a local `.env` file, then run `.venv/bin/python src/classify.py`
3. Run `.venv/bin/python src/draft_replies.py && .venv/bin/python src/check_reply.py && .venv/bin/pytest -q`

The model is pinned to `gemini-3.8-flash` with temperature 0. `python-dotenv` loads `GEMINI_API_KEY` from `.env`; `.env` is ignored by git. Without the key, local fallback rules are used. Use `--offline` to force a local run. `src/classify.py --text "payment kat gaya par course nahi mila"` prints a one-message classification and uses Gemini when the key is set.

## Evaluation

The 40-message gold set was labelled by us, not Beep, so its score is only an estimate.

- Before the single prompt/fallback fix: 90.0 percent, 36/40.
- After that fix: 97.5 percent, 39/40.
- The gold labels were not changed during the fix.
- The remaining gold-set error is M022, tagged as certificate_not_received instead of job_guarantee_question.

## Gemini usage and cost

Model: `gemini-3.8-flash`. Pricing checked Dec 10, 2026 on the [official Gemini API pricing page](https://ai.google.dev/gemini-api/docs/pricing), using the Standard Paid Tier rates:

- Input: $0.75 per 1 million uncached tokens
- Cached input: $0.075 per 1 million tokens
- Output: $3.75 per 1 million tokens

The requested run tier is Google AI Studio Free Tier. No Gemini API request has been made in this workspace; the current outputs are local fallback results. Therefore `outputs/run_log.json` has no Gemini token counts yet and there is no real per-1,000 cost to report. Once a keyed run is performed, `scripts/cost.py` calculates the Standard Paid Tier equivalent from the actual per-call `usage_metadata` in the log. This is a paid-tier comparison, not a charge on the Free Tier.

Formula, including ten drafted replies: `((uncached_input_tokens * $0.75) + (cached_input_tokens * $0.075) + (output_tokens * $3.75)) / 1,000,000 * 1,000 / 200 messages`.

The log counts all classification and reply-generation calls. Cached input is the reported cached count; uncached input is prompt tokens minus cached tokens. Retry calls are logged and included. The per-1,000 figure is the logged total normalized to 1,000 input messages.
