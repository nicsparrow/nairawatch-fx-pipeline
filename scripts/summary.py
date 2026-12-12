"""Refresh rolling FX summary statistics in PostgreSQL."""

# Import the SQLAlchemy engine factory, SQL text wrapper, and database URL builder.
from sqlalchemy import create_engine, text
from scripts.config import db_url

def run():
    """Upsert 60-day valid-rate statistics, grouped by currency."""
    # Define the aggregate query for the most recent 60 days of valid observations.
    sql=text("""INSERT INTO fx_summary(currency_code,period_start,period_end,avg_rate,min_rate,max_rate,volatility_stddev,observations)
    SELECT currency_code,MIN(rate_date),MAX(rate_date),AVG(ngn_rate),MIN(ngn_rate),MAX(ngn_rate),STDDEV_SAMP(ngn_rate),COUNT(*)
    FROM daily_rates WHERE rate_date >= CURRENT_DATE-INTERVAL '60 days' AND is_valid
    GROUP BY currency_code
    ON CONFLICT(currency_code,period_start,period_end) DO UPDATE SET avg_rate=EXCLUDED.avg_rate,min_rate=EXCLUDED.min_rate,max_rate=EXCLUDED.max_rate,volatility_stddev=EXCLUDED.volatility_stddev,observations=EXCLUDED.observations,refreshed_at=NOW()""")
    # Open a transaction and execute the upsert against the configured database.
    with create_engine(db_url()).begin() as c: c.execute(sql)

# Run the refresh only when this module is executed directly.
if __name__=="__main__":
    run()
