CREATE TABLE IF NOT EXISTS raw_rates (
  raw_id BIGSERIAL PRIMARY KEY, source TEXT NOT NULL, rate_date DATE NOT NULL,
  base_currency CHAR(3) NOT NULL, payload JSONB NOT NULL, file_path TEXT NOT NULL,
  ingested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), UNIQUE(source,rate_date,base_currency)
);
CREATE TABLE IF NOT EXISTS daily_rates (
  rate_date DATE NOT NULL, currency_code CHAR(3) NOT NULL, ngn_rate NUMERIC(18,6) NOT NULL,
  source TEXT NOT NULL, was_missing BOOLEAN NOT NULL DEFAULT FALSE,
  is_non_positive BOOLEAN NOT NULL DEFAULT FALSE, is_sudden_jump BOOLEAN NOT NULL DEFAULT FALSE,
  is_valid BOOLEAN NOT NULL DEFAULT TRUE, daily_change_pct NUMERIC(12,6),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), PRIMARY KEY(rate_date,currency_code),
  CHECK (currency_code IN ('USD','GBP','EUR','CNY'))
);
CREATE TABLE IF NOT EXISTS fx_summary (
  currency_code CHAR(3) NOT NULL, period_start DATE NOT NULL, period_end DATE NOT NULL,
  avg_rate NUMERIC(18,6), min_rate NUMERIC(18,6), max_rate NUMERIC(18,6),
  volatility_stddev NUMERIC(18,6), observations INT,
  refreshed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), PRIMARY KEY(currency_code,period_start,period_end)
);
