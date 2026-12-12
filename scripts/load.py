"""Load raw API payloads and cleaned daily rates into PostgreSQL."""

# Import JSON and path handling for filesystem discovery and payload serialization.
import json
from pathlib import Path
# Import data-frame and SQLAlchemy utilities for database loading.
import pandas as pd
from sqlalchemy import create_engine, text
# Import the shared storage and database configuration.
from scripts.config import PROCESSED_DIR, RAW_DIR, db_url

def load_raw(engine):
    """Upsert raw JSON payloads from disk while retaining their source paths."""
    # Collect raw payload metadata and JSON documents from partitioned files.
    rows=[]
    for p in RAW_DIR.glob("source=*/date=*/base=*.json"):
        parts = {x.split("=",1)[0]: x.split("=",1)[1] for x in p.parts if "=" in x}
        rows.append({"source":parts["source"], "rate_date":parts["date"], "base_currency":p.stem.split("=",1)[1].upper(), "payload":json.loads(p.read_text()), "file_path":str(p)})
    # Skip the database write when no raw files are available.
    if not rows:
        return
    # Conflict keys make repeated pipeline runs update existing raw records.
    sql=text("""INSERT INTO raw_rates(source,rate_date,base_currency,payload,file_path)
      VALUES(:source,:rate_date,:base_currency,CAST(:payload AS jsonb),:file_path)
      ON CONFLICT(source,rate_date,base_currency) DO UPDATE SET payload=EXCLUDED.payload,file_path=EXCLUDED.file_path,ingested_at=NOW()""")
    # Execute all raw payload upserts inside one transaction.
    with engine.begin() as c:
        c.execute(sql,[{**r,"payload":json.dumps(r["payload"])} for r in rows])

def load_daily(engine):
    """Upsert normalized daily observations from the processed CSV."""
    # Read cleaned observations from the processed pipeline output.
    df=pd.read_csv(PROCESSED_DIR/"daily_rates.csv")
    # Define the SQL statement that inserts or refreshes each daily record.
    sql=text("""INSERT INTO daily_rates(rate_date,currency_code,ngn_rate,source,was_missing,is_non_positive,is_sudden_jump,is_valid,daily_change_pct)
      VALUES(:rate_date,:currency_code,:ngn_rate,:source,:was_missing,:is_non_positive,:is_sudden_jump,:is_valid,:daily_change_pct)
      ON CONFLICT(rate_date,currency_code) DO UPDATE SET ngn_rate=EXCLUDED.ngn_rate,source=EXCLUDED.source,was_missing=EXCLUDED.was_missing,is_non_positive=EXCLUDED.is_non_positive,is_sudden_jump=EXCLUDED.is_sudden_jump,is_valid=EXCLUDED.is_valid,daily_change_pct=EXCLUDED.daily_change_pct,updated_at=NOW()""")
    # Replace missing data-frame values with SQL NULL-compatible values.
    records=df.where(pd.notna(df),None).to_dict("records")
    # Insert or update all daily observations in a single transaction.
    with engine.begin() as c: c.execute(sql,records)

def run():
    """Create a database engine and load both raw and cleaned data."""
    # Build a pre-ping engine and run both database-loading stages.
    e=create_engine(db_url(),pool_pre_ping=True)
    load_raw(e); load_daily(e)

# Run the loader only when this module is executed directly.
if __name__=="__main__":
    run()
