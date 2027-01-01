# Shift 4

6 triaged, 2 need a human, 0 still waiting.

| Ticket | Priority | Category | Human? | Subject | Reason |
|---|---|---|---|---|---|
| T019 | P1 | outage | yes | Label errors, not only us | Label creation fails for every label since 14:00, and the customer reports two other shops with the same error, so several customers are blocked (the other shops' reports are unverified). |
| T024 | P2 | bug |  | Leeds site cannot print labels | One site (Leeds) of an enterprise customer cannot create labels with invalid_origin and has no workaround, which is a single-site block, not an entire-customer outage. |
| T020 | P3 | bug |  | Typo on invoice page | A typo on the invoice page is cosmetic and does not block any task. |
| T021 | P3 | billing | yes | Missing credit | A missing $15 credit is a wrong charge under $500, but the lawyer threat is a legal threat, which requires escalation. |
| T023 | P3 | bug |  | Void button does nothing | The dashboard void button does not work, but the customer voids through the API, which is a workaround they can actually use, so they are not blocked. |
| T022 | P4 | how_to |  | Rate limit | The customer asks a question about the API rate limit and nothing is broken. |

## Investigations

| Ticket | Cause | Evidence | Next step |
|---|---|---|---|
| T019 | The labels-renderer 4.2 rollout to cluster eu-b at 13:52 on 5 November was followed from 14:01 by 500 errors on eu-b because the 4.2 template files were not found. A1801 and A1802 logged the same errors at the same times; the logs do not show whether these are the shops in the customer's building. | CHG-12, LOG-0427, LOG-0430, LOG-0433 | Support: the template files were restored at 16:05 (CHG-14), so ask the customer to retry a label and confirm it works before closing. |
| T020 | This is a known open fault: 'Address' is misspelled on the invoice page (KI-05), with a fix planned for dashboard 10.2. | KI-05 | Support: tell the customer the typo is known and a fix is planned for dashboard 10.2. |
| T023 | Dashboard 9.8, released on 4 November, moved the label action buttons to a new shared component. The void button now fails with 'onVoid is not defined', while voiding through the API still works. | CHG-08, LOG-0406, LOG-0407 | Dashboard engineers: reconnect the onVoid handler in the new shared button component, or roll back that part of 9.8. |
| T024 | A user at the customer changed the Leeds site postcode from LS1 4AP to the malformed LS14AP9 on 4 November at 17:48. Label creation for Leeds then failed with invalid_origin because the postcode was not recognised. | LOG-0373, LOG-0393, LOG-0396 | Support: ask the customer to correct the Leeds postcode (previously LS1 4AP) in their site settings and retry a label today. |
