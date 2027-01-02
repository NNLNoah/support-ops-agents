# Shift 5

6 triaged, 2 need a human, 0 still waiting.

| Ticket | Priority | Category | Human? | Subject | Reason |
|---|---|---|---|---|---|
| T026 | P1 | security | yes | Forum post | An API key was exposed in a public forum screenshot, and exposed credentials stay P1 even after the post was deleted. |
| T025 | P2 | bug |  | A few things from this week | UPS labels fail with carrier_auth_error since yesterday and this single customer has no other carrier, so it is blocked on label creation with no workaround. |
| T028 | P2 | billing | yes | Extra line on invoices | Five unordered $120 charges add up to $600 of wrong charges, which is at least $500, and the customer asks for repayment of that amount. |
| T027 | P3 | bug |  | This morning | The enterprise-wide label outage from 09:00 to 09:20 has already stopped, so under the cleared-up rule it is a bug at P3. |
| T030 | P3 | billing |  | Refund please | A $480 charge for a cancelled upgrade is a wrong charge under $500, and the refund request is below the $500 escalation threshold. |
| T029 | P4 | feature_request |  | Pickups | The customer asks for carrier pickup booking, which does not exist, and nothing is broken. |

## Investigations

| Ticket | Cause | Evidence | Next step |
|---|---|---|---|
| T025 | The account's UPS login details expired on 2026-11-05 at 11:00 and the account owner did not renew them. UPS labels then failed with carrier_auth_error from 11:04. | LOG-0415, LOG-0416, LOG-0424 | Support should ask the account owner to renew the UPS login details in Parcelwing, then retry the waiting labels. |
| T027 | The main label database stopped responding at 09:00 on 2026-11-06, so labels could not be saved until the standby took over at 09:20. The logs do not show why the main database stopped. | LOG-0477, LOG-0479, LOG-0481 | The database on-call engineer should find out why the main label database stopped responding, while support tells the customer about the 09:00 to 09:20 failover. |
