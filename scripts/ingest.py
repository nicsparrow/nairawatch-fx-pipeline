"""Download historical and latest FX responses into the raw data area."""

# Import JSON, logging, retry timing, date arithmetic, path, and HTTP dependencies.
import json, logging, time
from datetime import date, timedelta
from pathlib import Path
import requests
# Import shared currency, retry, timeout, and storage settings.
from scripts.config import CURRENCIES, LOOKBACK_DAYS, MAX_RETRIES, RAW_DIR, REQUEST_TIMEOUT

# Configure module logging and provider URL templates.
log = logging.getLogger(__name__)
PRIMARY = "https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@{day}/v1/currencies/{base}.json"
FALLBACK = "https://{day}.currency-api.pages.dev/v1/currencies/{base}.json"
LATEST = "https://open.er-api.com/v6/latest/USD"

def _get(url):
    """Fetch a URL with bounded retries, stopping early on client errors."""
    # Retain the final request error so it can be raised after retries are exhausted.
    error = None
    # Try the request up to the configured retry count.
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            r = requests.get(url, timeout=REQUEST_TIMEOUT)
            r.raise_for_status()
            return r
        except requests.HTTPError as exc:
            # Stop immediately for client errors such as an unpublished snapshot.
            if exc.response is not None and 400 <= exc.response.status_code < 500:
                log.info("Client error %s for %s; skipping retries.", exc.response.status_code, url)
                raise
            error = exc
        except requests.RequestException as exc:
            error = exc

        # Report the failed attempt and apply exponential backoff before another try.
        log.warning("Attempt %s failed for %s: %s", attempt, url, error)
        if attempt < MAX_RETRIES:
            time.sleep(2 ** (attempt - 1))
    # Return no successful response; surface the most recent failure to the caller.
    raise error


def _write_untouched(path: Path, response):
    """Persist the response body unchanged, creating its parent directory."""
    # Create any missing partition directories before writing the raw bytes.
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(response.content)

def fetch_history(run_date=None):
    """Fetch missing historical snapshots for the configured currencies."""
    # Use the supplied date or default to today, and track provider failures.
    end = run_date or date.today()
    failures = []
    # Walk backward through the lookback window for each configured currency.
    for offset in range(LOOKBACK_DAYS):
        day = end - timedelta(days=offset)
        ds = day.isoformat()
        for currency in CURRENCIES:
            out = RAW_DIR / f"source=currency-api/date={ds}/base={currency.lower()}.json"
            # Leave existing cached snapshots untouched.
            if out.exists():
                continue
            response = None
            # Try the primary provider, then the fallback, until one succeeds.
            for template in (PRIMARY, FALLBACK):
                try:
                    response = _get(template.format(day=ds, base=currency.lower()))
                    break
                except requests.RequestException:
                    continue
            # Record a failed snapshot and continue processing later dates and currencies.
            if response is None:
                failures.append({"date": ds, "currency": currency})
                log.warning("No historical response yet for %s %s (recorded in failed_requests.json)", ds, currency)

            else:
                # Preserve the successful provider response exactly as raw bytes.
                _write_untouched(out, response)
    # Write the failure manifest so incomplete runs are visible for later retries.
    (RAW_DIR / "failed_requests.json").write_text(json.dumps(failures, indent=2))
    return failures

def fetch_latest():
    """Fetch today's latest USD exchange-rate response if it is not cached."""
    # Build the latest-response cache path for today's date.
    out = RAW_DIR / f"source=exchange-rate-api/date={date.today().isoformat()}/base=usd.json"
    # Fetch and save the latest response only when it is not already cached.
    if not out.exists():
        _write_untouched(out, _get(LATEST))
    return str(out)

def run():
    """Run historical and latest ingestion and return their result paths."""
    # Ensure the raw data root exists before starting any ingestion work.
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    # Run historical and latest ingestion and return their outcomes.
    return {"history_failures": fetch_history(), "latest_file": fetch_latest()}

# Configure logging and execute ingestion when run as a script.
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(run())
