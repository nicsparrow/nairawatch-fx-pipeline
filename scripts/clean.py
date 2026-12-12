"""Parse raw exchange-rate responses and produce validated daily observations."""

# Import JSON and logging support for reading provider payloads and reporting errors.
import json, logging
from pathlib import Path
# Import numeric and tabular libraries for cleaning and interpolation.
import numpy as np
import pandas as pd
# Import shared currency, threshold, and storage configuration.
from scripts.config import CURRENCIES, JUMP_THRESHOLD_PCT, PROCESSED_DIR, RAW_DIR

# Create a module logger for malformed historical payloads.
log = logging.getLogger(__name__)

def _history_rows():
    """Extract NGN-per-currency observations from historical API files."""
    # Read every historical currency snapshot and collect valid NGN observations.
    rows = []
    for path in RAW_DIR.glob("source=currency-api/date=*/base=*.json"):
        day = path.parent.name.split("=", 1)[1]
        base = path.stem.split("=", 1)[1].upper()
        try:
            payload = json.loads(path.read_text())
            rate = payload[base.lower()]["ngn"]
            rows.append({"rate_date": day, "currency_code": base, "ngn_rate": rate, "source": "currency-api", "raw_path": str(path)})
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            # Report malformed payloads while allowing valid files to continue processing.
            log.error("Invalid JSON shape in %s: %s", path, exc)
    return rows

def _latest_rows():
    """Convert latest USD-based quotes into NGN-per-currency observations."""
    # Read latest USD snapshots and derive NGN values for every configured currency.
    rows = []
    for path in RAW_DIR.glob("source=exchange-rate-api/date=*/base=usd.json"):
        payload = json.loads(path.read_text())
        ngn_per_usd = float(payload["rates"]["NGN"])
        for base in CURRENCIES:
            # Convert each base currency quote into NGN per one unit of that currency.
            rate = ngn_per_usd if base == "USD" else ngn_per_usd / float(payload["rates"][base])
            rows.append({"rate_date": path.parent.name.split("=",1)[1], "currency_code": base, "ngn_rate": rate, "source": "exchange-rate-api", "raw_path": str(path)})
    return rows

def clean_rates():
    """Normalize, complete, validate, and write the daily rates CSV."""
    # Combine observations from both raw provider formats into one data frame.
    df = pd.DataFrame(_history_rows() + _latest_rows())
    # Stop processing when no usable raw observations exist.
    if df.empty:
        raise ValueError("No raw rates found")
    # Normalize dates, currency codes, and numeric rates.
    df["rate_date"] = pd.to_datetime(df["rate_date"], errors="coerce").dt.date
    df["currency_code"] = df["currency_code"].str.strip().str.upper()
    df["ngn_rate"] = pd.to_numeric(df["ngn_rate"], errors="coerce")
    # Remove unsupported currencies and invalid dates before sorting observations.
    df = df[df.currency_code.isin(CURRENCIES) & df.rate_date.notna()].copy()
    df = df.sort_values(["currency_code", "rate_date", "source"]).drop_duplicates(["rate_date", "currency_code"], keep="last")

    # Expand observations to every calendar day and currency before filling gaps.
    complete = pd.MultiIndex.from_product([
        pd.date_range(df.rate_date.min(), df.rate_date.max(), freq="D").date,
        CURRENCIES
    ], names=["rate_date", "currency_code"]).to_frame(index=False)
    # Left-join the complete date-and-currency grid to retain missing observations.
    df = complete.merge(df, how="left", on=["rate_date", "currency_code"]).sort_values(["currency_code", "rate_date"])
    # Mark rows that require imputation before filling their values.
    df["was_missing"] = df["ngn_rate"].isna()
    # Fill interior gaps by interpolation and leading or trailing gaps by nearest available values.
    df["ngn_rate"] = df.groupby("currency_code")["ngn_rate"].transform(lambda s: s.interpolate(limit_area="inside").ffill().bfill())
    # Evaluate whether each rate is non-positive or changed by an excessive percentage.
    df["is_non_positive"] = df["ngn_rate"].le(0) | df["ngn_rate"].isna()
    df["daily_change_pct"] = df.groupby("currency_code")["ngn_rate"].pct_change(fill_method=None).mul(100)
    df["is_sudden_jump"] = df["daily_change_pct"].abs().gt(JUMP_THRESHOLD_PCT)
    # Mark a rate valid only when it is positive and not a sudden jump.
    df["is_valid"] = ~(df["is_non_positive"] | df["is_sudden_jump"])
    # Record imputed rows explicitly and retain an empty raw path for synthesized records.
    df["source"] = df["source"].fillna("imputed")
    df["raw_path"] = df["raw_path"].fillna("")
    # Create the processed directory and persist the cleaned data frame.
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    out = PROCESSED_DIR / "daily_rates.csv"
    df.to_csv(out, index=False)
    return str(out)

# Run cleaning and print the output path when executed directly.
if __name__ == "__main__":
    print(clean_rates())
