# Cleaning and validation rules

1. **Target measure:** Store `NGN per 1 unit of base currency` for USD, GBP, EUR and CNY only.
2. **Raw immutability:** Save each successful HTTP response byte-for-byte before parsing. Never edit Bronze files.
3. **Schema extraction:** Historical JSON uses `<base>.ngn`; latest USD payload uses `rates`. Derive non-USD latest rates by `NGN per USD / base units per USD`.
4. **Currency codes:** Trim whitespace, convert to uppercase and reject codes outside USD, GBP, EUR and CNY.
5. **Dates:** Parse as ISO dates. Reject unparseable dates. The folder date is authoritative for the observation date.
6. **Numeric conversion:** Convert rates to decimal numbers. Non-numeric values become null and are treated as missing.
7. **Duplicate rule:** Keep one row per date and currency. Prefer the latest API observation for today's duplicate; database key is `(rate_date, currency_code)`.
8. **Missing-day detection:** Build a complete daily date-currency grid across the observed range and mark absent values with `was_missing = true`.
9. **Missing-day fill:** Use linear interpolation only between two known observations. For leading/trailing gaps, use the nearest valid observation. This is defensible for short weekend/API gaps, but imputed rows remain visibly flagged.
10. **Non-positive validation:** Flag zero, negative or unresolved rates with `is_non_positive = true`; exclude them from trusted analysis.
11. **Sudden-jump validation:** Calculate day-on-day percentage change by currency. Flag absolute changes above 10% as `is_sudden_jump = true`. The 10% threshold catches likely source/scale errors while retaining the assignment's separate 2% business-movement query.
12. **Validity rule:** `is_valid` is false when a rate is non-positive or has a sudden jump. Flagged records are retained for audit rather than silently deleted.
13. **Precision:** PostgreSQL stores rates as `NUMERIC(18,6)` to avoid binary floating-point rounding in financial reporting.
14. **Idempotency:** Raw and clean tables use unique keys and PostgreSQL `ON CONFLICT ... DO UPDATE`, so re-running a date does not create duplicates.
15. **Source traceability:** Store source name, raw file path and original payload in `raw_rates`.
