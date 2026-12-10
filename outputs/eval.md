# Gold-set evaluation

This gold set was labelled by us, not Beep. It is only an estimate.

Accuracy: 0.975 (39/40)

## Per-intent

payment_failed: precision=1.000, recall=1.000
refund_request: precision=1.000, recall=1.000
certificate_not_received: precision=0.800, recall=1.000
login_issue: precision=1.000, recall=1.000
course_access: precision=1.000, recall=1.000
price_question: precision=1.000, recall=1.000
job_guarantee_question: precision=1.000, recall=0.667
stop_messages: precision=1.000, recall=1.000

## Confusion matrix

| actual \ predicted | payment_failed | refund_request | certificate_not_received | login_issue | course_access | price_question | job_guarantee_question | stop_messages |
|---|---|---|---|---|---|---|---|---|
| payment_failed | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| refund_request | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| certificate_not_received | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 0 |
| login_issue | 0 | 0 | 0 | 7 | 0 | 0 | 0 | 0 |
| course_access | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| price_question | 0 | 0 | 0 | 0 | 0 | 11 | 0 | 0 |
| job_guarantee_question | 0 | 0 | 1 | 0 | 0 | 0 | 2 | 0 |
| stop_messages | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 6 |

## Errors

- M022: `after certificate will companies call me ?` predicted certificate_not_received, gold job_guarantee_question.
- No additional errors.

