# Exact prompts

## `prompts/classify.txt`

```text
Classify each support message into exactly one label.
Labels:
payment_failed: money or UPI was charged but course/access did not open.
refund_request: customer asks for money back or cancellation.
certificate_not_received: certificate, PDF, name correction, or final-test certificate issue.
login_issue: OTP, password, account access, or login loop problem.
course_access: purchased course is missing, cannot open lessons, or wrong course.
price_question: course fee, discount, EMI, or cost question.
job_guarantee_question: asks whether a course guarantees, gives, or leads to a job, placement, or internship.
stop_messages: asks to stop, unsubscribe, remove number, or sends STOP.
Tie-break rules:
- Money debited plus no access means payment_failed.
- Transaction failed or amount gone means payment_failed.
- A course fee, expensive course, discount, EMI, or price means price_question.
- Asking whether companies, employers, or recruiters will call means job_guarantee_question.
- Wants money back or a cancellation means refund_request.
- Job/placement/internship wording means job_guarantee_question.
- Any stop or unsubscribe wording means stop_messages.
- If both refund and payment failure are present, choose the main ask.
Use only Roman-script Hinglish and English examples as patterns; do not invent labels:
{"text":"UPI se paisa kat gaya lekin course nahi khula","intent":"payment_failed"}
{"text":"Bhai refund dedo, course useful nahi laga","intent":"refund_request"}
{"text":"last test pass kar liya but cert abhi tak nahi mila","intent":"certificate_not_received"}
Return a JSON array with exactly one object per input, preserving its id: [{"id":"...","intent":"one allowed label","confidence":0.0}].
Pick exactly one of the 8 labels. Never invent a label and never output other.
```

## `prompts/reply.txt`

```text
Draft one brief, polite reply to a support message.
Reply in the customer's language: Roman-script Hinglish if they wrote Hinglish, English otherwise.
Follow the policy exactly. Never add unsupported facts or promises. For login and course access, ask for the registered phone or email and course name, and say the team will check. For refunds, ask purchase date and percentage watched and state the policy; do not approve or deny without those details.
The reply must be under 60 words, contain no emoji, and for stop_messages be one line with only the unsubscribe confirmation.
Policy (use verbatim):
{policy}
```

## User prompts in this session (verbatim)

### Initial task brief

```text
You are helping me finish a hiring task for Beep (GenAI Tools & Automation track). I have 60-90 minutes and the deadline is tonight, Thu 10 Dec 2026, 11:59 pm IST. Work fast, keep code small, spend few tokens, and stay honest. If the "ponytail" skill is installed, follow it: reuse what exists, write the minimum that works, never cut validation or tests for risky logic.

## THE TASK (from Beep)
"Automate a support inbox" for a fictional company, Pehla Kadam, which gets hundreds of WhatsApp support messages a day from students.
Files (I will put them in the project folder): support_messages_200.csv (200 messages, Hinglish and English) and reply_policy.txt (8 intents + reply rules).
1. Build a workflow that tags every message with EXACTLY ONE of the 8 intents: payment_failed, refund_request, certificate_not_received, login_issue, course_access, price_question, job_guarantee_question, stop_messages.
2. Draft replies for 10 messages of my choice (at least one per intent), following the policy.
3. Output a Google Sheet with columns: message_id, intent, draft_reply (draft_reply only for my 10).
4. Tell them the cost per 1,000 messages and how it was worked out.
5. Share the workflow so they can rerun it (script and exact prompts).
They grade my intents against THEIR OWN labels, so accuracy matters more than polish.

reply_policy.txt rules (the file is the source of truth; re-read it, don't rely on this summary):
1 Payment failed with money debited: auto-reversal in 5-7 working days; ask for UPI transaction ID; never promise an instant refund.
2 Refunds: full refund within 7 days of purchase if under 30% of the course watched; else no refund, offer a course switch.
3 Certificates: within 24h of passing the final test; name corrections take 48h.
4 Never promise a job, placement or internship; say what the course does (skills, certificate, practice).
5 Prices: Rs 249 per course; Data Analytics Pro Rs 1,499; no discount codes now; EMI not available.
6 STOP or similar: confirm unsubscribed in one line, nothing else.
7 Replies under 60 words, Hinglish if the customer wrote Hinglish, polite, no emojis.

## SETUP
- Create the project at /Users/avnibhardwaj/beep-support-inbox (inside /Users/avnibhardwaj/, nowhere else). Ask me to put the two files in data/. Never print the whole CSV into the chat; look at head(15) plus a random sample of 20 and the value counts of any other columns.
- Python venv inside the project. Keep dependencies to the minimum (anthropic SDK, pandas optional, pytest).
- API key: read ANTHROPIC_API_KEY from the environment only. Never ask me to paste a key into the chat, never write it to a file, add .env to .gitignore. If there is no key, say so and use the fallback in STEP 5.
- Ask me before pushing to GitHub or anything needing my accounts.

## STEP 1: UNDERSTAND THE DATA (cheap)
- Show: columns, row count, how many messages look Hinglish vs English, message length range, any duplicates, blanks, or very long messages.
- Tell me which of the 8 intents look hardest to separate (for example refund_request vs payment_failed, course_access vs login_issue). List the real example IDs you are unsure about. Do not label anything yet.

## STEP 2: THE WORKFLOW (src/classify.py, one small file)
Design for accuracy first, then cost:
1. Rules layer, only for near-certain cases: STOP / "unsubscribe" / "mat bhejo" style messages. Everything else goes to the model. Keep rules tiny and readable. Never add a rule that overrides the model on ambiguous text.
2. Model layer: a small, cheap model (Claude Haiku class; check the current model name in the docs, do not guess), temperature 0, messages sent in batches of about 20-25 per call, returning strict JSON: [{"id":..., "intent":..., "confidence": 0-1}]. Put the static policy and few-shot examples in a cached prefix so repeated calls are cheap (use prompt caching if supported).
3. Prompt requirements (save it as prompts/classify.txt): define each intent in one line, add tie-break rules for confusing pairs (for example money debited and no access = payment_failed; wants money back = refund_request; "job milega?" = job_guarantee_question; any stop/unsubscribe wording = stop_messages), give 3 Hinglish examples (Roman script, typos, mixed language), and say "pick exactly one of the 8, never invent a label, never output 'other'".
4. Validation: every returned intent must be in the 8; every input id must come back exactly once; on any miss or bad JSON, retry just the failed items once, then fall back to the single-message call; if still invalid, mark needs_review and pick the best guess rather than leaving it blank. 200 rows in, 200 rows out, always.
5. Multi-intent messages (for example "payment failed and I want a refund"): choose the main ask by the tie-break rules, and put the second intent in a separate "secondary_intent" column in the extras file, not in the graded sheet.
6. Keep a run log: input and output token counts from the API usage field, per call, written to outputs/run_log.json (needed for the cost calculation).

## STEP 3: MEASURE ACCURACY HONESTLY
- Hand-label a gold set of 40 messages (at least 4 per intent where available, plus the hardest ones) yourself, in data/gold.csv. Tell me clearly this gold set is labelled by us and not by Beep, so it is only an estimate.
- src/evaluate.py: accuracy, per-intent precision/recall, and a confusion matrix, written to outputs/eval.md. Show me every error with the message text and why the model probably got it wrong. Fix the prompt (not the gold labels) and re-run ONCE. Report before and after numbers. Don't tune against the gold set more than that, and say so.
- List the low-confidence rows (confidence under 0.7) so I can eyeball them.

## STEP 4: THE 10 DRAFT REPLIES (src/draft_replies.py)
- Pick 10 messages covering all 8 intents plus 2 tricky ones (a Hinglish refund, and a message that is not clearly one intent). Choose them from the real data, and show me the IDs and why you chose each.
- Generate replies with a second prompt (prompts/reply.txt) that includes reply_policy.txt verbatim. Rules: Hinglish in Roman script if the customer wrote Hinglish, English otherwise.
- Do NOT invent policy. The policy says nothing about login_issue and course_access fixes, so for those ask for the registered phone or email and the course name, and say the team will check. For refunds, you don't know the purchase date or percentage watched, so ask for them and state the rule, instead of approving or refusing.
- Write src/check_reply.py, a validator that fails a reply if: 60 words or more, contains an emoji, promises a job, placement or internship, quotes a price other than Rs 249 / Rs 1,499, offers a discount code or EMI, promises an instant refund, for stop_messages is more than one line, or is not Hinglish when the customer wrote Hinglish. Run it on all 10. Regenerate any that fail. Show me the pass table.

## STEP 5: OUTPUTS
- outputs/answer_sheet.csv with EXACTLY the columns message_id, intent, draft_reply (draft_reply filled for only the 10, empty for the rest). No extra columns in this file, since it is the graded one. Check it has 200 data rows and all intents are in the allowed 8.
- outputs/extras.csv: message_id, intent, confidence, secondary_intent, needs_review, language. Optional second tab.
- Google Sheet: if a Google Drive connector is available in this session, create the sheet with the answer columns (and the extras as a second tab). If not, don't pretend: give me exact steps to import answer_sheet.csv into Google Sheets and set sharing to "Anyone with the link can view", and tell me to open the link in incognito.
- Fallback when there is no API key: classify the 200 messages by reading them yourself in batches, saved in the same JSON format, and clearly record in the README that this run was labelled by the agent in-session and not by the script. The script must still be committed and runnable.

## STEP 6: COST PER 1,000 MESSAGES (scripts/cost.py)
- Look up the current price for the model you used on the official Anthropic pricing page (search, don't use memory), and write the price and the date checked into the README.
- Compute from the REAL token counts in outputs/run_log.json: tokens per message (input and output, with cached and uncached input separate), then cost per 1,000 = (tokens per message x 1,000 / 1,000,000) x price per million. Show the formula with the actual numbers.
- Give three figures: (a) all messages through the model, (b) with the STOP rule skipping the model (state what share of the data that is), (c) with the batch API discount if it applies. Say which one I actually ran.
- State assumptions plainly (average message length, batch size, cache hit rate, no retries counted or counted). Add one line on what the cost would be if reply drafting were also done for every message, and mark it as an estimate.

## STEP 7: SMALL EXTRAS (30 minutes max in total; each must be small and explainable)
1. A tiny CLI: python src/classify.py --text "payment kat gaya par course nahi mila" prints the intent and confidence. This is for the live call.
2. Reproducibility: pin the model name, temperature 0, save raw model responses in outputs/raw/ so my results can be checked without re-paying.
3. Pytest: tests for the JSON validator (missing id, extra id, bad label), the STOP rule, and check_reply.py (one passing and one failing reply per rule). Run them and show the output.
Do not add a web app, database, or framework. If an extra can't be explained in two sentences, drop it.

## STEP 8: DOCS AND REPO
- README.md: what it does, how to rerun (3 commands), the cost section, and results (accuracy on our gold set, with the caveat).
- NOTES.md, max 10 lines, my voice: first person, plain words, short sentences, no buzzwords ("robust", "seamless", "leverage", "comprehensive", "ensure"), no em dashes, no wrap-up line. Cover: what broke or was wrong at first, what I changed, what I threw away, one line on what I couldn't do or didn't verify.
- PROMPTS.md: the exact prompts used (the prompts/ files plus the prompts I sent you in this session), unedited.
- git init, small commits (data check, classifier, eval, replies, cost, docs), create a PUBLIC repo with the gh CLI if I am logged in (otherwise give me the commands to run myself). Verify it opens without login.

## RULES
- Never fabricate results, accuracy numbers, token counts or prices. If something wasn't run, say it wasn't run.
- Never hardcode an answer for a specific message ID.
- Never use the 200 messages' IDs or text as training examples in the prompt unless you tell me, since that would inflate the gold-set accuracy. Use made-up few-shot examples.
- Tell me plainly about anything you are unsure of, especially the hardest 10 labels.
- Keep the code simple enough for me to explain line by line on a call. Short comment only where the logic isn't obvious.

## FINAL OUTPUT (give me exactly this)
- Repo URL and Sheet URL (or the import steps)
- Accuracy on our gold set before and after the one prompt fix, and the 5 messages you are least sure about
- Cost per 1,000 messages with the formula and the real numbers
- The 10 chosen replies with the validator results
- What failed, what you skipped, what is an estimate
- The text for the form: "what broke / what I threw away" (3 to 5 lines, my plain voice) and the "exact prompts" field
Then wait for me.
```

### Input attachment message

```text
#attachment:reply_policy.txt #attachment:support_messages_200.csv
```

### Gemini backend request

```text
Switch the LLM backend from Anthropic to the official Google Gen AI Python SDK (`google-genai`) using `GEMINI_API_KEY` from the environment and model `gemini-3.8-flash` (temperature 0).
1. Update requirements.txt to use `google-genai` instead of `anthropic`.
2. In src/classify.py and src/draft_replies.py, initialize `genai.Client()` (which reads `GEMINI_API_KEY`), use `response_mime_type="application/json"` for structured JSON output in classify.py, and record real token counts per call from `response.usage_metadata` (`prompt_token_count`, `candidates_token_count`, and `cached_content_token_count or 0`) into outputs/run_log.json.
3. Ensure outputs/chosen_replies.csv and outputs/answer_sheet.csv cover ALL 8 intents among the 10 draft replies (make sure `course_access` has a real message and reply instead of duplicating another intent), run src/check_reply.py on all 10, and verify Hinglish vs English alignment.
4. Update scripts/cost.py and README.md to calculate cost per 1,000 messages from outputs/run_log.json using official Google AI Studio Standard Paid Tier pricing for `gemini-3.8-flash` checked on Dec 10, 2026 (`https://ai.google.dev/gemini-api/docs/pricing`): $0.75 per 1M input tokens, $3.75 per 1M output tokens, and $0.075 per 1M cached input tokens (noting that the run itself executed on the Google AI Studio Free Tier).
5. Update pytest tests if needed and confirm all tests pass. Do not run the live API yet—wait for me to export GEMINI_API_KEY in my terminal.
```

### Dotenv request

```text
Add `python-dotenv` to `requirements.txt` and call `load_dotenv()` before `genai.Client()` so `GEMINI_API_KEY` loads automatically from `.env`. Confirm `.env` is in `.gitignore` and never read or print its contents. Then run `python src/classify.py`, `python src/evaluate.py`, `python src/draft_replies.py`, and `python scripts/cost.py`.
```

### Documentation and commit request

```text
Update README.md, PROMPTS.md, and NOTES.md based on the actual files and outputs on disk right now. Never invent numbers or claims—inspect outputs/run_log.json, outputs/eval.md, outputs/chosen_replies.csv, and prompts/ first, and state honestly whether outputs/run_log.json has live API token counts or whether the submitted labels came from the local fallback.

1. README.md:
- Briefly explain what the project does (classifies 200 Hinglish/English WhatsApp support messages into 8 intents for Pehla Kadam and drafts 10 policy-checked replies).
- Give exact copy-paste commands to set up `.venv`, install `requirements.txt`, add `GEMINI_API_KEY` to `.env`, and run `src/classify.py`, `src/evaluate.py`, `src/draft_replies.py`, `scripts/cost.py`, and `pytest`.
- Document the Cost per 1,000 messages section using `scripts/cost.py` and `outputs/run_log.json` (explicitly labeling it as measured if `run_log.json` is populated, or an estimate if `run_log.json` is empty). Reference Google AI Studio pricing checked on Dec 10, 2026 (`https://ai.google.dev/gemini-api/docs/pricing`): `gemini-3.8-flash` runs on the Free Tier and bills at $0.75 / 1M input tokens, $3.75 / 1M output tokens, and $0.075 / 1M cached input tokens on the Standard Paid Tier.
- Report the accuracy numbers from `outputs/eval.md` on our 40-row `data/gold.csv`, clearly noting that we labeled `gold.csv` ourselves and not Beep.

2. PROMPTS.md:
- Include the exact, unedited contents of `prompts/classify.txt` and `prompts/reply.txt`.
- Add a section listing all the user prompts given to build and audit this project in this session, unedited.

3. NOTES.md (write as a plain, easy-to-read builder's manual in my first-person voice, short sentences, no buzzwords like "robust", "seamless", "leverage", "comprehensive", or "ensure", no em dashes, and no wrap-up summary line):
- **About the project & what was needed**: 200 WhatsApp messages tagged with 1 of 8 intents, 10 draft replies covering all 8 intents under 60 words with no emojis, cost per 1,000 messages, and a clean runnable repo.
- **What we thought (why it is built this way)**: Why only obvious STOP/unsubscribe texts use a tiny keyword rule while everything else goes to the LLM; why we batch 20-25 messages with strict JSON validation and retry; why `reply.txt` embeds `reply_policy.txt` verbatim and asks for missing details instead of guessing.
- **How it works (file-by-file map)**: Plain walkthrough of `data/`, `prompts/`, `src/classify.py`, `src/evaluate.py`, `src/draft_replies.py`, `src/check_reply.py`, `src/language.py`, `scripts/cost.py`, and `tests/`.
- **What we encountered & fixed**: Switching from Anthropic to `google-genai` (`gemini-3.8-flash`) with `python-dotenv` so keys load from `.env`, fixing a bug where `course_access` was missing from the 10 chosen replies because another intent was duplicated, and recording the exact state of `run_log.json` honestly.
- **Commands to make it work**: Every command to install, configure `.env`, run the pipeline, test a single message via CLI (`python src/classify.py --text "..."`), and run `pytest`.
- **Why and what works (live-call manual)**: Quick cheat sheet showing which file and function to edit if asked on the call to add a 9th intent, tweak a keyword rule, adjust tie-breaks, or change the 60-word reply limit.

Commit the doc updates once done, and do not push to GitHub until I review.
```
