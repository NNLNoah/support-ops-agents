# Shift 2

6 triaged, 2 need a human, 0 still waiting.

| Ticket | Priority | Category | Human? | Subject | Reason |
|---|---|---|---|---|---|
| T010 | P1 | security | yes | Quick question about keys | A live API key was pushed to a public GitHub repo, so a credential is exposed, which makes the ticket P1 and triggers escalation. |
| T007 | P2 | billing | yes | Invoice does not match contract | Wrong charge of $1,240 is $500 or more, and the customer asks for a credit of that amount, which triggers escalation. |
| T008 | P2 | bug |  | Cannot ship to Canada | Only one customer is affected, and every Canadian order fails with customs_code_missing with no workaround, so it is a blocked core task but not an outage. |
| T009 | P3 | bug |  | Export times out | Full-year CSV export times out, but month-by-month export works for this customer, and exporting is not a core task. |
| T011 | P4 | how_to |  | Webhook security | The customer asks how to verify webhook signatures, which is a question about an existing feature and nothing is broken. |
| T012 | P4 | feature_request |  | Void many labels at once | The customer asks for bulk voiding, which does not exist yet, and single voiding works, so nothing is broken. |

## Investigations

| Ticket | Cause | Evidence | Next step |
|---|---|---|---|
| T001 | The account's logo is only 96x40 pixels, so the label renderer enlarges it 8x. This is known issue KI-04 (open): logos under 600 pixels wide print blurry. | LOG-0003, KI-04, LOG-0073, LOG-0076 | Support: ask the customer to upload a logo at least 600 pixels wide. |
| T002 | A release at 08:04 lowered the labels-api connection limit for enterprise accounts from 200 to 20. This enterprise account hit 20 of 20 from 08:10 and got 503s. | CHG-06, LOG-0177, LOG-0179, LOG-0180, LOG-0181, LOG-0183 | labels-api on-call engineer: urgently roll back CHG-06 to restore the enterprise limit of 200. |
| T008 | Since 2026-11-01 16:30, Canadian customs codes must have 10 digits and shorter ones are treated as missing. The account is sending 6-digit codes (610910, 420292), so they are rejected as customs_code_missing. | CHG-03, LOG-0190, LOG-0191, LOG-0229, LOG-0262 | Support: tell the customer today to enter the full 10-digit customs code for each product, because the error wrongly says the code is missing. |
| T009 | Known issue KI-02 (open): order exports stop after 30 seconds, about 5,000 orders. The full-year export requested 11,820 orders and was stopped, while a 940-order export finished. | KI-02, LOG-0268, LOG-0269 | Support: tell the customer this is a known limit and to keep exporting in date ranges of under about 5,000 orders until KI-02 is fixed. |
