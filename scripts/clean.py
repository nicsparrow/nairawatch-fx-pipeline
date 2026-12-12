"""Parse raw exchange-rate responses and produce validated daily observations."""

import json, logging
from pathlib import Path
import numpy as np
import pandas as pd
from scripts.config import CURRENCIES, JUMP_THRESHOLD_PCT, PROCESSED_DIR, RAW_DIR

log = logging.getLogger(__name__)

def _history_rows():
    """Extract NGN-per-currency observations from historical API files."""
    rows = []
    for path in RAW_DIR.glob("source=currency-api/date=*/base=*.json"):
        day = path.parent.name.split("=", 1)[1]
        base = path.stem.split("=", 1)[1].upper()
        try:
            payload = json.loads(path.read_text())
            rate = payload[base.lower()]["ngn"]
            rows.append({"rate_date": day, "currency_code": base, "ngn_rate": rate, "source": "currency-api", "raw_path": str(path)})
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            log.error("Invalid JSON shape in %s: %s", path, exc)
    return rows

def _latest_rows():
    """Convert latest USD-based quotes into NGN-per-currency observations."""
    rows = []
    for path in RAW_DIR.glob("source=exchange-rate-api/date=*/base=usd.json"):
        payload = json.loads(path.read_text())
        ngn_per_usd = float(payload["rates"]["NGN"])
        for base in CURRENCIES:
            # Cross-rate: NGN per base = NGN per USD / base units per USD.
            rate = ngn_per_usd if base == "USD" else ngn_per_usd / float(payload["rates"][base])
            rows.append({"rate_date": path.parent.name.split("=",1)[1], "currency_code": base, "ngn_rate": rate, "source": "exchange-rate-api", "raw_path": str(path)})
    return rows

def clean_rates():
    """Normalize, complete, validate, and write the daily rates CSV."""
    df = pd.DataFrame(_history_rows() + _latest_rows())
    if df.empty:
        raise ValueError("No raw rates found")
    df["rate_date"] = pd.to_datetime(df["rate_date"], errors="coerce").dt.date
    df["currency_code"] = df["currency_code"].str.strip().str.upper()
    df["ngn_rate"] = pd.to_numeric(df["ngn_rate"], errors="coerce")
    df = df[df.currency_code.isin(CURRENCIES) & df.rate_date.notna()].copy()
    df = df.sort_values(["currency_code", "rate_date", "source"]).drop_duplicates(["rate_date", "currency_code"], keep="last")

    # Expand observations to every calendar day and currency before filling gaps.
    complete = pd.MultiIndex.from_product([
        pd.date_range(df.rate_date.min(), df.rate_date.max(), freq="D").date,
        CURRENCIES
    ], names=["rate_date", "currency_code"]).to_frame(index=False)
    df = complete.merge(df, how="left", on=["rate_date", "currency_code"]).sort_values(["currency_code", "rate_date"])
    df["was_missing"] = df["ngn_rate"].isna()
    # Interpolate interior gaps; use the nearest observation for leading or trailing gaps.
    df["ngn_rate"] = df.groupby("currency_code")["ngn_rate"].transform(lambda s: s.interpolate(limit_area="inside").ffill().bfill())
    df["is_non_positive"] = df["ngn_rate"].le(0) | df["ngn_rate"].isna()
    df["daily_change_pct"] = df.groupby("currency_code")["ngn_rate"].pct_change(fill_method=None).mul(100)
    df["is_sudden_jump"] = df["daily_change_pct"].abs().gt(JUMP_THRESHOLD_PCT)
    df["is_valid"] = ~(df["is_non_positive"] | df["is_sudden_jump"])
    df["source"] = df["source"].fillna("imputed")
    df["raw_path"] = df["raw_path"].fillna("")
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    out = PROCESSED_DIR / "daily_rates.csv"
    df.to_csv(out, index=False)
    return str(out)

if __name__ == "__main__":
    print(clean_rates())
