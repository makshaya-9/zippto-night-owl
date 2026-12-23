# Data quality log

| Issue | Rows affected | Fix |
|---|---|---|
| Timestamps in UTC (`legacy_pos`), IST in `app` | 102,224 raw rows (17,710 would get the wrong night/day flag) | Added 5h30m to rows ending in `Z` |
| Duplicate order rows | 3,702 | Kept one row per `order_id` |
| City spelling variants (BLR, Bombay, Gurgaon, Hyd, case, spaces) | all rows standardised | Mapped to 4 city names |
| Test orders (`is_test`, GMV ₹1) | 917 raw rows (900 after de-duplication) | Removed |
| Refunds as separate negative rows (`-R` suffix) | 10,005 after cleaning | Linked to the parent order, not counted as orders |
| Cancelled orders | 8,661 after cleaning | Excluded from delivered metrics |

## Row counts
| Step | Rows |
|---|---|
| Raw | 340,249 |
| After de-duplication | 336,547 |
| After removing test orders | 335,647 |
| Delivered orders | 316,981 |
