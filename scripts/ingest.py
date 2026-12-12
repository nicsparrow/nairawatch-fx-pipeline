"""Download historical and latest FX responses into the raw data area."""

import json, logging, time
from datetime import date, timedelta
from pathlib import Path
import requests
from scripts.config import CURRENCIES, LOOKBACK_DAYS, MAX_RETRIES, RAW_DIR, REQUEST_TIMEOUT

log = logging.getLogger(__name__)
PRIMARY = "https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@{day}/v1/currencies/{base}.json"
FALLBACK = "https://{day}.currency-api.pages.dev/v1/currencies/{base}.json"
LATEST = "https://open.er-api.com/v6/latest/USD"

def _get(url):
    """Fetch a URL with bounded retries, stopping early on client errors."""
    error = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            r = requests.get(url, timeout=REQUEST_TIMEOUT)
            r.raise_for_status()
            return r
        except requests.HTTPError as exc:
            # Do not retry client errors (e.g. 404 when a daily snapshot isn't published yet)
            if exc.response is not None and 400 <= exc.response.status_code < 500:
                log.info("Client error %s for %s; skipping retries.", exc.response.status_code, url)
                raise
            error = exc
        except requests.RequestException as exc:
            error = exc

        log.warning("Attempt %s failed for %s: %s", attempt, url, error)
        if attempt < MAX_RETRIES:
            time.sleep(2 ** (attempt - 1))
    raise error


def _write_untouched(path: Path, response):
    """Persist the response body unchanged, creating its parent directory."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(response.content)

def fetch_history(run_date=None):
    """Fetch missing historical snapshots for the configured currencies."""
    end = run_date or date.today()
    failures = []
    # Walk backward over the lookback window and try both configured providers.
    for offset in range(LOOKBACK_DAYS):
        day = end - timedelta(days=offset)
        ds = day.isoformat()
        for currency in CURRENCIES:
            out = RAW_DIR / f"source=currency-api/date={ds}/base={currency.lower()}.json"
            if out.exists():
                continue
            response = None
            for template in (PRIMARY, FALLBACK):
                try:
                    response = _get(template.format(day=ds, base=currency.lower()))
                    break
                except requests.RequestException:
                    continue
            if response is None:
                failures.append({"date": ds, "currency": currency})
                log.warning("No historical response yet for %s %s (recorded in failed_requests.json)", ds, currency)

            else:
                _write_untouched(out, response)
    (RAW_DIR / "failed_requests.json").write_text(json.dumps(failures, indent=2))
    return failures

def fetch_latest():
    """Fetch today's latest USD exchange-rate response if it is not cached."""
    out = RAW_DIR / f"source=exchange-rate-api/date={date.today().isoformat()}/base=usd.json"
    if not out.exists():
        _write_untouched(out, _get(LATEST))
    return str(out)

def run():
    """Run historical and latest ingestion and return their result paths."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    return {"history_failures": fetch_history(), "latest_file": fetch_latest()}

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(run())
