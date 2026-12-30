# Known issues

- **KI-01** (open): the dashboard shows times in UTC for shops that never set a time zone.
- **KI-02** (open): order exports stop after 30 seconds, which is about 5,000 orders.
- **KI-03** (fixed 2026-10-02): tracking pages were blank for parcels sent before 2024.
- **KI-04** (open): label logos under 600 pixels wide are enlarged and look blurry.
- **KI-05** (open): "Address" is misspelled on the invoice page. Fix planned for dashboard 10.2.
- **KI-06** (fixed 2026-10-11): void requests for FedEx labels were sent twice.
- **KI-07** (fixed 2026-10-20 in labels-renderer 4.1): the bottom of A6 labels was cut off.
